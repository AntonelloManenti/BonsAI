"""Local attachment extraction and specialist runner (OCR, documents, audio).

Zero mandatory heavy dependencies: uses Python stdlib for TXT/MD/CSV/DOCX and
simple PDF text extraction, and cleanly delegates OCR/ASR to installed local
runtimes (rapidocr_onnxruntime, paddleocr, onnxruntime, tesseract CLI, or
Windows built-in WinRT OCR / faster-whisper) when available.
"""

from __future__ import annotations

import base64
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
import zlib
from pathlib import Path
from typing import Any

# Maximum decoded attachment size accepted per file (25 MB)
MAX_ATTACHMENT_BYTES = 25 * 1024 * 1024

TEXT_EXTENSIONS = {".txt", ".md", ".csv"}
DOCX_EXTENSIONS = {".docx"}
PDF_EXTENSIONS = {".pdf"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".ogg", ".flac"}


def decode_attachment(att: dict[str, Any]) -> tuple[str, str, bytes]:
    """Decode a base64 attachment dict into (filename, lowercase_ext, raw_bytes)."""
    raw_name = str(att.get("name") or "file").strip()
    name = Path(raw_name).name or "file"
    ext = Path(name).suffix.lower()
    data_b64 = str(att.get("data_base64") or "").strip()
    # Strip optional data URL prefix (e.g. data:image/png;base64,...)
    if "," in data_b64 and data_b64.startswith("data:"):
        data_b64 = data_b64.split(",", 1)[1]
    if not data_b64:
        return name, ext, b""
    raw = base64.b64decode(data_b64, validate=False)
    if len(raw) > MAX_ATTACHMENT_BYTES:
        raise ValueError(f"Il file '{name}' supera il limite di 25 MB.")
    return name, ext, raw


def _extract_docx_text(raw: bytes) -> str:
    """Extract paragraph text from a .docx archive using stdlib only."""
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as zf:
            if "word/document.xml" not in zf.namelist():
                return ""
            xml_bytes = zf.read("word/document.xml")
    except (zipfile.BadZipFile, KeyError, OSError):
        return ""

    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return ""

    paragraphs: list[str] = []
    for elem in root.iter():
        if elem.tag.endswith("}p"):
            chunks = [
                sub.text for sub in elem.iter() if sub.tag.endswith("}t") and sub.text
            ]
            line = "".join(chunks).strip()
            if line:
                paragraphs.append(line)
    return "\n".join(paragraphs)


def _extract_pdf_text_stdlib(raw: bytes) -> str:
    """Best-effort pure-Python PDF text extractor for uncompressed/FlateDecode streams."""
    chunks: list[str] = []

    def _pull_text_ops(stream_bytes: bytes) -> list[str]:
        text = stream_bytes.decode("latin-1", errors="ignore")
        found: list[str] = []
        # Match (text) Tj and [(a) -10 (b)] TJ
        for m in re.finditer(r"\(([^()\\]*(?:\\.[^()\\]*)*)\)\s*Tj", text):
            found.append(m.group(1))
        for arr in re.finditer(r"\[(.*?)\]\s*TJ", text, flags=re.DOTALL):
            parts = re.findall(r"\(([^()\\]*(?:\\.[^()\\]*)*)\)", arr.group(1))
            if parts:
                found.append("".join(parts))
        cleaned: list[str] = []
        for item in found:
            s = (
                item.replace("\\n", "\n")
                .replace("\\r", "\r")
                .replace("\\t", "\t")
                .replace("\\(", "(")
                .replace("\\)", ")")
                .replace("\\\\", "\\")
            ).strip()
            if s:
                cleaned.append(s)
        return cleaned

    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", raw, flags=re.DOTALL):
        body = match.group(1)
        extracted = _pull_text_ops(body)
        if not extracted:
            try:
                inflated = zlib.decompress(body)
                extracted = _pull_text_ops(inflated)
            except zlib.error:
                extracted = []
        if extracted:
            chunks.append(" ".join(extracted))
    return "\n\n".join(chunks).strip()


def extract_pdf_text(raw: bytes) -> str:
    """Extract text from PDF bytes using pypdf/pymupdf if installed, else stdlib fallback."""
    try:
        from pypdf import PdfReader  # type: ignore[import-not-found]

        reader = PdfReader(io.BytesIO(raw))
        pages = [(page.extract_text() or "").strip() for page in reader.pages]
        joined = "\n\n".join(p for p in pages if p)
        if joined:
            return joined
    except Exception:
        pass

    try:
        import fitz  # type: ignore[import-not-found]

        doc = fitz.open(stream=raw, filetype="pdf")
        pages = [page.get_text().strip() for page in doc]
        joined = "\n\n".join(p for p in pages if p)
        if joined:
            return joined
    except Exception:
        pass

    return _extract_pdf_text_stdlib(raw)


def extract_document_text(name: str, ext: str, raw: bytes) -> tuple[str, str]:
    """Return (extracted_text, note) for a document attachment."""
    if not raw:
        return "", f"Il file '{name}' sembra vuoto."

    if ext in TEXT_EXTENSIONS:
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            text = raw.decode("latin-1", errors="replace")
        return text.strip(), ""

    if ext in DOCX_EXTENSIONS:
        text = _extract_docx_text(raw)
        if not text:
            return "", f"Impossibile estrarre testo da '{name}'."
        return text, ""

    if ext in PDF_EXTENSIONS:
        text = extract_pdf_text(raw)
        if not text:
            return "", (
                f"Nessun testo leggibile trovato in '{name}' (potrebbe essere un PDF scansionato: "
                "prova l'attività 'Leggi testo da foto (OCR)')."
            )
        return text, ""

    return "", f"Formato '{ext or name}' non supportato per l'estrazione automatica del testo."


def _run_rapidocr(image_path: Path, model_path: str | None) -> tuple[bool, str, str]:
    """Run rapidocr_onnxruntime if installed, reusing the detected ONNX det model."""
    try:
        from rapidocr_onnxruntime import RapidOCR  # type: ignore[import-not-found]
    except ImportError:
        return False, "", ""

    kwargs: dict[str, Any] = {}
    if model_path:
        mp = Path(model_path)
        if mp.is_file() and mp.suffix.lower() == ".onnx" and "det" in mp.name.lower():
            kwargs["det_model_path"] = str(mp)
    try:
        engine = RapidOCR(**kwargs)
        result, _ = engine(str(image_path))
        lines = [str(item[1]).strip() for item in (result or []) if len(item) >= 2 and str(item[1]).strip()]
        return True, "\n".join(lines), "rapidocr_onnxruntime"
    except Exception as exc:
        return False, "", f"rapidocr error: {exc}"


def _run_paddleocr(image_path: Path) -> tuple[bool, str, str]:
    """Run paddleocr if installed locally."""
    try:
        from paddleocr import PaddleOCR  # type: ignore[import-not-found]
    except ImportError:
        return False, "", ""

    try:
        ocr = PaddleOCR(use_angle_cls=True, lang="it", show_log=False)
        res = ocr.ocr(str(image_path), cls=True)
        lines: list[str] = []
        for page in res or []:
            for row in page or []:
                if len(row) >= 2 and isinstance(row[1], (list, tuple)) and row[1]:
                    txt = str(row[1][0]).strip()
                    if txt:
                        lines.append(txt)
        return True, "\n".join(lines), "paddleocr"
    except Exception as exc:
        return False, "", f"paddleocr error: {exc}"


def _run_tesseract(image_path: Path) -> tuple[bool, str, str]:
    """Run local tesseract CLI if present on PATH."""
    exe = shutil.which("tesseract")
    if not exe:
        return False, "", ""
    try:
        proc = subprocess.run(
            [exe, str(image_path), "stdout", "--psm", "3"],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        if proc.returncode == 0:
            return True, (proc.stdout or "").strip(), "tesseract"
        return False, "", (proc.stderr or "").strip()
    except (OSError, subprocess.SubprocessError) as exc:
        return False, "", str(exc)


def _run_windows_winrt_ocr(image_path: Path) -> tuple[bool, str, str]:
    """Run built-in Windows 10/11 WinRT OCR via PowerShell without extra pip deps."""
    if sys.platform != "win32":
        return False, "", ""

    ps_script = r"""
param([string]$ImgPath)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
  $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]
function Await($WinRtTask, $ResultType) {
  $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
  $netTask = $asTask.Invoke($null, @($WinRtTask))
  $netTask.Wait(-1) | Out-Null
  $netTask.Result
}
[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics.Imaging,ContentType=WindowsRuntime] | Out-Null
[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime] | Out-Null
$file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($ImgPath)) ([Windows.Storage.StorageFile])
$stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
$decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
$bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if ($null -eq $engine) {
  $lang = New-Object Windows.Globalization.Language('en-US')
  $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($lang)
}
$result = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Write-Output $result.Text
"""
    with tempfile.NamedTemporaryFile(suffix=".ps1", delete=False, mode="w", encoding="utf-8") as tmp_ps:
        tmp_ps.write(ps_script)
        ps_path = Path(tmp_ps.name)

    try:
        proc = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-NonInteractive",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(ps_path),
                "-ImgPath",
                str(image_path),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
            check=False,
        )
        if proc.returncode == 0:
            return True, (proc.stdout or "").strip(), "windows_ocr"
        return False, "", (proc.stderr or "").strip()
    except (OSError, subprocess.SubprocessError) as exc:
        return False, "", str(exc)
    finally:
        with tempfile.TemporaryDirectory():
            pass
        try:
            ps_path.unlink(missing_ok=True)
        except OSError:
            pass


def _probe_onnx_model(model_path: str | None) -> tuple[bool, str]:
    """Verify if an ONNX model can be loaded via onnxruntime when installed."""
    if not model_path:
        return False, ""
    mp = Path(model_path)
    if not mp.is_file() or mp.suffix.lower() != ".onnx":
        return False, ""
    try:
        import onnxruntime as ort  # type: ignore[import-not-found]

        sess = ort.InferenceSession(str(mp), providers=["CPUExecutionProvider"])
        inputs = [inp.name for inp in sess.get_inputs()]
        return True, f"ONNX Runtime attivo ({', '.join(inputs) or 'input'})"
    except Exception:
        return False, ""


def run_local_ocr(
    name: str,
    ext: str,
    raw: bytes,
    *,
    model_name: str = "PP-OCRv6",
    model_path: str | None = None,
) -> dict[str, Any]:
    """Execute direct local OCR on an attached image or PDF."""
    if not raw:
        return {
            "ok": False,
            "text": "",
            "engine": "",
            "message": f"Il file '{name}' è vuoto.",
        }

    # For PDFs, first try extracting the embedded text layer directly
    if ext in PDF_EXTENSIONS:
        pdf_text = extract_pdf_text(raw)
        if pdf_text:
            return {
                "ok": True,
                "text": pdf_text,
                "engine": "pdf_text_layer",
                "message": f"Testo estratto direttamente dal PDF '{name}'.",
            }
        return {
            "ok": False,
            "text": "",
            "engine": "",
            "message": (
                f"'{name}' sembra un PDF scansionato (solo immagini). "
                "Carica uno screenshot o una foto della pagina (.png / .jpg) per leggerlo subito con l'OCR locale."
            ),
        }

    if ext not in IMAGE_EXTENSIONS:
        return {
            "ok": False,
            "text": "",
            "engine": "",
            "message": f"Formato '{ext}' non supportato per l'OCR. Usa .png, .jpg, .jpeg, .webp o .pdf.",
        }

    fd, tmp_name = tempfile.mkstemp(suffix=ext)
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(raw)

        # 1. RapidOCR (uses detected ONNX detection model directly when compatible)
        ok, text, eng = _run_rapidocr(tmp_path, model_path)
        if ok:
            return {
                "ok": True,
                "text": text,
                "engine": eng,
                "message": f"OCR completato con {model_name} ({eng}).",
            }

        # 2. PaddleOCR Python package
        ok, text, eng = _run_paddleocr(tmp_path)
        if ok:
            return {
                "ok": True,
                "text": text,
                "engine": eng,
                "message": f"OCR completato con {model_name} ({eng}).",
            }

        # 3. Tesseract local CLI
        ok, text, eng = _run_tesseract(tmp_path)
        if ok:
            return {
                "ok": True,
                "text": text,
                "engine": eng,
                "message": f"OCR completato in locale con Tesseract.",
            }

        # 4. Windows built-in WinRT OCR (zero extra dependencies on Windows 10/11)
        ok, text, eng = _run_windows_winrt_ocr(tmp_path)
        if ok:
            return {
                "ok": True,
                "text": text,
                "engine": eng,
                "message": f"OCR completato in locale con OCR di sistema Windows (modello rilevato: {model_name}).",
            }

        onnx_ok, onnx_info = _probe_onnx_model(model_path)
        detail = f" ({onnx_info})" if onnx_ok else ""
        return {
            "ok": False,
            "text": "",
            "engine": "",
            "message": (
                f"Modello OCR locale rilevato: {model_name}{detail}, ma manca un motore di inferenza "
                "Python sul PC (rapidocr-onnxruntime, paddleocr oppure tesseract). "
                "Installalo oppure incolla il testo qui sotto."
            ),
        }
    finally:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass


def run_local_asr(
    name: str,
    ext: str,
    raw: bytes,
    *,
    model_name: str = "Faster-Whisper",
) -> dict[str, Any]:
    """Transcribe an audio file locally with faster-whisper if installed."""
    if not raw:
        return {"ok": False, "text": "", "engine": "", "message": f"Il file audio '{name}' è vuoto."}
    if ext not in AUDIO_EXTENSIONS:
        return {
            "ok": False,
            "text": "",
            "engine": "",
            "message": f"Formato audio '{ext}' non supportato. Usa .mp3, .wav, .m4a, .ogg o .flac.",
        }

    try:
        from faster_whisper import WhisperModel  # type: ignore[import-not-found]
    except ImportError:
        size_mb = len(raw) / (1024 * 1024)
        return {
            "ok": False,
            "text": "",
            "engine": "",
            "message": (
                f"Audio ricevuto: '{name}' ({size_mb:.1f} MB). "
                f"Per trascriverlo automaticamente offline serve {model_name} (faster-whisper) installato. "
                "In alternativa puoi incollare la trascrizione nel campo testo."
            ),
        }

    fd, tmp_name = tempfile.mkstemp(suffix=ext)
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(raw)
        model = WhisperModel("small", device="cpu", compute_type="int8")
        segments, _info = model.transcribe(str(tmp_path), beam_size=1)
        transcript = " ".join(seg.text.strip() for seg in segments if seg.text.strip()).strip()
        return {
            "ok": True,
            "text": transcript,
            "engine": "faster-whisper",
            "message": f"Trascrizione completata con {model_name}.",
        }
    except Exception as exc:
        return {
            "ok": False,
            "text": "",
            "engine": "",
            "message": f"Errore durante la trascrizione locale di '{name}': {exc}",
        }
    finally:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
