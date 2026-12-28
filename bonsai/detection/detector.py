"""Strict cross-platform detector for runtimes, harnesses, and offline models.

Guarantees:
- Zero false positives: "installed" requires a verified binary, desktop app,
  Python package, global Node package, or VS Code extension.
- "running" requires an exact process executable match and/or a live HTTP
  health endpoint response on the dedicated port.
- Offline disk discovery keeps runtime-managed models visible even when their
  engine is stopped ("Pronto — motore spento").
- Standalone orphan model scanner detects .gguf, .onnx, .pdmodel, .safetensors,
  .bin, .pt, .pth, .mlmodel, .exl2 while skipping system/venv/browser caches.
- SQLite caching keeps startup instantaneous on 8 GB RAM PCs.
"""

from __future__ import annotations

import contextlib
import importlib.metadata
import os
import re
import shutil
import sqlite3
import sys
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
import psutil

from bonsai.detection.registry import REGISTRY, RegistryEntry
from bonsai.hardware import get_hardware_profile, get_status_snapshot
from bonsai.hardware.common import bytes_to_gb
from bonsai.identity import get_user_data_dir
from bonsai.settings import load_settings

STANDALONE_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".gguf",
        ".onnx",
        ".pdmodel",
        ".safetensors",
        ".bin",
        ".pt",
        ".pth",
        ".mlmodel",
        ".exl2",
    }
)

_MIN_MODEL_BYTES = 1 * 1024 * 1024  # 1 MB threshold skips helper configs/stubs
_MAX_SCAN_DEPTH = 4
_MAX_RUNTIME_MODEL_DEPTH = 4

_SKIP_DIR_NAMES: frozenset[str] = frozenset(
    {
        ".git",
        "node_modules",
        "__pycache__",
        ".venv",
        "venv",
        "site-packages",
        "windows",
        "system32",
        "syswow64",
        "cache",
        "code cache",
        "gpucache",
        "browsercache",
        "google",
        "chrome",
        "chromium",
        "edge",
        "firefox",
        "brave",
        "opera",
        "vivaldi",
        "safari",
        "ccleaner browser",
        "ondeviceheadsuggestmodel",
        "user data",
        "gamedvr",
        "microsoft",
        "temp",
        "tmp",
        "crashpad",
        "program files",
        "program files (x86)",
    }
)

_SKIP_PATH_SUBSTRINGS: tuple[str, ...] = (
    "ccleaner browser",
    "ondeviceheadsuggestmodel",
    "gamedvr",
    "browsercache",
    "chrome/user data",
    "edge/user data",
    "microsoft/edge",
    "microsoft/gamedvr",
)

_BIN_MODEL_HINT_RE = re.compile(
    r"(?<![a-z0-9])(model|pytorch|weights?|ggml|embed(?:ding|dings)?|adapter|lora|whisper|paddle|ocr|pii|ner|rerank(?:er)?)(?![a-z0-9])",
    re.IGNORECASE,
)

_IGNORE_BINARY_HINTS: tuple[str, ...] = (
    "pytorch_model",  # Valid model if > 1 MB, kept explicitly below
)


def _expand_path(raw: str) -> Path:
    expanded = os.path.expandvars(os.path.expanduser(raw))
    return Path(expanded)


def _safe_is_file(path: Path) -> bool:
    try:
        return path.is_file()
    except OSError:
        return False


def _safe_is_dir(path: Path) -> bool:
    try:
        return path.is_dir()
    except OSError:
        return False


def _safe_exists(path: Path) -> bool:
    try:
        return path.exists()
    except OSError:
        return False


def _collect_running_process_names() -> set[str]:
    """Return lowercase exact executable basenames for currently running processes."""
    names: set[str] = set()
    self_pid = os.getpid()
    parent_pid = os.getppid()
    try:
        for proc in psutil.process_iter(["pid", "name", "exe"]):
            try:
                pid = proc.info.get("pid")
                if pid in (self_pid, parent_pid):
                    continue
                name = str(proc.info.get("name") or "").strip().lower()
                if name:
                    names.add(name)
                exe = str(proc.info.get("exe") or "").strip()
                if exe:
                    names.add(Path(exe.replace("\\", "/")).name.lower())
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
    except OSError:
        pass
    return names


def _collect_installed_python_packages() -> set[str]:
    pkgs: set[str] = set()
    try:
        for dist in importlib.metadata.distributions():
            name = dist.metadata.get("Name") if dist.metadata else None
            if name:
                pkgs.add(name.strip().lower().replace("_", "-"))
    except Exception:
        pass
    return pkgs


def _collect_global_node_packages() -> dict[str, Path]:
    """Scan standard global npm/pnpm node_modules roots (no subprocesses)."""
    roots: list[Path] = []
    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA")
        if appdata:
            roots.append(Path(appdata) / "npm" / "node_modules")
        localapp = os.environ.get("LOCALAPPDATA")
        if localapp:
            roots.append(Path(localapp) / "pnpm" / "global")
    else:
        roots.extend(
            [
                Path("/usr/local/lib/node_modules"),
                Path("/usr/lib/node_modules"),
                Path.home() / ".npm-global" / "lib" / "node_modules",
                Path.home() / ".nvm" / "versions" / "node",
            ]
        )

    found: dict[str, Path] = {}
    for root in roots:
        if not _safe_is_dir(root):
            continue
        try:
            for item in root.iterdir():
                if not _safe_is_dir(item):
                    continue
                if item.name.startswith("@"):
                    for sub in item.iterdir():
                        if _safe_is_dir(sub):
                            found[f"{item.name}/{sub.name}".lower()] = sub
                else:
                    found[item.name.lower()] = item
        except OSError:
            continue
    return found


def _collect_vscode_extensions() -> dict[str, Path]:
    """List installed VS Code / Cursor / Windsurf extension folders by ID prefix."""
    roots = (
        Path.home() / ".vscode" / "extensions",
        Path.home() / ".vscode-insiders" / "extensions",
        Path.home() / ".cursor" / "extensions",
        Path.home() / ".windsurf" / "extensions",
    )
    found: dict[str, Path] = {}
    for root in roots:
        if not _safe_is_dir(root):
            continue
        try:
            for item in root.iterdir():
                if not _safe_is_dir(item):
                    continue
                low = item.name.lower()
                # Strip trailing -version suffix
                parts = low.rsplit("-", 1)
                ext_id = parts[0] if len(parts) == 2 and parts[1][:1].isdigit() else low
                found[ext_id] = item
        except OSError:
            continue
    return found


def _probe_http_health(port: int, endpoint: str) -> bool:
    if not port or not endpoint:
        return False
    ep = endpoint if endpoint.startswith("/") else f"/{endpoint}"
    url = f"http://127.0.0.1:{port}{ep}"
    try:
        with httpx.Client(timeout=0.35, trust_env=False) as client:
            resp = client.get(url)
            return 200 <= resp.status_code < 300
    except httpx.HTTPError:
        return False


def _estimate_model_type(path: Path) -> str:
    """Friendly non-technical label inferred from path and filename."""
    text = str(path).lower()
    if "ocr" in text or "paddle" in text or path.suffix.lower() == ".pdmodel":
        return "OCR"
    if "pii" in text or "rizzo" in text or "anonym" in text or "ner" in text:
        return "Privacy / PII"
    if "embed" in text or "bge" in text or "minilm" in text or "e5-" in text:
        return "Embedding"
    if "whisper" in text or "tts" in text or "voice" in text or "audio" in text or "piper" in text:
        return "Audio / Voce"
    if "clip" in text or "yolo" in text or "vision" in text or "llava" in text or "flux" in text or "sdxl" in text:
        return "Visione / Immagini"
    if "rerank" in text:
        return "Reranker"
    if path.suffix.lower() in {".gguf", ".exl2", ".safetensors", ".mlmodel"}:
        return "Modello testo"
    return "Modello locale"


def _scan_ollama_manifests(dirs: list[Path]) -> list[dict[str, Any]]:
    models: list[dict[str, Any]] = []
    seen: set[str] = set()
    env_dir = os.environ.get("OLLAMA_MODELS")
    candidates = list(dirs)
    if env_dir:
        candidates.insert(0, Path(env_dir) / "manifests")

    for root in candidates:
        if not _safe_is_dir(root):
            continue
        try:
            for manifest_file in root.rglob("*"):
                if not _safe_is_file(manifest_file):
                    continue
                try:
                    rel = manifest_file.relative_to(root).parts
                except ValueError:
                    continue
                if len(rel) < 3:
                    continue
                tag = rel[-1]
                model_name = rel[-2]
                full_name = f"{model_name}:{tag}"
                if full_name in seen:
                    continue
                seen.add(full_name)
                size_bytes = 0
                try:
                    raw = json.loads(manifest_file.read_text(encoding="utf-8"))
                    if isinstance(raw, dict):
                        for layer in raw.get("layers", []):
                            if isinstance(layer, dict):
                                size_bytes += int(layer.get("size") or 0)
                        cfg = raw.get("config")
                        if isinstance(cfg, dict):
                            size_bytes += int(cfg.get("size") or 0)
                except (OSError, ValueError, TypeError):
                    pass
                models.append(
                    {
                        "id": f"ollama:{full_name}",
                        "name": full_name,
                        "runtime_id": "ollama",
                        "runtime_label": "Ollama",
                        "disk_gb": round(bytes_to_gb(size_bytes), 2),
                        "format": "Ollama",
                        "estimated_type": "Modello testo",
                        "path": str(manifest_file),
                        "folder": str(manifest_file.parent),
                    }
                )
        except OSError:
            continue
    return models


_GENERIC_MODEL_STEMS: frozenset[str] = frozenset(
    {"inference", "model", "weights", "best", "last", "pytorch_model"}
)
_GENERIC_MODEL_DIRS: frozenset[str] = frozenset(
    {"snapshots", "blobs", "refs", "onnx", "whl", "models", "model", "hub", "main"}
)
_HEX_HASH_RE = re.compile(r"^[0-9a-f]{16,}$", re.IGNORECASE)


def _derive_model_display_name(fpath: Path) -> str:
    """Derive a human-readable model name when the filename stem is generic."""
    stem = fpath.stem
    if stem.lower() not in _GENERIC_MODEL_STEMS:
        return stem if len(stem) <= 60 else stem[:57] + "…"

    for part in reversed(fpath.parent.parts):
        clean = part.strip()
        low = clean.lower()
        if not clean or low in _GENERIC_MODEL_DIRS or _HEX_HASH_RE.match(clean):
            continue
        if low.startswith("models--"):
            # e.g. models--PaddlePaddle--PP-OCRv6_small_det_onnx -> PP-OCRv6 small det
            segments = [s for s in clean[len("models--"):].split("--") if s]
            repo = segments[-1] if segments else clean
            repo = re.sub(r"[_-]onnx$", "", repo, flags=re.IGNORECASE)
            repo = repo.replace("_", " ").strip()
            if repo:
                return repo if len(repo) <= 60 else repo[:57] + "…"
        cleaned = re.sub(r"[_-]onnx$", "", clean, flags=re.IGNORECASE).replace("_", " ").strip()
        if cleaned and cleaned.lower() not in _GENERIC_MODEL_STEMS:
            return cleaned if len(cleaned) <= 60 else cleaned[:57] + "…"

    return stem if len(stem) <= 60 else stem[:57] + "…"


def _is_noisy_path(path: Path) -> bool:
    norm = str(path).replace("\\", "/").lower()
    return any(marker in norm for marker in _SKIP_PATH_SUBSTRINGS)


def _is_likely_model_file(path: Path) -> bool:
    if _is_noisy_path(path):
        return False
    ext = path.suffix.lower()
    if ext != ".bin":
        return True
    # Match word-bounded AI hints against filename and immediate parent folder only
    # (never full path, so usernames like "runneradmin" never match "ner").
    candidate_text = f"{path.name} {path.parent.name}"
    return bool(_BIN_MODEL_HINT_RE.search(candidate_text))


def _scan_generic_model_dir(
    root: Path,
    max_depth: int,
    runtime_id: str | None = None,
    runtime_label: str | None = None,
    skip_dirs: frozenset[str] = _SKIP_DIR_NAMES,
) -> list[dict[str, Any]]:
    if not _safe_is_dir(root) or _is_noisy_path(root):
        return []
    found: list[dict[str, Any]] = []
    seen_paths: set[str] = set()
    root_depth = len(root.parts)

    for dirpath, dirnames, filenames in os.walk(str(root), topdown=True, onerror=lambda _e: None):
        cur = Path(dirpath)
        if _is_noisy_path(cur):
            dirnames[:] = []
            continue
        depth = len(cur.parts) - root_depth
        if depth >= max_depth:
            dirnames[:] = []
        else:
            dirnames[:] = [
                d for d in dirnames
                if d.lower() not in skip_dirs and not d.startswith(".")
            ]

        for fname in filenames:
            ext = Path(fname).suffix.lower()
            if ext not in STANDALONE_EXTENSIONS:
                continue
            fpath = cur / fname
            if not _is_likely_model_file(fpath):
                continue
            key = str(fpath).lower()
            if key in seen_paths:
                continue
            try:
                st = fpath.stat()
            except OSError:
                continue
            if st.st_size < _MIN_MODEL_BYTES:
                continue
            seen_paths.add(key)
            found.append(
                {
                    "id": f"{runtime_id or 'standalone'}:{fpath.name}:{st.st_size}",
                    "name": _derive_model_display_name(fpath),
                    "file_name": fpath.name,
                    "runtime_id": runtime_id or "standalone",
                    "runtime_label": runtime_label or "Standalone",
                    "disk_gb": round(bytes_to_gb(st.st_size), 2),
                    "format": ext.lstrip(".").upper(),
                    "estimated_type": _estimate_model_type(fpath),
                    "path": str(fpath),
                    "folder": str(fpath.parent),
                }
            )
    return found


def _default_orphan_scan_dirs(custom_dirs: list[str]) -> list[Path]:
    home = Path.home()
    candidates = [
        home / ".cache" / "huggingface" / "hub",
        home / ".paddleocr",
        home / ".paddlex",
        home / ".local" / "share",
        home / "Models",
        home / "Downloads",
        home / "Documents" / "AI",
    ]
    if sys.platform == "win32":
        local_app = os.environ.get("LOCALAPPDATA")
        if local_app:
            candidates.append(Path(local_app))
    for raw in custom_dirs:
        if raw and raw.strip():
            candidates.append(_expand_path(raw))

    unique: list[Path] = []
    seen: set[str] = set()
    for p in candidates:
        k = str(p).lower()
        if k not in seen and _safe_is_dir(p):
            seen.add(k)
            unique.append(p)
    return unique


def detect_builtin_engine_status() -> dict[str, Any]:
    """Check whether BonsAI's built-in llama.cpp engine binary is already available."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent.parent))
    data_dir = get_user_data_dir()
    candidates = [
        base / "runtime" / "llama-server.exe",
        base / "runtime" / "llama-server",
        data_dir / "runtime" / "llama-server.exe",
        data_dir / "runtime" / "llama-server",
    ]
    for c in candidates:
        if _safe_is_file(c):
            return {
                "id": "bonsai-builtin",
                "name": "Motore BonsAI (integrato)",
                "engine": "llama.cpp",
                "ready": True,
                "status_label": "Pronto",
                "path": str(c),
                "description": "Motore locale gestito direttamente da BonsAI per modelli GGUF.",
            }
    return {
        "id": "bonsai-builtin",
        "name": "Motore BonsAI (integrato)",
        "engine": "llama.cpp",
        "ready": False,
        "status_label": "Da scaricare al primo utilizzo",
        "path": "",
        "description": "Si prepara automaticamente la prima volta che avvii un modello senza motori esterni.",
    }


_INTEGRATED_GPU_MARKERS: tuple[str, ...] = (
    "intel(r) iris",
    "intel iris",
    "intel(r) uhd",
    "intel uhd",
    "intel(r) hd graphics",
    "intel hd graphics",
    "microsoft basic display",
    "radeon(tm) graphics",
)


def _is_dedicated_gpu(gpu: dict[str, Any]) -> bool:
    if not gpu.get("detected"):
        return False
    name = str(gpu.get("name") or "").strip().lower()
    vram_gb = float(gpu.get("vram_gb") or 0.0)
    if any(m in name for m in _INTEGRATED_GPU_MARKERS) and vram_gb < 4.0:
        return False
    return vram_gb >= 3.5


def build_pc_summary(profile_dict: dict[str, Any]) -> dict[str, Any]:
    """Deterministically compute honest plain-language PC verdict, hardware facts, and limits."""
    mem = profile_dict.get("memory") or {}
    disk = profile_dict.get("disk") or {}
    cpu = profile_dict.get("cpu") or {}
    gpu = profile_dict.get("gpu") or {}
    total_ram = float(mem.get("total_gb") or 0.0)
    avail_ram = float(mem.get("available_gb") or 0.0)
    free_disk = float(disk.get("free_gb") or 0.0)
    gpu_detected = bool(gpu.get("detected"))
    gpu_name = str(gpu.get("name") or "").strip()
    vram_gb = float(gpu.get("vram_gb") or 0.0)
    dedicated_gpu = _is_dedicated_gpu(gpu)

    cpu_name = str(cpu.get("name") or "Processore locale").strip()
    cpu_cores = cpu.get("physical_cores")
    cpu_threads = cpu.get("logical_threads")
    cpu_arch = str(cpu.get("architecture") or "—").strip()
    raw_instr = [str(i).upper() for i in (cpu.get("instructions") or [])]
    has_avx2 = any("AVX2" in i for i in raw_instr)
    has_neon = any("NEON" in i for i in raw_instr)
    instr_str = ", ".join(raw_instr)
    if has_avx2 or has_neon:
        accel_label = f"{instr_str} presenti — velocizzano i modelli su CPU"
    elif instr_str:
        accel_label = f"{instr_str} (AVX2/NEON assente — esecuzione CPU più lenta)"
    else:
        accel_label = "AVX2/NEON assente (esecuzione CPU più lenta)"

    os_label = str(profile_dict.get("os_label") or "").strip()
    os_platform = str(profile_dict.get("os_platform") or "").strip()
    os_arch = str(profile_dict.get("os_arch") or "").strip()
    os_build = str(profile_dict.get("os_build") or "").strip()
    if os_label and os_platform and os_platform not in os_label:
        os_summary = f"{os_label} ({os_platform})"
    else:
        os_summary = os_label or os_platform or "—"

    arch_parts = [p for p in (os_arch or cpu_arch, os_build) if p and p != "—"]
    os_arch_label = ", ".join(arch_parts) if arch_parts else "—"

    mem_type = str(mem.get("memory_type") or "").strip()
    channels_hint = str(mem.get("channels_hint") or "").strip()
    if mem_type and channels_hint:
        ram_type_label = f"{mem_type} {channels_hint} ({total_ram:.1f} GB)"
    elif mem_type:
        ram_type_label = f"{mem_type} ({total_ram:.1f} GB)"
    elif total_ram > 0:
        ram_type_label = f"{total_ram:.1f} GB"
    else:
        ram_type_label = "—"

    cpu_summary = f"{cpu_name} ({cpu_cores} core / {cpu_threads} thread, {cpu_arch})" if (cpu_cores and cpu_threads) else cpu_name
    if dedicated_gpu:
        gpu_status_label = "Sì — GPU dedicata rilevata"
        gpu_summary = f"{gpu_name} ({vram_gb:.1f} GB VRAM dedicata)"
        gpu_inline_label = f"{gpu_name} • {vram_gb:.1f} GB VRAM dedicata"
        gpu_note = f"{gpu_name} ({vram_gb:.1f} GB VRAM dedicata): accelera notevolmente i modelli locali compatibili."
    elif gpu_detected and gpu_name:
        gpu_status_label = "No — nessuna GPU dedicata"
        vram_part = f" (fino a {vram_gb:.1f} GB condivisi con la RAM)" if vram_gb > 0 else ""
        gpu_summary = f"{gpu_name}{vram_part}"
        gpu_inline_label = (
            f"{gpu_name} integrata • fino a {vram_gb:.1f} GB condivisi (nessuna VRAM dedicata)"
            if vram_gb > 0
            else f"{gpu_name} integrata (nessuna VRAM dedicata)"
        )
        gpu_note = f"{gpu_name} integrata{vram_part}: i modelli girano soprattutto su CPU."
    else:
        gpu_status_label = "No — nessuna GPU dedicata"
        gpu_summary = "Sola CPU"
        gpu_inline_label = "Nessuna GPU dedicata (esecuzione su CPU)"
        gpu_note = "Nessuna scheda video dedicata rilevata: i modelli girano interamente su CPU."

    specs_items = [
        {"label": "Sistema operativo", "value": os_label or os_platform or "—"},
        {"label": "Architettura", "value": os_arch_label},
        {"label": "RAM", "value": ram_type_label},
        {"label": "GPU / VRAM", "value": gpu_inline_label},
    ]

    # Traffic-light RAM status with practical threshold scaled by total RAM
    if total_ram >= 14.0:
        ram_danger_thr, ram_warn_thr = 2.0, 3.5
    else:
        ram_danger_thr, ram_warn_thr = 1.5, 2.5

    if avail_ram > 0 and avail_ram < ram_danger_thr:
        ram_status = {
            "level": "danger",
            "label": "Poca RAM libera",
            "advice": "Chiudi browser o programmi pesanti prima di avviare anche un modello leggero.",
        }
    elif avail_ram > 0 and avail_ram < ram_warn_thr:
        ram_status = {
            "level": "warn",
            "label": "RAM quasi piena",
            "advice": "Chiudi qualche scheda del browser o app pesante per avere più spazio per l'AI.",
        }
    else:
        ram_status = {
            "level": "ok",
            "label": "RAM disponibile",
            "advice": "Hai abbastanza memoria libera per avviare modelli leggeri senza rallentare il PC.",
        }

    low_ram_warning = ""
    if avail_ram > 0 and avail_ram < 3.5:
        low_ram_warning = (
            f"Attenzione: ora hai solo {avail_ram:.1f} GB di RAM liberi. "
            "Chiudi browser o programmi pesanti prima di avviare anche un modello leggero."
        )

    # Traffic-light Disk status
    if free_disk > 0 and free_disk < 8.0:
        disk_status = {
            "level": "danger",
            "label": "Spazio quasi esaurito",
            "advice": "Libera spazio su disco prima di scaricare nuovi modelli locali.",
        }
    elif free_disk > 0 and free_disk < 20.0:
        disk_status = {
            "level": "warn",
            "label": "Spazio limitato",
            "advice": "Spazio sufficiente per 1–2 modelli leggeri.",
        }
    else:
        disk_status = {
            "level": "ok",
            "label": "Buono spazio libero",
            "advice": "Sufficiente per diversi modelli leggeri e medi.",
        }

    can_do: list[str] = [
        "Scrivere e riscrivere email, messaggi e bozze in locale",
        "Riassumere PDF, contratti e documenti di testo",
        "Tradurre testi offline in totale privacy",
        "Fare domande veloci, spiegazioni e brainstorming",
    ]
    cannot_do: list[str] = []

    example_models: list[str] = []

    if total_ram >= 28.0 or (dedicated_gpu and vram_gb >= 12.0):
        tier = "advanced"
        headline = "Il tuo PC è pronto per modelli medi e avanzati"
        detail = (
            f"Hai {total_ram:.1f} GB di RAM"
            + (f" e una GPU dedicata da {vram_gb:.1f} GB VRAM" if dedicated_gpu else " (senza GPU dedicata)")
            + ": puoi usare comodamente modelli leggeri, medi e avanzati."
        )
        can_do.append("Usare modelli medi e avanzati (~7B–14B e oltre) in locale")
        if dedicated_gpu:
            can_do.append(f"Accelerare le risposte con la GPU dedicata ({vram_gb:.1f} GB VRAM)")
        example_models = ["Qwen 2.5 14B", "Mistral Small", "DeepSeek R1 14B", "Llama 3.1 8B"]
        cannot_do.append(
            "Da NON usare su un solo PC: modelli giganti da 70B+ (es. Llama 70B, DeepSeek 70B) restano troppo pesanti o lenti"
        )
    elif dedicated_gpu and total_ram >= 12.0 and vram_gb >= 4.0:
        tier = "medium"
        headline = "Il tuo PC gestisce bene modelli leggeri e medi"
        detail = (
            f"Hai {total_ram:.1f} GB di RAM e una GPU dedicata da {vram_gb:.1f} GB VRAM: "
            "i modelli leggeri e medi (fino a ~7B–9B) girano in modo fluido."
        )
        can_do.append("Usare modelli leggeri e medi (~3B–9B parametri)")
        can_do.append(f"Accelerare le risposte con la GPU dedicata ({vram_gb:.1f} GB VRAM)")
        example_models = ["Qwen 2.5 7B", "Llama 3.1 8B", "Mistral 7B", "Gemma 2 9B", "Phi-3 Mini"]
        cannot_do.append(
            "Girano ma lentamente: modelli da 13B–14B (es. Qwen 2.5 14B) possono riempire la VRAM e rallentare il sistema"
        )
        cannot_do.append(
            "Da NON usare su questo PC: modelli grandi da 30B o 70B+ (es. Qwen 32B, DeepSeek 32B/70B, Llama 70B)"
        )
    elif total_ram > 10.0:
        tier = "light"
        headline = "Il tuo PC gestisce bene i modelli leggeri (fino a ~4B)"
        detail = (
            f"Hai {total_ram:.1f} GB di RAM ma nessuna scheda video dedicata: lavorerai soprattutto su CPU. "
            "I modelli leggeri (1B–4B) sono veloci e usabili; quelli medi (7B–9B) si avviano ma sono "
            "sensibilmente lenti e occupano molta memoria."
        )
        can_do.append("Usare modelli leggeri (1B–4B parametri) in modo fluido su CPU")
        example_models = ["Gemma 2 2B", "Llama 3.2 3B", "Qwen 2.5 3B", "Phi-3 Mini", "SmolLM2 1.7B"]
        cannot_do.append(
            "Girano ma molto lentamente: modelli medi da 7B–9B (es. Qwen 2.5 7B, Llama 3.1 8B, Qwen 3.5 9B) su sola CPU sono sensibilmente lenti e occupano molta memoria"
        )
        cannot_do.append(
            "Da NON usare su questo PC: modelli grandi da 13B–14B, 30B o 70B+ (es. Qwen 14B/32B, DeepSeek 32B/70B, Llama 70B) superano la memoria disponibile o bloccano il sistema"
        )
    else:
        tier = "ultra-light"
        headline = "Il tuo PC è adatto solo a modelli molto leggeri (1B–2B)"
        detail = (
            f"Hai {total_ram:.1f} GB di RAM e nessuna scheda video dedicata: sui PC con 8 GB e sola CPU "
            "si usano modelli compatti per attività brevi; i modelli medi non sono consigliati."
        )
        can_do.append("Usare modelli molto leggeri (1B–2B parametri) per testi brevi")
        example_models = ["SmolLM2 1.7B", "Qwen 2.5 1.5B", "Gemma 2 2B", "Llama 3.2 1B"]
        cannot_do.append(
            "Girano ma molto lentamente: modelli da 3B–4B (es. Llama 3.2 3B, Phi-3 Mini) possono saturare la RAM libera"
        )
        cannot_do.append(
            "Da NON usare su questo PC: modelli medi o grandi da 7B, 14B, 30B o 70B+ (es. Llama 3.1 8B, Qwen 7B/14B/32B, DeepSeek 32B/70B)"
        )

    if not dedicated_gpu:
        cannot_do.append(
            "Generazione locale di immagini/video pesanti o training è lenta o sconsigliata senza GPU dedicata"
        )
    elif vram_gb < 8.0:
        cannot_do.append(
            "Generazione locale di video pesanti o training richiede più memoria grafica (VRAM)"
        )

    if low_ram_warning:
        cannot_do.append(low_ram_warning)

    if disk_status["level"] == "danger":
        cannot_do.append(
            f"Spazio libero su disco limitato ({free_disk:.1f} GB): libera spazio prima di scaricare nuovi modelli"
        )
    elif free_disk >= 20.0:
        can_do.append(f"Spazio disco sufficiente ({free_disk:.1f} GB liberi) per diversi modelli leggeri e medi")

    return {
        "tier": tier,
        "headline": headline,
        "detail": detail,
        "low_ram_warning": low_ram_warning,
        "has_dedicated_gpu": dedicated_gpu,
        "gpu_status_label": gpu_status_label,
        "gpu_summary": gpu_summary,
        "gpu_note": gpu_note,
        "cpu_summary": cpu_summary,
        "cpu_accel_label": accel_label,
        "os_summary": os_summary,
        "os_arch_label": os_arch_label,
        "ram_type_label": ram_type_label,
        "gpu_inline_label": gpu_inline_label,
        "specs_items": specs_items,
        "has_avx2_or_neon": has_avx2 or has_neon,
        "ram_status": ram_status,
        "disk_status": disk_status,
        "can_do": can_do,
        "example_models": example_models,
        "cannot_do": cannot_do,
    }


def _build_pc_summary(profile_dict: dict[str, Any]) -> dict[str, Any]:
    return build_pc_summary(profile_dict)


def _detect_entry(
    entry: RegistryEntry,
    platform_key: str,
    running_procs: set[str],
    py_pkgs: set[str],
    node_pkgs: dict[str, Path],
    vscode_exts: dict[str, Path],
    check_http: bool = True,
) -> dict[str, Any]:
    detected_paths: list[str] = []
    evidence: list[str] = []

    # 1. Check CLI binaries on PATH
    for bin_name in entry.binary_names:
        resolved = shutil.which(bin_name)
        if resolved:
            detected_paths.append(resolved)
            evidence.append("cli")

    # 2. Check standard desktop application paths
    for raw_path in entry.app_paths.get(platform_key, ()):
        candidate = _expand_path(raw_path)
        if _safe_exists(candidate):
            detected_paths.append(str(candidate))
            evidence.append("app")

    # 3. Check installed Python packages
    for pkg in entry.python_packages:
        norm = pkg.strip().lower().replace("_", "-")
        if norm in py_pkgs:
            evidence.append(f"python:{pkg}")

    # 4. Check installed global Node packages
    for pkg in entry.node_packages:
        hit = node_pkgs.get(pkg.strip().lower())
        if hit is not None:
            detected_paths.append(str(hit))
            evidence.append(f"node:{pkg}")

    # 5. Check installed VS Code / Cursor / Windsurf extensions
    for ext_id in entry.vscode_extensions:
        hit = vscode_exts.get(ext_id.strip().lower())
        if hit is not None:
            detected_paths.append(str(hit))
            evidence.append(f"vscode:{ext_id}")

    installed = len(evidence) > 0

    # Strict running check: exact process executable name OR real HTTP health signature
    running = False
    proc_match = any(p.lower() in running_procs for p in entry.process_names)
    if proc_match:
        running = True
    elif check_http and installed and entry.default_ports and entry.health_endpoint:
        for port in entry.default_ports:
            if _probe_http_health(port, entry.health_endpoint):
                running = True
                break

    # Deduplicate detected paths preserving order
    unique_paths: list[str] = []
    seen_p: set[str] = set()
    for p in detected_paths:
        k = p.lower()
        if k not in seen_p:
            seen_p.add(k)
            unique_paths.append(p)

    return {
        "id": entry.id,
        "name": entry.name,
        "category": entry.category,
        "subcategory": entry.subcategory,
        "description": entry.description,
        "installed": installed,
        "running": running,
        "status_label": ("Acceso" if running else "Spento") if installed else "Non installato",
        "controllable": entry.controllable,
        "adapter_id": entry.adapter_id,
        "detected_paths": unique_paths,
        "evidence": evidence,
        "default_ports": list(entry.default_ports),
    }


def _db_path() -> Path:
    return get_user_data_dir() / "inventory.db"


_FALLBACK_DB_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "inventory.db"


def _connect_cache_db() -> sqlite3.Connection:
    target = _db_path()
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(target), timeout=5.0)
    except OSError:
        _FALLBACK_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(_FALLBACK_DB_PATH), timeout=5.0)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS my_pc_cache (
            cache_key TEXT PRIMARY KEY,
            payload_json TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    return conn


def _read_my_pc_cache() -> dict[str, Any] | None:
    try:
        with contextlib.closing(_connect_cache_db()) as conn:
            row = conn.execute(
                "SELECT payload_json, updated_at FROM my_pc_cache WHERE cache_key = 'snapshot'"
            ).fetchone()
            if row:
                data = json.loads(row[0])
                if isinstance(data, dict):
                    data["cached"] = True
                    data["scanned_at"] = row[1]
                    return data
    except (sqlite3.Error, ValueError, OSError):
        pass
    return None


def _write_my_pc_cache(payload: dict[str, Any]) -> None:
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    payload["scanned_at"] = now
    payload["cached"] = False
    try:
        with contextlib.closing(_connect_cache_db()) as conn:
            conn.execute(
                """
                INSERT INTO my_pc_cache (cache_key, payload_json, updated_at)
                VALUES ('snapshot', ?, ?)
                ON CONFLICT(cache_key) DO UPDATE SET
                    payload_json = excluded.payload_json,
                    updated_at = excluded.updated_at
                """,
                (json.dumps(payload), now),
            )
            conn.commit()
    except (sqlite3.Error, OSError):
        pass


def _build_simple_environment(
    detected_runtimes: list[dict[str, Any]],
    detected_harnesses: list[dict[str, Any]],
    runtime_models: list[dict[str, Any]],
    orphan_models: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build the 3-row concise summary for the bottom card of My PC."""
    # 1. Installed engines/agents (structured + text)
    installed_engines: list[dict[str, Any]] = []
    for r in detected_runtimes:
        if r.get("name"):
            installed_engines.append(
                {
                    "id": str(r.get("id") or ""),
                    "name": str(r.get("name")),
                    "category": "runtime",
                    "status_label": "Installato",
                    "running": bool(r.get("running")),
                }
            )
    for h in detected_harnesses:
        if h.get("name"):
            installed_engines.append(
                {
                    "id": str(h.get("id") or ""),
                    "name": str(h.get("name")),
                    "category": "harness",
                    "status_label": "Installato",
                    "running": bool(h.get("running")),
                }
            )
    installed_names = [item["name"] for item in installed_engines]
    engines_text = ", ".join(installed_names) if installed_names else "Nessuno"

    # 2. Installed models (count + pill preview of names)
    all_models = list(runtime_models) + list(orphan_models)
    total_models = len(all_models)
    models_preview: list[str] = []
    models_remaining = 0
    if total_models == 0:
        models_text = "Nessuno"
    else:
        all_names = [str(m.get("name")) for m in all_models if m.get("name")]
        models_preview = all_names[:4]
        models_remaining = max(0, total_models - len(models_preview))
        preview_names = all_names[:3]
        suffix = ", …" if total_models > 3 else ""
        label_word = "modello" if total_models == 1 else "modelli"
        models_text = (
            f"{total_models} {label_word} ({', '.join(preview_names)}{suffix})"
            if preview_names
            else f"{total_models} {label_word}"
        )

    # 3. Currently active in RAM (live check)
    active_parts: list[str] = []
    try:
        status_snap = get_status_snapshot().to_dict()
        loaded = status_snap.get("loaded_models") or []
        for lm in loaded:
            name = str(lm.get("name") or "").strip()
            size_gb = float(lm.get("size_gb") or 0.0)
            if name:
                active_parts.append(f"{name} ({size_gb:.1f} GB)" if size_gb > 0 else name)
        running_services = [
            str(s.get("name")) for s in (status_snap.get("services") or []) if s.get("running") and s.get("name")
        ]
    except Exception:
        running_services = []

    if not running_services:
        running_services = [
            str(r.get("name")) for r in detected_runtimes if r.get("running") and r.get("name")
        ]

    if active_parts:
        active_now_text = f"In RAM ora: {', '.join(active_parts)}"
        if running_services:
            active_now_text += f" • Motori attivi: {', '.join(running_services)}"
        has_active_now = True
    elif running_services:
        active_now_text = f"Motori attivi ora: {', '.join(running_services)} (nessun modello caricato in RAM)"
        has_active_now = True
    else:
        active_now_text = "Nessun modello o motore AI è attualmente attivo in RAM"
        has_active_now = False

    return {
        "installed_engines": installed_engines,
        "installed_engines_text": engines_text,
        "installed_models_preview": models_preview,
        "installed_models_remaining": models_remaining,
        "installed_models_text": models_text,
        "active_now_text": active_now_text,
        "has_active_now": has_active_now,
        "total_models_count": total_models,
    }


def get_my_pc_snapshot(force_scan: bool = False) -> dict[str, Any]:
    """Return full My PC diagnostics, detected engines/harnesses, and offline models."""
    if not force_scan:
        cached = _read_my_pc_cache()
        if cached is not None:
            # Refresh live hardware/RAM readout and active-in-RAM status
            profile_dict = get_hardware_profile().to_dict()
            cached["hardware"] = profile_dict
            cached["summary"] = _build_pc_summary(profile_dict)
            cached["builtin_engine"] = detect_builtin_engine_status()
            cached["simple_environment"] = _build_simple_environment(
                cached.get("detected_runtimes") or [],
                cached.get("detected_harnesses") or [],
                cached.get("runtime_models") or [],
                cached.get("orphan_models") or [],
            )
            return cached

    platform_key = sys.platform if sys.platform in ("win32", "darwin") else "linux"
    profile_dict = get_hardware_profile(refresh=force_scan).to_dict()
    settings = load_settings()
    custom_dirs: list[str] = list(settings.get("custom_scan_dirs") or [])

    running_procs = _collect_running_process_names()
    py_pkgs = _collect_installed_python_packages()
    node_pkgs = _collect_global_node_packages()
    vscode_exts = _collect_vscode_extensions()

    detected_runtimes: list[dict[str, Any]] = []
    other_runtimes: list[dict[str, Any]] = []
    detected_harnesses: list[dict[str, Any]] = []
    other_harnesses: list[dict[str, Any]] = []
    runtime_models: list[dict[str, Any]] = []
    runtime_model_paths: set[str] = set()

    for entry in REGISTRY:
        item = _detect_entry(
            entry=entry,
            platform_key=platform_key,
            running_procs=running_procs,
            py_pkgs=py_pkgs,
            node_pkgs=node_pkgs,
            vscode_exts=vscode_exts,
        )

        # Offline disk model scan for supported runtimes (visible even when engine is stopped)
        if entry.category == "runtime" and entry.model_dirs.get(platform_key):
            dirs = [_expand_path(d) for d in entry.model_dirs.get(platform_key, ())]
            if entry.id == "ollama":
                found_models = _scan_ollama_manifests(dirs)
            else:
                found_models = []
                for d in dirs:
                    found_models.extend(
                        _scan_generic_model_dir(
                            root=d,
                            max_depth=_MAX_RUNTIME_MODEL_DEPTH,
                            runtime_id=entry.id,
                            runtime_label=entry.name,
                        )
                    )
            for m in found_models:
                m["status_label"] = "Pronto — motore attivo" if item["running"] else "Pronto — motore spento"
                runtime_models.append(m)
                runtime_model_paths.add(str(m.get("path", "")).lower())

        if entry.category == "runtime":
            if item["installed"]:
                detected_runtimes.append(item)
            else:
                other_runtimes.append(item)
        else:
            if item["installed"]:
                detected_harnesses.append(item)
            else:
                other_harnesses.append(item)

    # Standalone orphan model scanner (OCR, PII, embedding, GGUF, ONNX, etc.)
    orphan_models: list[dict[str, Any]] = []
    seen_orphan_paths: set[str] = set()
    for scan_dir in _default_orphan_scan_dirs(custom_dirs):
        for m in _scan_generic_model_dir(root=scan_dir, max_depth=_MAX_SCAN_DEPTH):
            key = str(m.get("path", "")).lower()
            if key in runtime_model_paths or key in seen_orphan_paths:
                continue
            seen_orphan_paths.add(key)
            m["status_label"] = "Trovato su disco"
            orphan_models.append(m)

    runtime_count = len(runtime_models)
    orphan_count = len(orphan_models)
    total_models = runtime_count + orphan_count
    if total_models == 0:
        models_msg = "Nessun modello locale rilevato al momento sul disco."
    elif runtime_count > 0 and orphan_count > 0:
        models_msg = f"Trovati {runtime_count} modelli nei motori locali e {orphan_count} file modello standalone su disco."
    elif runtime_count > 0:
        models_msg = f"Trovati {runtime_count} modelli nei motori locali."
    else:
        models_msg = f"Trovati {orphan_count} file modello standalone su disco."

    payload: dict[str, Any] = {
        "summary": _build_pc_summary(profile_dict),
        "hardware": profile_dict,
        "builtin_engine": detect_builtin_engine_status(),
        "detected_runtimes": detected_runtimes,
        "detected_harnesses": detected_harnesses,
        "models_summary": {
            "runtime_count": runtime_count,
            "orphan_count": orphan_count,
            "total_count": total_models,
            "message": models_msg,
        },
        "simple_environment": _build_simple_environment(
            detected_runtimes,
            detected_harnesses,
            runtime_models,
            orphan_models,
        ),
        "runtime_models": runtime_models,
        "orphan_models": orphan_models,
        "other_runtimes": other_runtimes,
        "other_harnesses": other_harnesses,
        "custom_scan_dirs": custom_dirs,
        "total_supported_count": len(REGISTRY),
        "scanned_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "cached": False,
    }
    _write_my_pc_cache(payload)
    return payload
