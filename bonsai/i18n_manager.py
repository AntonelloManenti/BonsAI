"""Optional / on-demand language pack manager for BonsAI.

English ('en') is always bundled as the default language. Other supported
languages are installed during Setup only if chosen by the user, or downloaded
on demand later from GitHub into the user-writable data directory.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

import httpx

from bonsai.settings import DEFAULT_LANGUAGE, SUPPORTED_LANGUAGES
from bonsai.updater import GITHUB_REPO, load_version_info

LANGUAGE_NAMES: dict[str, str] = {
    "en": "English",
    "it": "Italiano",
    "es": "Español",
    "fr": "Français",
    "de": "Deutsch",
    "pt": "Português",
    "ar": "العربية",
    "zh": "中文",
    "ja": "日本語",
    "ko": "한국어",
    "hi": "हिन्दी",
}
RTL_LANGUAGES: frozenset[str] = frozenset({"ar"})
DOWNLOAD_TIMEOUT_S = 15.0


def _default_user_i18n_dir() -> Path:
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA")
        if base:
            return Path(base) / "BonsAI" / "i18n"
    elif sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "BonsAI" / "i18n"
    return Path.home() / ".bonsai" / "i18n"


def _bundled_i18n_dir() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS).resolve() / "theme" / "i18n"  # type: ignore[attr-defined]
    return Path(__file__).resolve().parent.parent / "theme" / "i18n"


USER_I18N_DIR = _default_user_i18n_dir()
BUNDLED_I18N_DIR = _bundled_i18n_dir()


def normalize_lang(lang: str) -> str:
    clean = str(lang or DEFAULT_LANGUAGE).strip().lower()[:2]
    return clean if clean in SUPPORTED_LANGUAGES else DEFAULT_LANGUAGE


def is_language_installed(
    lang: str,
    *,
    user_dir: Path | None = None,
    bundled_dir: Path | None = None,
) -> bool:
    code = normalize_lang(lang)
    u_dir = user_dir or USER_I18N_DIR
    b_dir = bundled_dir or BUNDLED_I18N_DIR
    return (u_dir / f"{code}.json").is_file() or (b_dir / f"{code}.json").is_file()


def list_languages(
    *,
    user_dir: Path | None = None,
    bundled_dir: Path | None = None,
) -> list[dict[str, Any]]:
    """Return metadata for all 11 supported languages and whether each is installed locally."""
    u_dir = user_dir or USER_I18N_DIR
    b_dir = bundled_dir or BUNDLED_I18N_DIR
    items: list[dict[str, Any]] = []
    for code in SUPPORTED_LANGUAGES:
        installed = (u_dir / f"{code}.json").is_file() or (b_dir / f"{code}.json").is_file()
        items.append(
            {
                "code": code,
                "name": LANGUAGE_NAMES.get(code, code),
                "installed": installed,
                "is_default": code == DEFAULT_LANGUAGE,
                "is_rtl": code in RTL_LANGUAGES,
            }
        )
    return items


def load_language_dict(
    lang: str,
    *,
    user_dir: Path | None = None,
    bundled_dir: Path | None = None,
) -> tuple[str, dict[str, str], bool]:
    """Load a language dictionary from user dir or bundled dir.

    Returns (resolved_lang, dict, found_requested).
    """
    code = normalize_lang(lang)
    u_dir = user_dir or USER_I18N_DIR
    b_dir = bundled_dir or BUNDLED_I18N_DIR

    for candidate in (u_dir / f"{code}.json", b_dir / f"{code}.json"):
        if candidate.is_file():
            try:
                data = json.loads(candidate.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    return code, data, True
            except (OSError, ValueError):
                pass

    # Fallback to English default
    if code != DEFAULT_LANGUAGE:
        _, en_data, _ = load_language_dict(DEFAULT_LANGUAGE, user_dir=u_dir, bundled_dir=b_dir)
        return DEFAULT_LANGUAGE, en_data, False
    return DEFAULT_LANGUAGE, {}, False


def download_language(
    lang: str,
    *,
    user_dir: Path | None = None,
    bundled_dir: Path | None = None,
    branches: tuple[str, ...] | None = None,
) -> dict[str, Any]:
    """Download an optional language pack JSON from GitHub into the user data directory."""
    raw = str(lang or "").strip().lower()[:2]
    if raw not in SUPPORTED_LANGUAGES:
        return {"ok": False, "lang": raw, "installed": False, "message": f"Unsupported language: {raw}"}

    u_dir = user_dir or USER_I18N_DIR
    b_dir = bundled_dir or BUNDLED_I18N_DIR
    if is_language_installed(raw, user_dir=u_dir, bundled_dir=b_dir):
        return {"ok": True, "lang": raw, "installed": True, "already_installed": True}

    if branches is None:
        info = load_version_info()
        primary = "dev" if info.get("channel") == "beta" else "main"
        branches = (primary, "main" if primary == "dev" else "dev")

    last_error = ""
    headers = {"User-Agent": "BonsAI-i18n-Downloader"}
    for branch in branches:
        url = f"https://raw.githubusercontent.com/{GITHUB_REPO}/{branch}/theme/i18n/{raw}.json"
        try:
            with httpx.Client(timeout=DOWNLOAD_TIMEOUT_S, follow_redirects=True) as client:
                resp = client.get(url, headers=headers)
                if resp.status_code != 200:
                    last_error = f"HTTP {resp.status_code}"
                    continue
                data = resp.json()
                if not isinstance(data, dict) or "langName" not in data:
                    last_error = "Invalid language pack format"
                    continue
            u_dir.mkdir(parents=True, exist_ok=True)
            target = u_dir / f"{raw}.json"
            tmp = target.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(target)
            return {
                "ok": True,
                "lang": raw,
                "name": LANGUAGE_NAMES.get(raw, raw),
                "installed": True,
                "already_installed": False,
            }
        except (httpx.HTTPError, ValueError, OSError) as exc:
            last_error = str(exc)

    return {
        "ok": False,
        "lang": raw,
        "installed": False,
        "message": f"Could not download language pack ({raw}): {last_error or 'network error'}",
    }
