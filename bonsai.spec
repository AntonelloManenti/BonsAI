# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec cross-platform per BonsAI (win32 .exe / darwin .app)."""

import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH).resolve()

datas = [
    (str(ROOT / "index.html"), "."),
    (str(ROOT / "version.json"), "."),
    (str(ROOT / "theme" / "tokens.css"), "theme"),
    (str(ROOT / "theme" / "app.css"), "theme"),
    (str(ROOT / "theme" / "app.js"), "theme"),
    (str(ROOT / "theme" / "i18n.js"), "theme"),
    (str(ROOT / "theme" / "i18n" / "en.json"), "theme/i18n"),
    (str(ROOT / "assets"), "assets"),
]

hiddenimports = (
    collect_submodules("uvicorn")
    + collect_submodules("fastapi")
    + collect_submodules("starlette")
    + collect_submodules("webview")
    + [
        "bonsai.server",
        "bonsai.advisor",
        "bonsai.catalog",
        "bonsai.settings",
        "bonsai.scanner",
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

icon_win = ROOT / "assets" / "brand" / "bonsai-icon.ico"
icon_mac = ROOT / "assets" / "brand" / "bonsai-icon.icns"
icon_linux = ROOT / "assets" / "brand" / "bonsai-icon-512.png"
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
    name="BonsAI",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,  # Nessuna finestra terminale quando l'utente fa doppio clic
    icon=icon_path,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="BonsAI",
)

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="BonsAI.app",
        icon=str(icon_mac) if icon_mac.is_file() else None,
        bundle_identifier="local.bonsai.manager",
        info_plist={
            "CFBundleDisplayName": "BonsAI",
            "CFBundleShortVersionString": "0.2.10-beta.1",
            "NSHighResolutionCapable": True,
        },
    )
