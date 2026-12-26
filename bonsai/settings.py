"""Local user settings persistence (settings.json) with Setup -> App language handoff."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

SUPPORTED_LANGUAGES: tuple[str, ...] = (
    "en",
    "it",
    "es",
    "fr",
    "de",
    "pt",
    "ar",
    "zh",
    "ja",
    "ko",
    "hi",
)
DEFAULT_LANGUAGE = "en"


def _default_settings_path() -> Path:
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA")
        if base:
            return Path(base) / "BonsAI" / "settings.json"
    elif sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "BonsAI" / "settings.json"
    return Path.home() / ".bonsai" / "settings.json"


_FALLBACK_SETTINGS_PATH = Path(__file__).resolve().parent.parent / "data" / "settings.json"
SETTINGS_PATH = _default_settings_path()


def _resolve_readable_path(path: Path = SETTINGS_PATH) -> Path:
    if path.is_file():
        return path
    if _FALLBACK_SETTINGS_PATH.is_file():
        return _FALLBACK_SETTINGS_PATH
    return path


def load_settings(path: Path = SETTINGS_PATH) -> dict[str, Any]:
    """Load user settings, safely falling back to English ('en')."""
    target = _resolve_readable_path(path)
    data: dict[str, Any] = {"language": DEFAULT_LANGUAGE}
    if not target.is_file():
        return data
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            lang = str(raw.get("language") or DEFAULT_LANGUAGE).strip().lower()[:2]
            data["language"] = lang if lang in SUPPORTED_LANGUAGES else DEFAULT_LANGUAGE
    except (OSError, ValueError):
        pass
    return data


def save_settings(language: str, path: Path = SETTINGS_PATH) -> dict[str, Any]:
    """Persist selected language to settings.json (with writable fallback)."""
    clean = str(language or DEFAULT_LANGUAGE).strip().lower()[:2]
    if clean not in SUPPORTED_LANGUAGES:
        clean = DEFAULT_LANGUAGE
    payload: dict[str, Any] = {"language": clean}

    target = path
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    except OSError:
        target = _FALLBACK_SETTINGS_PATH
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload
