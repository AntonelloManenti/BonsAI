"""Local inventory scanner & SQLite cache for BonsAI.

Separates local AI discovery into 5 clear categories:
1. text_models        — LLM/SLM/VLM managed by Ollama, LM Studio, llama.cpp
2. specialized_models — standalone ONNX, PaddleOCR, PII, embedding, GGUF files
3. runtimes           — Ollama, LM Studio, llama.cpp, colibri with real state
4. ai_apps            — installed AI apps, harnesses, editors and agents
5. cloud_keys         — read-only presence check (NEVER exposes secret values!)
"""

from __future__ import annotations

import contextlib
import json
import os
import shutil
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from bonsai.adapters import get_adapters
from bonsai.hardware.common import bytes_to_gb
from bonsai.services.monitor import detect_services
from bonsai.settings import load_settings

_MODEL_EXTENSIONS: frozenset[str] = frozenset(
    {".onnx", ".pdmodel", ".gguf", ".safetensors", ".bin", ".pt"}
)
_MIN_MODEL_BYTES = 1 * 1024 * 1024  # Ignore tiny helper/config files (< 1 MB)
_MAX_SCAN_DEPTH = 5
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
        "cache",
        "code cache",
        "gpucache",
        "temp",
        "tmp",
        "crashpad",
    }
)

_CLOUD_ENV_VARS: tuple[tuple[str, str], ...] = (
    ("OPENAI_API_KEY", "OpenAI"),
    ("ANTHROPIC_API_KEY", "Anthropic (Claude)"),
    ("GEMINI_API_KEY", "Google Gemini"),
    ("GOOGLE_API_KEY", "Google AI"),
    ("GROQ_API_KEY", "Groq"),
    ("MISTRAL_API_KEY", "Mistral"),
    ("OPENROUTER_API_KEY", "OpenRouter"),
    ("DEEPSEEK_API_KEY", "DeepSeek"),
    ("COHERE_API_KEY", "Cohere"),
    ("HF_TOKEN", "Hugging Face"),
    ("HUGGINGFACE_API_KEY", "Hugging Face"),
)

_VSCODE_KEY_MARKERS: tuple[tuple[str, str], ...] = (
    ("openai", "OpenAI"),
    ("anthropic", "Anthropic (Claude)"),
    ("gemini", "Google Gemini"),
    ("groq", "Groq"),
    ("mistral", "Mistral"),
    ("openrouter", "OpenRouter"),
    ("deepseek", "DeepSeek"),
)

_AI_EXTENSION_MARKERS: tuple[tuple[str, str], ...] = (
    ("github.copilot", "GitHub Copilot"),
    ("continue.continue", "Continue"),
    ("saoudrizwan.claude-dev", "Cline"),
    ("rooveterinaryinc.roo-cline", "Roo Code"),
    ("codeium.codeium", "Codeium / Windsurf"),
    ("tabnine.tabnine", "Tabnine"),
)


def _default_inventory_db_path() -> Path:
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA")
        if base:
            return Path(base) / "BonsAI" / "inventory.db"
    elif sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "BonsAI" / "inventory.db"
    return Path.home() / ".bonsai" / "inventory.db"


_FALLBACK_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "inventory.db"


def _connect_db(db_path: Path | None = None) -> sqlite3.Connection:
    target = db_path or _default_inventory_db_path()
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(target), timeout=5.0)
    except OSError:
        _FALLBACK_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(_FALLBACK_DB_PATH), timeout=5.0)

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS inventory_cache (
            cache_key TEXT PRIMARY KEY,
            payload_json TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    return conn


def _read_cache(cache_key: str, db_path: Path | None = None) -> tuple[Any | None, str]:
    try:
        with contextlib.closing(_connect_db(db_path)) as conn:
            row = conn.execute(
                "SELECT payload_json, updated_at FROM inventory_cache WHERE cache_key = ?",
                (cache_key,),
            ).fetchone()
            if row:
                return json.loads(row[0]), str(row[1])
    except (sqlite3.Error, ValueError, OSError):
        pass
    return None, ""


def _write_cache(cache_key: str, payload: Any, db_path: Path | None = None) -> str:
    now_iso = datetime.now(timezone.utc).isoformat()
    try:
        with contextlib.closing(_connect_db(db_path)) as conn:
            conn.execute(
                """
                INSERT INTO inventory_cache (cache_key, payload_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(cache_key) DO UPDATE SET
                    payload_json = excluded.payload_json,
                    updated_at = excluded.updated_at
                """,
                (cache_key, json.dumps(payload, ensure_ascii=False), now_iso),
            )
            conn.commit()
    except (sqlite3.Error, OSError):
        pass
    return now_iso


def _classify_specialized_file(file_path: Path) -> tuple[str, str]:
    """Return (friendly_category, friendly_description) for a standalone model file."""
    lower = str(file_path).lower()
    if any(k in lower for k in ("paddleocr", "paddlex", "ch_pp-ocr", "ppocr", "ocr")):
        return "OCR", "Strumento per lettura testo da immagini e PDF."
    if any(k in lower for k in ("rizzo", "pii", "presidio", "anonym", "ner")):
        return "Anonimizzazione PII", "Riconoscimento e protezione dati sensibili."
    if any(k in lower for k in ("whisper", "stt", "speech", "vad", "silero")):
        return "Audio / Voce", "Trascrizione o rilevamento vocale locale."
    if any(k in lower for k in ("embed", "bge", "e5", "minilm", "rerank")):
        return "Embedding / Ricerca", "Indicizzazione e ricerca nei documenti."
    ext = file_path.suffix.lower()
    if ext == ".onnx":
        return "Modello ONNX", "Modello locale ottimizzato per CPU."
    if ext == ".pdmodel":
        return "Modello Paddle", "Modello locale formato PaddlePaddle."
    if ext == ".gguf":
        return "Modello GGUF", "Modello quantizzato locale."
    return "Modello locale", "File modello trovato sul tuo computer."


def _default_scan_roots() -> list[tuple[Path, str]]:
    home = Path.home()
    roots: list[tuple[Path, str]] = [
        (home / ".cache" / "huggingface", "Hugging Face Cache"),
        (home / ".paddleocr", "PaddleOCR"),
        (home / ".paddlex", "PaddleX"),
        (home / ".local" / "share", "Dati locali"),
    ]
    local_app = os.environ.get("LOCALAPPDATA")
    if local_app:
        la = Path(local_app)
        # Targeted AI folders inside %LOCALAPPDATA% to stay fast & light
        for sub in ("paddleocr", "paddlex", "rizzo", "models", "huggingface", "onnxruntime", "whisper"):
            roots.append((la / sub, f"LocalAppData/{sub}"))
    return roots


def _is_excluded_runtime_dir(path: Path) -> bool:
    lower = str(path).lower().replace("\\", "/")
    return "/.ollama/" in lower or "/.lmstudio/" in lower or "/lm-studio/" in lower


def scan_specialized_models(custom_dirs: list[str] | None = None) -> list[dict[str, Any]]:
    """Lightweight bounded-depth scan for standalone AI model files outside Ollama/LM Studio."""
    roots = _default_scan_roots()
    for custom in custom_dirs or []:
        p = Path(custom).expanduser()
        if p.is_dir():
            roots.append((p, p.name or str(p)))

    results: list[dict[str, Any]] = []
    seen_files: set[str] = set()

    for root, source_label in roots:
        if not root.is_dir():
            continue
        root_depth = len(root.parts)
        for current, dirs, files in os.walk(root, followlinks=False):
            current_path = Path(current)
            depth = len(current_path.parts) - root_depth
            if depth >= _MAX_SCAN_DEPTH:
                dirs[:] = []
            else:
                dirs[:] = [
                    d
                    for d in dirs
                    if d.lower() not in _SKIP_DIR_NAMES and not _is_excluded_runtime_dir(current_path / d)
                ]

            if _is_excluded_runtime_dir(current_path):
                continue

            for filename in files:
                fp = current_path / filename
                ext = fp.suffix.lower()
                if ext not in _MODEL_EXTENSIONS:
                    continue
                try:
                    stat = fp.stat()
                except OSError:
                    continue
                if stat.st_size < _MIN_MODEL_BYTES:
                    continue
                key = str(fp.resolve()).lower()
                if key in seen_files:
                    continue
                seen_files.add(key)
                category, desc = _classify_specialized_file(fp)
                results.append(
                    {
                        "id": f"local:{fp.name}:{stat.st_size}",
                        "name": fp.stem if ext != ".pdmodel" else fp.parent.name,
                        "filename": fp.name,
                        "extension": ext.lstrip(".").upper(),
                        "category": category,
                        "description": desc,
                        "source": source_label,
                        "disk_gb": bytes_to_gb(stat.st_size),
                        "size_mb": round(stat.st_size / (1024 * 1024), 1),
                        "path": str(fp),
                    }
                )

    results.sort(key=lambda item: (item["category"], -item["size_mb"], item["name"].lower()))
    return results


def _vscode_extensions_dir() -> Path:
    return Path.home() / ".vscode" / "extensions"


def _vscode_settings_path() -> Path:
    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA")
        if appdata:
            return Path(appdata) / "Code" / "User" / "settings.json"
    elif sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Code" / "User" / "settings.json"
    return Path.home() / ".config" / "Code" / "User" / "settings.json"


def detect_ai_apps() -> list[dict[str, Any]]:
    """Detect installed AI desktop apps, harnesses, agents, and editors."""
    home = Path.home()
    local_app = Path(os.environ.get("LOCALAPPDATA") or (home / "AppData" / "Local"))
    apps: list[dict[str, Any]] = []

    candidates: list[tuple[str, str, str, list[Path], str | None]] = [
        (
            "antigravity",
            "Antigravity",
            "Editor / Agente AI",
            [
                local_app / "Programs" / "Antigravity" / "Antigravity.exe",
                home / ".gemini" / "antigravity",
                Path("/Applications/Antigravity.app"),
            ],
            "antigravity",
        ),
        (
            "claude-desktop",
            "Claude Desktop",
            "App Desktop AI",
            [
                local_app / "AnthropicClaude" / "claude.exe",
                local_app / "Programs" / "Claude" / "Claude.exe",
                Path("/Applications/Claude.app"),
            ],
            None,
        ),
        (
            "chatgpt-desktop",
            "ChatGPT Desktop",
            "App Desktop AI",
            [
                Path("/Applications/ChatGPT.app"),
                local_app / "Programs" / "ChatGPT" / "ChatGPT.exe",
            ],
            None,
        ),
        (
            "cursor",
            "Cursor",
            "Editor AI",
            [
                local_app / "Programs" / "cursor" / "Cursor.exe",
                Path("/Applications/Cursor.app"),
            ],
            "cursor",
        ),
        (
            "windsurf",
            "Windsurf",
            "Editor AI",
            [
                local_app / "Programs" / "Windsurf" / "Windsurf.exe",
                Path("/Applications/Windsurf.app"),
            ],
            "windsurf",
        ),
        (
            "open-webui",
            "Open WebUI",
            "Interfaccia Web AI",
            [
                home / ".open-webui",
            ],
            "open-webui",
        ),
        (
            "continue",
            "Continue",
            "Agente coding locale",
            [
                home / ".continue",
            ],
            None,
        ),
        (
            "jan",
            "Jan",
            "App Desktop AI locale",
            [
                local_app / "Programs" / "jan" / "Jan.exe",
                home / "jan",
                Path("/Applications/Jan.app"),
            ],
            None,
        ),
    ]

    for app_id, name, role, paths, cmd in candidates:
        found = any(p.exists() for p in paths) or (cmd is not None and shutil.which(cmd) is not None)
        if found:
            apps.append({"id": app_id, "name": name, "role": role, "status": "Installato"})

    # VS Code + installed AI extensions
    vscode_found = (
        shutil.which("code") is not None
        or (local_app / "Programs" / "Microsoft VS Code" / "Code.exe").exists()
        or Path("/Applications/Visual Studio Code.app").exists()
    )
    if vscode_found:
        ext_dir = _vscode_extensions_dir()
        ai_exts: list[str] = []
        if ext_dir.is_dir():
            try:
                names = [p.name.lower() for p in ext_dir.iterdir() if p.is_dir()]
                for marker, label in _AI_EXTENSION_MARKERS:
                    if any(n.startswith(marker) for n in names):
                        ai_exts.append(label)
            except OSError:
                pass
        role = f"Editor con {', '.join(ai_exts)}" if ai_exts else "Editor codice"
        apps.append({"id": "vscode", "name": "VS Code", "role": role, "status": "Installato"})

    return apps


def detect_cloud_api_keys() -> list[dict[str, Any]]:
    """Read-only presence check for configured cloud API keys.

    PRIVACY GUARANTEE: never returns, logs, or stores any API key value.
    """
    found: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()

    for env_name, service in _CLOUD_ENV_VARS:
        val = os.environ.get(env_name, "")
        if val and val.strip():
            key = (service, "Variabile di sistema")
            if key not in seen:
                seen.add(key)
                found.append(
                    {
                        "service": service,
                        "key_name": env_name,
                        "source": "Variabile di sistema",
                        "present": True,
                    }
                )

    vscode_settings = _vscode_settings_path()
    if vscode_settings.is_file():
        try:
            raw = json.loads(vscode_settings.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                for cfg_key, cfg_val in raw.items():
                    if not isinstance(cfg_key, str):
                        continue
                    lk = cfg_key.lower()
                    if "apikey" not in lk and "api_key" not in lk and "token" not in lk:
                        continue
                    if not isinstance(cfg_val, str) or not cfg_val.strip():
                        continue
                    for marker, service in _VSCODE_KEY_MARKERS:
                        if marker in lk:
                            entry_key = (service, "VS Code")
                            if entry_key not in seen:
                                seen.add(entry_key)
                                found.append(
                                    {
                                        "service": service,
                                        "key_name": cfg_key,
                                        "source": "VS Code",
                                        "present": True,
                                    }
                                )
                            break
        except (OSError, ValueError):
            pass

    return found


def get_full_inventory(
    *,
    force_scan: bool = False,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Build the 5-category inventory using live checks + SQLite offline cache."""
    settings = load_settings()
    custom_dirs = list(settings.get("custom_scan_dirs") or [])

    services = {s.id: s for s in detect_services()}
    text_models: list[dict[str, Any]] = []
    runtimes: list[dict[str, Any]] = []
    model_counts_by_runtime: dict[str, int] = {}

    for adapter in get_adapters():
        svc = services.get(adapter.service_id)
        running = bool(svc and svc.running)
        installed = adapter.is_installed()
        adapter_items = adapter.list_items()
        models = [item.to_dict() for item in adapter_items if item.kind == "model"]
        for m in models:
            m["runtime_running"] = running
            text_models.append(m)
        model_counts_by_runtime[adapter.service_id] = len(models)

        runtimes.append(
            {
                "id": adapter.service_id,
                "name": adapter.display_name,
                "installed": installed,
                "running": running,
                "model_count": len(models),
                "note": (svc.note if svc else "Not running"),
            }
        )

    # Persist text_models snapshot in SQLite cache (keeps inventory resilient offline)
    if text_models:
        _write_cache("text_models", text_models, db_path=db_path)
    else:
        cached_models, _ = _read_cache("text_models", db_path=db_path)
        if isinstance(cached_models, list) and cached_models:
            # Mark cached models with real runtime status
            for m in cached_models:
                rid = str(m.get("runtime") or "")
                svc = services.get(rid)
                m["runtime_running"] = bool(svc and svc.running)
                m["loaded_in_ram"] = False
            text_models = cached_models

    # Standalone specialized models scan (cached for snappy UI load)
    specialized_models, last_scan = (None, "") if force_scan else _read_cache("specialized_models", db_path=db_path)
    if force_scan or specialized_models is None:
        specialized_models = scan_specialized_models(custom_dirs=custom_dirs)
        last_scan = _write_cache("specialized_models", specialized_models, db_path=db_path)

    ai_apps = detect_ai_apps()
    cloud_keys = detect_cloud_api_keys()

    return {
        "text_models": text_models,
        "specialized_models": specialized_models,
        "runtimes": runtimes,
        "ai_apps": ai_apps,
        "cloud_keys": cloud_keys,
        "custom_scan_dirs": custom_dirs,
        "last_scan": last_scan,
    }
