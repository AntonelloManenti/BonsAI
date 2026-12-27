"""Centralized app identity & side-by-side channel helper for BonsAI.

Reads version and channel exclusively from version.json (single source of truth)
so Stable and Beta builds stay completely isolated on Windows, macOS, and Linux.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

GITHUB_REPO = "AntonelloManenti/BonsAI"
GITHUB_REPO_URL = f"https://github.com/{GITHUB_REPO}"
GITHUB_RELEASES_URL = f"https://github.com/{GITHUB_REPO}/releases"


def _version_json_path() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        candidate = Path(sys._MEIPASS).resolve() / "version.json"  # type: ignore[attr-defined]
        if candidate.is_file():
            return candidate
    return Path(__file__).resolve().parent.parent / "version.json"


def load_app_identity(path: Path | None = None) -> dict[str, Any]:
    """Return version, channel, names, bundle ID, icon stem, and repo links."""
    target = path or _version_json_path()
    version = "0.0.0"
    channel = "stable"
    if target.is_file():
        try:
            raw = json.loads(target.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                version = str(raw.get("version") or version).strip().lstrip("vV")
                channel = str(raw.get("channel") or channel).strip().lower()
        except (OSError, ValueError):
            pass

    is_beta = channel == "beta" or "-beta" in version.lower()
    if is_beta:
        channel = "beta"
    else:
        channel = "stable"

    return {
        "version": version,
        "channel": channel,
        "is_beta": is_beta,
        "app_name": "BonsAI Beta" if is_beta else "BonsAI",
        "window_title": (
            "BonsAI Beta — Small Models, Local Power"
            if is_beta
            else "BonsAI — Small Models, Local Power"
        ),
        "data_dir_name": "BonsAI-Beta" if is_beta else "BonsAI",
        "linux_dir_name": ".bonsai-beta" if is_beta else ".bonsai",
        "bundle_id": "local.bonsai.manager.beta" if is_beta else "local.bonsai.manager",
        "icon_stem": "bonsai-icon-beta" if is_beta else "bonsai-icon",
        "repo_url": GITHUB_REPO_URL,
        "releases_url": GITHUB_RELEASES_URL,
    }


def get_user_data_dir() -> Path:
    """Return the OS-appropriate isolated user data directory for the active channel."""
    ident = load_app_identity()
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA")
        if base:
            return Path(base) / ident["data_dir_name"]
    elif sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / ident["data_dir_name"]
    return Path.home() / ident["linux_dir_name"]
