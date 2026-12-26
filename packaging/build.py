"""Cross-platform build script to package BonsAI with PyInstaller."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC_FILE = ROOT / "bonsai.spec"


def main() -> int:
    if not SPEC_FILE.is_file():
        print(f"Error: spec file not found: {SPEC_FILE}", file=sys.stderr)
        return 1

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        str(SPEC_FILE),
    ]
    print("Starting build:", " ".join(cmd), flush=True)
    result = subprocess.run(cmd, cwd=str(ROOT), check=False)
    if result.returncode != 0:
        print("Build failed.", file=sys.stderr)
        return result.returncode

    if sys.platform == "win32":
        exe = ROOT / "dist" / "BonsAI" / "BonsAI.exe"
        print(f"Build completed: {exe}")
    elif sys.platform == "darwin":
        app_bundle = ROOT / "dist" / "BonsAI.app"
        print(f"Build completed: {app_bundle}")
    else:
        print(f"Build completed in: {ROOT / 'dist' / 'BonsAI'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
