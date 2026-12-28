"""Local user settings persistence (settings.json) with Setup -> App language handoff."""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Any

from bonsai.identity import get_user_data_dir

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
    return get_user_data_dir() / "settings.json"


_FALLBACK_SETTINGS_PATH = Path(__file__).resolve().parent.parent / "data" / "settings.json"
SETTINGS_PATH = _default_settings_path()


def _resolve_readable_path(path: Path = SETTINGS_PATH) -> Path:
    if path.is_file():
        return path
    if path == SETTINGS_PATH and _FALLBACK_SETTINGS_PATH.is_file():
        return _FALLBACK_SETTINGS_PATH
    return path


def _write_json(payload: dict[str, Any], path: Path = SETTINGS_PATH) -> dict[str, Any]:
    target = path
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    except OSError:
        target = _FALLBACK_SETTINGS_PATH
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def load_settings(path: Path = SETTINGS_PATH) -> dict[str, Any]:
    """Load user settings, safely falling back to English ('en')."""
    target = _resolve_readable_path(path)
    data: dict[str, Any] = {"language": DEFAULT_LANGUAGE, "auto_check_updates": True}
    if not target.is_file():
        return data
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            # Preserve any extra keys (e.g. skipped_version)
            data.update(raw)
            lang = str(raw.get("language") or DEFAULT_LANGUAGE).strip().lower()[:2]
            data["language"] = lang if lang in SUPPORTED_LANGUAGES else DEFAULT_LANGUAGE
            skipped = raw.get("skipped_version")
            if skipped is not None:
                clean_skipped = str(skipped).strip()
                if clean_skipped:
                    data["skipped_version"] = clean_skipped
                else:
                    data.pop("skipped_version", None)
            if "auto_check_updates" in raw:
                data["auto_check_updates"] = bool(raw.get("auto_check_updates"))
            else:
                data["auto_check_updates"] = True
            custom_dirs = raw.get("custom_scan_dirs")
            if isinstance(custom_dirs, list):
                data["custom_scan_dirs"] = [
                    str(d).strip() for d in custom_dirs if isinstance(d, str) and d.strip()
                ]
            else:
                data["custom_scan_dirs"] = []
            raw_stats = raw.get("home_activity_stats")
            if isinstance(raw_stats, dict):
                clean_stats: dict[str, dict[str, Any]] = {}
                for k, v in raw_stats.items():
                    if isinstance(k, str) and k.strip() and isinstance(v, dict):
                        try:
                            count = max(0, int(v.get("use_count", 0)))
                        except (TypeError, ValueError):
                            count = 0
                        try:
                            last_used = float(v.get("last_used_at", 0.0))
                        except (TypeError, ValueError):
                            last_used = 0.0
                        clean_stats[k.strip()] = {
                            "use_count": count,
                            "last_used_at": last_used,
                        }
                data["home_activity_stats"] = clean_stats
            else:
                data["home_activity_stats"] = {}
            last_id = raw.get("home_last_activity_id")
            data["home_last_activity_id"] = (
                str(last_id).strip() if isinstance(last_id, str) and last_id.strip() else None
            )
    except (OSError, ValueError):
        pass
    if "custom_scan_dirs" not in data:
        data["custom_scan_dirs"] = []
    if "home_activity_stats" not in data:
        data["home_activity_stats"] = {}
    if "home_last_activity_id" not in data:
        data["home_last_activity_id"] = None
    return data


def save_settings(
    language: str,
    path: Path = SETTINGS_PATH,
    skipped_version: str | None = None,
    custom_scan_dirs: list[str] | None = None,
    auto_check_updates: bool | None = None,
) -> dict[str, Any]:
    """Persist selected language (and preserve other keys) in settings.json."""
    clean = str(language or DEFAULT_LANGUAGE).strip().lower()[:2]
    if clean not in SUPPORTED_LANGUAGES:
        clean = DEFAULT_LANGUAGE
    payload = load_settings(path=path)
    payload["language"] = clean
    if auto_check_updates is not None:
        payload["auto_check_updates"] = bool(auto_check_updates)
    if skipped_version is not None:
        clean_skipped = skipped_version.strip().lstrip("vV")
        if clean_skipped:
            payload["skipped_version"] = clean_skipped
        else:
            payload.pop("skipped_version", None)
    if custom_scan_dirs is not None:
        payload["custom_scan_dirs"] = [
            str(d).strip() for d in custom_scan_dirs if isinstance(d, str) and d.strip()
        ]
    return _write_json(payload, path=path)


def set_custom_scan_dirs(dirs: list[str], path: Path = SETTINGS_PATH) -> dict[str, Any]:
    """Save custom model scan directories without losing other settings."""
    payload = load_settings(path=path)
    cleaned: list[str] = []
    seen: set[str] = set()
    for d in dirs:
        s = str(d or "").strip()
        if s and s not in seen:
            cleaned.append(s)
            seen.add(s)
    payload["custom_scan_dirs"] = cleaned
    return _write_json(payload, path=path)


def set_skipped_version(version: str | None, path: Path = SETTINGS_PATH) -> dict[str, Any]:
    """Save or clear skipped_version in settings.json without losing language."""
    payload = load_settings(path=path)
    if version and str(version).strip():
        payload["skipped_version"] = str(version).strip().lstrip("vV")
    else:
        payload.pop("skipped_version", None)
    return _write_json(payload, path=path)


def get_home_activity_stats(path: Path = SETTINGS_PATH) -> dict[str, Any]:
    """Return persistent Home activity usage stats and last clicked activity ID."""
    payload = load_settings(path=path)
    return {
        "last_activity_id": payload.get("home_last_activity_id"),
        "stats": payload.get("home_activity_stats") or {},
    }


def record_home_activity_click(
    activity_id: str,
    timestamp: float | None = None,
    path: Path = SETTINGS_PATH,
) -> dict[str, Any]:
    """Increment use_count and update last_used_at for a Home activity card."""
    clean_id = str(activity_id or "").strip()
    if not clean_id:
        return get_home_activity_stats(path=path)
    payload = load_settings(path=path)
    stats = dict(payload.get("home_activity_stats") or {})
    entry = dict(stats.get(clean_id) or {"use_count": 0, "last_used_at": 0.0})
    entry["use_count"] = int(entry.get("use_count", 0)) + 1
    entry["last_used_at"] = float(timestamp if timestamp is not None else time.time())
    stats[clean_id] = entry
    payload["home_activity_stats"] = stats
    payload["home_last_activity_id"] = clean_id
    _write_json(payload, path=path)
    return {
        "last_activity_id": clean_id,
        "stats": stats,
    }
