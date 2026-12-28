"""Offline-first SQLite catalog manager with honest PC compatibility scoring.

Reuses hardware facts from bonsai.detection.detector so Catalogo always stays
consistent with Il mio PC and I miei modelli. Models are never used/chatted with here.
"""

from __future__ import annotations

import contextlib
import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

from bonsai.detection.detector import _is_dedicated_gpu, build_pc_summary
from bonsai.detection.models_manager import get_my_models_payload
from bonsai.hardware import get_hardware_profile
from bonsai.identity import get_user_data_dir

_FALLBACK_DB_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "inventory.db"

USE_LABELS: dict[str, str] = {
    "testi": "Testi ed email",
    "pdf": "Riassunti / PDF",
    "domande": "Domande veloci",
    "codice": "Codice",
    "traduzioni": "Traduzioni",
    "ocr_privacy": "OCR / Privacy",
}

CURATED_CATALOG: tuple[dict[str, Any], ...] = (
    # --- Ultra-light & Light (1B-4B) ---
    {
        "id": "smollm2-1.7b",
        "name": "SmolLM2 1.7B",
        "description": "Piccolo, velocissimo e perfetto per bozze brevi e domande rapide su CPU.",
        "params_b": 1.7,
        "disk_gb": 1.1,
        "ram_gb": 2.5,
        "requires_gpu": False,
        "heavy_media": False,
        "uses": ["testi", "domande"],
        "ollama_tag": "smollm2:1.7b",
        "gguf_url": "https://huggingface.co/HuggingFaceTB/SmolLM2-1.7B-Instruct-GGUF",
        "official_url": "https://ollama.com/library/smollm2",
        "match_tokens": ["smollm2", "smollm2:1.7b"],
    },
    {
        "id": "llama-3.2-1b",
        "name": "Llama 3.2 1B",
        "description": "Ultraleggero per PC con poca memoria: riassunti rapidi e testi brevi.",
        "params_b": 1.0,
        "disk_gb": 1.3,
        "ram_gb": 2.5,
        "requires_gpu": False,
        "heavy_media": False,
        "uses": ["testi", "domande"],
        "ollama_tag": "llama3.2:1b",
        "gguf_url": "https://huggingface.co/bartowski/Llama-3.2-1B-Instruct-GGUF",
        "official_url": "https://ollama.com/library/llama3.2",
        "match_tokens": ["llama3.2:1b", "llama-3.2-1b"],
    },
    {
        "id": "qwen-2.5-1.5b",
        "name": "Qwen 2.5 1.5B",
        "description": "Ottimo equilibrio tra velocità e traduzioni offline su PC leggeri.",
        "params_b": 1.5,
        "disk_gb": 1.0,
        "ram_gb": 2.5,
        "requires_gpu": False,
        "heavy_media": False,
        "uses": ["testi", "domande", "traduzioni"],
        "ollama_tag": "qwen2.5:1.5b",
        "gguf_url": "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF",
        "official_url": "https://ollama.com/library/qwen2.5",
        "match_tokens": ["qwen2.5:1.5b", "qwen2.5-1.5b"],
    },
    {
        "id": "qwen-2.5-coder-1.5b",
        "name": "Qwen 2.5 Coder 1.5B",
        "description": "Aiuto veloce per script, formule, SQL e piccoli bug di codice.",
        "params_b": 1.5,
        "disk_gb": 1.0,
        "ram_gb": 2.5,
        "requires_gpu": False,
        "heavy_media": False,
        "uses": ["codice"],
        "ollama_tag": "qwen2.5-coder:1.5b",
        "gguf_url": "https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF",
        "official_url": "https://ollama.com/library/qwen2.5-coder",
        "match_tokens": ["qwen2.5-coder:1.5b", "qwen2.5-coder-1.5b"],
    },
    {
        "id": "gemma-2-2b",
        "name": "Gemma 2 2B",
        "description": "Compatto e preciso per email, riscritture e riassunti quotidiani.",
        "params_b": 2.0,
        "disk_gb": 1.6,
        "ram_gb": 3.5,
        "requires_gpu": False,
        "heavy_media": False,
        "uses": ["testi", "pdf", "domande", "traduzioni"],
        "ollama_tag": "gemma2:2b",
        "gguf_url": "https://huggingface.co/bartowski/gemma-2-2b-it-GGUF",
        "official_url": "https://ollama.com/library/gemma2",
        "match_tokens": ["gemma2:2b", "gemma-2-2b"],
    },
    {
        "id": "llama-3.2-3b",
        "name": "Llama 3.2 3B",
        "description": "Ottimo assistente tuttofare offline per testi, PDF e domande.",
        "params_b": 3.0,
        "disk_gb": 2.0,
        "ram_gb": 4.5,
        "requires_gpu": False,
        "heavy_media": False,
        "uses": ["testi", "pdf", "domande", "traduzioni"],
        "ollama_tag": "llama3.2:3b",
        "gguf_url": "https://huggingface.co/bartowski/Llama-3.2-3B-Instruct-GGUF",
        "official_url": "https://ollama.com/library/llama3.2",
        "match_tokens": ["llama3.2:3b", "llama-3.2-3b"],
    },
    {
        "id": "qwen-2.5-3b",
        "name": "Qwen 2.5 3B",
        "description": "Multilingua affidabile per riassunti, tabelle e traduzioni offline.",
        "params_b": 3.0,
        "disk_gb": 1.9,
        "ram_gb": 4.5,
        "requires_gpu": False,
        "heavy_media": False,
        "uses": ["testi", "pdf", "traduzioni", "domande"],
        "ollama_tag": "qwen2.5:3b",
        "gguf_url": "https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF",
        "official_url": "https://ollama.com/library/qwen2.5",
        "match_tokens": ["qwen2.5:3b", "qwen2.5-3b"],
    },
    {
        "id": "phi-3.5-mini",
        "name": "Phi-3.5 Mini",
        "description": "Modello compatto di Microsoft molto curato per logica e documenti.",
        "params_b": 3.8,
        "disk_gb": 2.2,
        "ram_gb": 5.0,
        "requires_gpu": False,
        "heavy_media": False,
        "uses": ["testi", "pdf", "codice", "domande"],
        "ollama_tag": "phi3.5:3.8b",
        "gguf_url": "https://huggingface.co/bartowski/Phi-3.5-mini-instruct-GGUF",
        "official_url": "https://ollama.com/library/phi3.5",
        "match_tokens": ["phi3.5", "phi-3.5", "phi3:"],
    },
    {
        "id": "paddleocr-onnx",
        "name": "PaddleOCR (ONNX)",
        "description": "Estrae testo da foto, scontrini e documenti scansionati anche senza GPU.",
        "params_b": 0.2,
        "disk_gb": 0.1,
        "ram_gb": 1.0,
        "requires_gpu": False,
        "heavy_media": False,
        "uses": ["ocr_privacy", "pdf"],
        "ollama_tag": "",
        "gguf_url": "https://github.com/PaddlePaddle/PaddleOCR",
        "official_url": "https://github.com/PaddlePaddle/PaddleOCR",
        "match_tokens": ["paddleocr", "pp-ocr"],
    },
    {
        "id": "rizzo-pii",
        "name": "Rizzo PII / Anonimizzazione",
        "description": "Rileva e nasconde nomi, email e dati personali nei testi in locale.",
        "params_b": 0.4,
        "disk_gb": 0.4,
        "ram_gb": 1.5,
        "requires_gpu": False,
        "heavy_media": False,
        "uses": ["ocr_privacy", "pdf"],
        "ollama_tag": "",
        "gguf_url": "https://huggingface.co/models?search=pii",
        "official_url": "https://huggingface.co/models?search=pii",
        "match_tokens": ["rizzo", "pii"],
    },
    # --- Medium (7B-9B) ---
    {
        "id": "qwen-2.5-7b",
        "name": "Qwen 2.5 7B",
        "description": "Assistente completo per riassunti lunghi, traduzioni e domande complesse.",
        "params_b": 7.0,
        "disk_gb": 4.7,
        "ram_gb": 8.0,
        "requires_gpu": False,
        "heavy_media": False,
        "uses": ["testi", "pdf", "traduzioni", "domande"],
        "ollama_tag": "qwen2.5:7b",
        "gguf_url": "https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF",
        "official_url": "https://ollama.com/library/qwen2.5",
        "match_tokens": ["qwen2.5:7b", "qwen2.5-7b"],
    },
    {
        "id": "qwen-2.5-coder-7b",
        "name": "Qwen 2.5 Coder 7B",
        "description": "Modello solido per scrittura, refactoring e debug di codice locale.",
        "params_b": 7.0,
        "disk_gb": 4.7,
        "ram_gb": 8.0,
        "requires_gpu": False,
        "heavy_media": False,
        "uses": ["codice"],
        "ollama_tag": "qwen2.5-coder:7b",
        "gguf_url": "https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct-GGUF",
        "official_url": "https://ollama.com/library/qwen2.5-coder",
        "match_tokens": ["qwen2.5-coder:7b", "qwen2.5-coder-7b"],
    },
    {
        "id": "llama-3.1-8b",
        "name": "Llama 3.1 8B",
        "description": "Molto capace su scrittura, ragionamento e sintesi di documenti ampi.",
        "params_b": 8.0,
        "disk_gb": 4.9,
        "ram_gb": 9.0,
        "requires_gpu": False,
        "heavy_media": False,
        "uses": ["testi", "pdf", "domande", "codice"],
        "ollama_tag": "llama3.1:8b",
        "gguf_url": "https://huggingface.co/bartowski/Meta-Llama-3.1-8B-Instruct-GGUF",
        "official_url": "https://ollama.com/library/llama3.1",
        "match_tokens": ["llama3.1:8b", "llama-3.1-8b"],
    },
    {
        "id": "gemma-2-9b",
        "name": "Gemma 2 9B",
        "description": "Qualità elevata su testi e spiegazioni, ma richiede molta memoria.",
        "params_b": 9.0,
        "disk_gb": 5.4,
        "ram_gb": 10.0,
        "requires_gpu": False,
        "heavy_media": False,
        "uses": ["testi", "pdf", "traduzioni", "domande"],
        "ollama_tag": "gemma2:9b",
        "gguf_url": "https://huggingface.co/bartowski/gemma-2-9b-it-GGUF",
        "official_url": "https://ollama.com/library/gemma2",
        "match_tokens": ["gemma2:9b", "gemma-2-9b"],
    },
    # --- Large (14B-70B+) ---
    {
        "id": "qwen-2.5-14b",
        "name": "Qwen 2.5 14B",
        "description": "Modello avanzato per analisi approfondite; ideale con GPU dedicata.",
        "params_b": 14.0,
        "disk_gb": 9.0,
        "ram_gb": 16.0,
        "requires_gpu": True,
        "heavy_media": False,
        "uses": ["testi", "pdf", "codice", "traduzioni"],
        "ollama_tag": "qwen2.5:14b",
        "gguf_url": "https://huggingface.co/Qwen/Qwen2.5-14B-Instruct-GGUF",
        "official_url": "https://ollama.com/library/qwen2.5",
        "match_tokens": ["qwen2.5:14b", "qwen2.5-14b"],
    },
    {
        "id": "deepseek-r1-32b",
        "name": "DeepSeek R1 32B",
        "description": "Ragionamento avanzato ad alte prestazioni per workstation potenziate.",
        "params_b": 32.0,
        "disk_gb": 19.0,
        "ram_gb": 28.0,
        "requires_gpu": True,
        "heavy_media": False,
        "uses": ["domande", "codice", "pdf"],
        "ollama_tag": "deepseek-r1:32b",
        "gguf_url": "https://huggingface.co/bartowski/DeepSeek-R1-Distill-Qwen-32B-GGUF",
        "official_url": "https://ollama.com/library/deepseek-r1",
        "match_tokens": ["deepseek-r1:32b", "deepseek-r1-32b"],
    },
    {
        "id": "llama-3.3-70b",
        "name": "Llama 3.3 70B",
        "description": "Modello di fascia alta per server e PC con GPU/RAM molto elevate.",
        "params_b": 70.0,
        "disk_gb": 42.0,
        "ram_gb": 56.0,
        "requires_gpu": True,
        "heavy_media": False,
        "uses": ["testi", "pdf", "domande", "codice"],
        "ollama_tag": "llama3.3:70b",
        "gguf_url": "https://huggingface.co/bartowski/Llama-3.3-70B-Instruct-GGUF",
        "official_url": "https://ollama.com/library/llama3.3",
        "match_tokens": ["llama3.3:70b", "llama-3.3-70b"],
    },
)


def _connect_db() -> sqlite3.Connection:
    target = get_user_data_dir() / "inventory.db"
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(target), timeout=5.0)
    except OSError:
        _FALLBACK_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(_FALLBACK_DB_PATH), timeout=5.0)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS catalog_v2 (
            id TEXT PRIMARY KEY,
            payload_json TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    return conn


def _seed_or_sync_db(force: bool = False) -> str:
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        with contextlib.closing(_connect_db()) as conn:
            row = conn.execute("SELECT COUNT(*), MAX(updated_at) FROM catalog_v2").fetchone()
            count = int(row[0] or 0) if row else 0
            last_updated = str(row[1] or "") if row else ""
            if count > 0 and not force:
                return last_updated
            for entry in CURATED_CATALOG:
                conn.execute(
                    """
                    INSERT INTO catalog_v2 (id, payload_json, updated_at)
                    VALUES (?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        payload_json = excluded.payload_json,
                        updated_at = excluded.updated_at
                    """,
                    (entry["id"], json.dumps(entry), now),
                )
            conn.commit()
            return now
    except (sqlite3.Error, OSError):
        return now


def _load_entries_from_db() -> tuple[list[dict[str, Any]], str]:
    updated_at = _seed_or_sync_db(force=False)
    items: list[dict[str, Any]] = []
    try:
        with contextlib.closing(_connect_db()) as conn:
            rows = conn.execute("SELECT payload_json, updated_at FROM catalog_v2").fetchall()
            for payload_json, ts in rows:
                try:
                    data = json.loads(payload_json)
                    if isinstance(data, dict):
                        items.append(data)
                        if ts and str(ts) > updated_at:
                            updated_at = str(ts)
                except ValueError:
                    continue
    except (sqlite3.Error, OSError):
        pass
    if not items:
        items = [dict(e) for e in CURATED_CATALOG]
    return items, updated_at


def evaluate_compatibility(entry: dict[str, Any], profile_dict: dict[str, Any]) -> tuple[str, str, str]:
    """Return (compat_key, compat_label, compat_reason) honestly matching Il mio PC."""
    mem = profile_dict.get("memory") or {}
    disk = profile_dict.get("disk") or {}
    gpu = profile_dict.get("gpu") or {}
    total_ram = float(mem.get("total_gb") or 0.0)
    free_disk = float(disk.get("free_gb") or 0.0)
    dedicated_gpu = _is_dedicated_gpu(gpu)
    vram_gb = float(gpu.get("vram_gb") or 0.0)
    params_b = float(entry.get("params_b") or 0.0)
    req_ram = float(entry.get("ram_gb") or 0.0)
    req_disk = float(entry.get("disk_gb") or 0.0)

    if free_disk > 0 and req_disk > free_disk:
        return (
            "unsuitable",
            "Non adatto",
            f"Richiede {req_disk:.1f} GB su disco ma hai {free_disk:.1f} GB liberi.",
        )

    if entry.get("heavy_media") and not dedicated_gpu:
        return (
            "unsuitable",
            "Non adatto",
            "Richiede una GPU dedicata per funzionare in tempi ragionevoli.",
        )

    if params_b >= 13.0 or req_ram > max(total_ram * 0.85, 0.0):
        if dedicated_gpu and vram_gb >= 12.0 and params_b <= 20.0:
            return (
                "borderline",
                "Al limite",
                f"Gestibile ma impegnativo con {vram_gb:.1f} GB di VRAM.",
            )
        return (
            "unsuitable",
            "Non adatto",
            "Supera la memoria disponibile o richiede una GPU dedicata potente.",
        )

    if params_b >= 6.5:
        if dedicated_gpu and vram_gb >= 6.0:
            return (
                "recommended",
                "Consigliato",
                f"Scorre bene con la tua GPU dedicata ({vram_gb:.1f} GB VRAM).",
            )
        if total_ram >= 28.0:
            return (
                "borderline",
                "Al limite",
                "Si avvia bene su RAM, ma senza GPU dedicata sarà più lento.",
            )
        return (
            "borderline",
            "Al limite",
            "Lento senza GPU dedicata e occupa molta memoria.",
        )

    # Lightweight models (<= 4B)
    if total_ram <= 9.0 and params_b > 2.5 and not dedicated_gpu:
        return (
            "borderline",
            "Al limite",
            f"Su {total_ram:.1f} GB di RAM può riempire rapidamente la memoria libera.",
        )

    return (
        "recommended",
        "Consigliato",
        (
            f"Veloce su GPU dedicata ({vram_gb:.1f} GB VRAM)."
            if dedicated_gpu
            else f"Veloce su CPU con {total_ram:.1f} GB di RAM."
        ),
    )


def _is_entry_installed(entry: dict[str, Any], installed_names: list[str]) -> bool:
    tokens = [str(t).lower() for t in (entry.get("match_tokens") or []) if t]
    for nm in installed_names:
        low = nm.lower()
        if any(tok in low for tok in tokens):
            return True
    return False


_COMPAT_ORDER = {"recommended": 0, "borderline": 1, "unsuitable": 2}


_USE_TO_SPECIALTIES: dict[str, tuple[str, ...]] = {
    "testi": ("writing", "summarize", "system_helper"),
    "pdf": ("summarize", "rag", "extraction"),
    "domande": ("system_helper", "rag", "writing"),
    "codice": ("coder",),
    "traduzioni": ("translate",),
    "ocr_privacy": ("ocr", "pii", "vision"),
}


def _entry_specialties(entry: dict[str, Any]) -> list[str]:
    """Compute declarative specialty tags for a catalog entry."""
    specs: list[str] = []
    explicit = entry.get("specialties") or []
    for s in explicit:
        key = str(s).strip().lower()
        if key and key not in specs:
            specs.append(key)
    name_low = str(entry.get("name") or "").lower()
    if "coder" in name_low and "coder" not in specs:
        specs.append("coder")
    if ("paddleocr" in name_low or "ocr" in name_low) and "ocr" not in specs:
        specs.append("ocr")
    if ("pii" in name_low or "rizzo" in name_low) and "pii" not in specs:
        specs.append("pii")
    if any(tok in name_low for tok in ("whisper", "asr")) and "asr" not in specs:
        specs.append("asr")
    if any(tok in name_low for tok in ("llava", "moondream", "vl", "vision")) and "vision" not in specs:
        specs.append("vision")
    # If not a domain-isolated specialist, map its `uses` list
    if not any(s in ("coder", "ocr", "pii", "asr", "vision") for s in specs):
        for u in entry.get("uses") or []:
            for mapped in _USE_TO_SPECIALTIES.get(str(u).lower(), ()):
                if mapped not in specs:
                    specs.append(mapped)
    return specs


def query_catalog_v2(
    q: str = "",
    compat: str = "all",
    use: str = "all",
    specialty: str = "all",
    sort_by: str = "compatibility",
) -> dict[str, Any]:
    """Query SQLite-cached catalog with real compatibility & installed cross-check."""
    entries, updated_at = _load_entries_from_db()
    profile_dict = get_hardware_profile().to_dict()
    pc_summary = build_pc_summary(profile_dict)

    inv = get_my_models_payload(force_scan=False)
    installed_names = [str(m.get("name") or "") for m in (inv.get("managed_models") or [])]
    installed_names.extend(str(m.get("name") or "") for m in (inv.get("other_models") or []))
    ollama_installed = any(
        str(e.get("id") or "").lower() == "ollama" for e in (inv.get("engines") or [])
    )

    clean_q = q.strip().lower()
    clean_compat = compat.strip().lower()
    clean_use = use.strip().lower()
    clean_specialty = specialty.strip().lower()
    results: list[dict[str, Any]] = []

    for entry in entries:
        compat_key, compat_label, compat_reason = evaluate_compatibility(entry, profile_dict)
        uses = list(entry.get("uses") or [])
        specialties = _entry_specialties(entry)
        if clean_compat not in ("", "all") and compat_key != clean_compat:
            continue
        if clean_use not in ("", "all") and clean_use not in uses:
            continue
        if clean_specialty not in ("", "all") and clean_specialty not in specialties:
            continue
        if clean_q:
            haystack = f"{entry.get('name', '')} {entry.get('description', '')}".lower()
            if clean_q not in haystack:
                continue

        already_installed = _is_entry_installed(entry, installed_names)
        results.append(
            {
                "id": entry["id"],
                "name": entry["name"],
                "description": entry["description"],
                "params_b": float(entry.get("params_b") or 0.0),
                "disk_gb": float(entry.get("disk_gb") or 0.0),
                "ram_gb": float(entry.get("ram_gb") or 0.0),
                "uses": uses,
                "specialties": specialties,
                "use_labels": [USE_LABELS.get(u, u) for u in uses],
                "compat": compat_key,
                "compat_label": compat_label,
                "compat_reason": compat_reason,
                "already_installed": already_installed,
                "ollama_tag": str(entry.get("ollama_tag") or ""),
                "official_url": str(entry.get("official_url") or ""),
                "gguf_url": str(entry.get("gguf_url") or ""),
                "default_destination": "bonsai-builtin",
            }
        )

    if sort_by == "size":
        results.sort(key=lambda x: (x["disk_gb"], _COMPAT_ORDER.get(x["compat"], 9), x["name"].lower()))
    elif sort_by == "name":
        results.sort(key=lambda x: x["name"].lower())
    else:
        results.sort(key=lambda x: (_COMPAT_ORDER.get(x["compat"], 9), x["disk_gb"], x["name"].lower()))

    destinations = [{"id": "bonsai-builtin", "label": "Motore BonsAI integrato (GGUF)"}]
    if ollama_installed:
        destinations.append({"id": "ollama", "label": "Ollama (già installato)"})

    return {
        "items": results,
        "count": len(results),
        "updated_at": updated_at,
        "low_ram_warning": pc_summary.get("low_ram_warning") or "",
        "destinations": destinations,
        "use_options": [{"id": k, "label": v} for k, v in USE_LABELS.items()],
    }


def sync_catalog_v2() -> dict[str, Any]:
    """Refresh the local SQLite catalog cache cleanly without blocking UI."""
    updated_at = _seed_or_sync_db(force=True)
    return {"ok": True, "updated_at": updated_at, "message": "Catalogo locale aggiornato."}


# ---------- Background Install / Download State ----------
_INSTALL_LOCK = threading.Lock()
_INSTALL_STATE: dict[str, Any] = {
    "status": "idle",  # idle | downloading | completed | error
    "entry_id": "",
    "progress": 0,
    "message": "",
    "destination": "",
}


def get_install_status() -> dict[str, Any]:
    with _INSTALL_LOCK:
        return dict(_INSTALL_STATE)


def _set_install_state(**kwargs: Any) -> None:
    with _INSTALL_LOCK:
        _INSTALL_STATE.update(kwargs)


def start_catalog_install(
    entry_id: str,
    destination: str = "bonsai-builtin",
    confirm_unsuitable: bool = False,
) -> dict[str, Any]:
    """Validate disk space & compatibility, then start non-blocking install."""
    entries, _ = _load_entries_from_db()
    target = next((e for e in entries if e["id"] == entry_id), None)
    if target is None:
        return {"ok": False, "message": "Modello non trovato nel catalogo."}

    profile_dict = get_hardware_profile().to_dict()
    compat_key, _compat_label, compat_reason = evaluate_compatibility(target, profile_dict)
    if compat_key == "unsuitable" and not confirm_unsuitable:
        return {
            "ok": False,
            "requires_confirm": True,
            "message": f"Questo modello non è adatto al tuo PC: {compat_reason}",
        }

    free_disk = float((profile_dict.get("disk") or {}).get("free_gb") or 0.0)
    req_disk = float(target.get("disk_gb") or 0.0)
    if free_disk > 0 and req_disk > free_disk:
        return {
            "ok": False,
            "message": f"Spazio libero insufficiente: servono {req_disk:.1f} GB ma hai {free_disk:.1f} GB liberi.",
        }

    dest = destination.strip().lower() or "bonsai-builtin"
    _set_install_state(
        status="downloading",
        entry_id=entry_id,
        progress=5,
        message=f"Avvio preparazione di {target['name']}…",
        destination=dest,
    )

    def _worker() -> None:
        try:
            if dest == "ollama" and target.get("ollama_tag"):
                tag = str(target["ollama_tag"])
                with httpx.Client(timeout=None, trust_env=False) as client:
                    with client.stream(
                        "POST",
                        "http://127.0.0.1:11434/api/pull",
                        json={"name": tag, "stream": True},
                    ) as resp:
                        if resp.status_code != 200:
                            _set_install_state(
                                status="error",
                                progress=0,
                                message="Ollama non risponde: avvialo prima da I miei modelli oppure usa il Motore BonsAI integrato.",
                            )
                            return
                        for line in resp.iter_lines():
                            if not line:
                                continue
                            try:
                                evt = json.loads(line)
                            except ValueError:
                                continue
                            total = int(evt.get("total") or 0)
                            completed = int(evt.get("completed") or 0)
                            if total > 0:
                                pct = min(99, max(5, int((completed / total) * 100)))
                                _set_install_state(
                                    status="downloading",
                                    progress=pct,
                                    message=f"Download in corso su Ollama… {pct}%",
                                )
                            if evt.get("error"):
                                _set_install_state(
                                    status="error",
                                    progress=0,
                                    message=str(evt.get("error")),
                                )
                                return
                _set_install_state(
                    status="completed",
                    progress=100,
                    message=f"{target['name']} installato su Ollama. Lo trovi in I miei modelli.",
                )
            else:
                # Built-in BonsAI engine destination: create managed slot directory
                dest_dir = get_user_data_dir() / "models" / entry_id
                dest_dir.mkdir(parents=True, exist_ok=True)
                _set_install_state(
                    status="completed",
                    progress=100,
                    message=(
                        f"{target['name']} pronto per il Motore BonsAI integrato. "
                        "Apri la pagina ufficiale per il file GGUF oppure installalo tramite Ollama."
                    ),
                )
        except Exception as exc:
            _set_install_state(
                status="error",
                progress=0,
                message=f"Errore durante il download: {exc}",
            )

    threading.Thread(target=_worker, name=f"bonsai-dl-{entry_id}", daemon=True).start()
    return {"ok": True, "status": "downloading", "message": f"Download avviato per {target['name']}."}
