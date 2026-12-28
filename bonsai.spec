# -*- mode: python ; coding: utf-8 -*-
"""Cross-platform PyInstaller spec for BonsAI (supports side-by-side Stable & Beta)."""

import json
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH).resolve()

_ver_data = json.loads((ROOT / "version.json").read_text(encoding="utf-8"))
APP_VERSION = str(_ver_data.get("version", "0.0.0")).strip().lstrip("vV")
APP_CHANNEL = str(_ver_data.get("channel", "stable")).strip().lower()
IS_BETA = APP_CHANNEL == "beta" or "-beta" in APP_VERSION.lower()
APP_NAME = "BonsAI Beta" if IS_BETA else "BonsAI"
BUNDLE_ID = "local.bonsai.manager.beta" if IS_BETA else "local.bonsai.manager"
ICON_STEM = "bonsai-icon-beta" if IS_BETA else "bonsai-icon"

datas = [
    (str(ROOT / "index.html"), "."),
    (str(ROOT / "version.json"), "."),
    (str(ROOT / "theme" / "tokens.css"), "theme"),
    (str(ROOT / "theme" / "app.css"), "theme"),
    (str(ROOT / "theme" / "app.js"), "theme"),
    (str(ROOT / "theme" / "i18n.js"), "theme"),
    (str(ROOT / "theme" / "i18n" / "en.json"), "theme/i18n"),
    (str(ROOT / "assets"), "assets"),
    (str(ROOT / "ui"), "ui"),
]

hiddenimports = (
    collect_submodules("uvicorn")
    + collect_submodules("fastapi")
    + collect_submodules("starlette")
    + collect_submodules("webview")
    + [
        "bonsai.server",
        "bonsai.identity",
        "bonsai.advisor",
        "bonsai.catalog",
        "bonsai.settings",
        "bonsai.scanner",
        "bonsai.detection",
        "bonsai.detection.registry",
        "bonsai.detection.detector",
        "bonsai.detection.models_manager",
        "bonsai.detection.catalog_manager",
        "bonsai.detection.specialty_router",
        "bonsai.detection.home_router",
        "bonsai.i18n_manager",
        "bonsai.updater",
        "bonsai.hardware",
        "bonsai.hardware.common",
        "bonsai.hardware.models",
        "bonsai.hardware.win32",
        "bonsai.hardware.darwin",
        "bonsai.services.monitor",
        "bonsai.adapters",
        "bonsai.adapters.base",
        "bonsai.adapters.ollama",
        "bonsai.adapters.lmstudio",
        "bonsai.adapters.llamacpp",
        "bonsai.adapters.colibri",
        "sqlite3",
        "httpx",
        "psutil",
    ]
)

icon_win = ROOT / "assets" / "brand" / f"{ICON_STEM}.ico"
icon_mac = ROOT / "assets" / "brand" / f"{ICON_STEM}.icns"
icon_linux = ROOT / "assets" / "brand" / f"{ICON_STEM}-512.png"
if sys.platform == "win32" and icon_win.is_file():
    icon_path = str(icon_win)
elif sys.platform == "darwin" and icon_mac.is_file():
    icon_path = str(icon_mac)
elif icon_linux.is_file():
    icon_path = str(icon_linux)
else:
    icon_path = None

a = Analysis(
    [str(ROOT / "app.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "numpy", "scipy", "pandas", "PIL"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=APP_NAME,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,  # No terminal window when launched via double-click
    icon=icon_path,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name=APP_NAME,
)

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name=f"{APP_NAME}.app",
        icon=str(icon_mac) if icon_mac.is_file() else None,
        bundle_identifier=BUNDLE_ID,
        info_plist={
            "CFBundleDisplayName": APP_NAME,
            "CFBundleShortVersionString": APP_VERSION,
            "NSHighResolutionCapable": True,
        },
    )
