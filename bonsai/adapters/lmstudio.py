"""Isolated LM Studio adapter (strict process + install + GGUF model checks)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from bonsai.adapters.base import ActionResult, BaseRuntimeAdapter, InstalledItem
from bonsai.adapters.ollama import _terminate_matching_processes
from bonsai.hardware.common import bytes_to_gb
from bonsai.services.monitor import detect_services

# Strict executable names only (never match generic "lms" such as Intel LMS.exe)
_PROCESS_TOKENS = ("lm studio", "lm studio.exe", "lmstudio", "lmstudio.exe")


class LMStudioAdapter(BaseRuntimeAdapter):
    service_id = "lm-studio"
    display_name = "LM Studio"

    def _model_dirs(self) -> list[Path]:
        return [
            Path.home() / ".lmstudio" / "models",
            Path.home() / ".cache" / "lm-studio" / "models",
        ]

    def _binary_path(self) -> Path | None:
        candidates: list[Path] = [
            Path.home() / "AppData" / "Local" / "LM-Studio" / "LM Studio.exe",
            Path.home() / "AppData" / "Local" / "Programs" / "LM Studio" / "LM Studio.exe",
            Path("/Applications/LM Studio.app"),
        ]
        local_app = os.environ.get("LOCALAPPDATA")
        if local_app:
            candidates.insert(0, Path(local_app) / "LM-Studio" / "LM Studio.exe")
            candidates.insert(1, Path(local_app) / "Programs" / "LM Studio" / "LM Studio.exe")

        for path in candidates:
            if path.exists():
                return path

        # Only accept `lms` from PATH when its real path belongs to LM Studio
        found = shutil.which("lms")
        if found:
            resolved = str(Path(found).resolve()).lower()
            if any(marker in resolved for marker in ("lm studio", "lm-studio", "lmstudio")):
                return Path(found)
        return None

    def is_installed(self) -> bool:
        if self._binary_path() is not None:
            return True
        return any(d.is_dir() and any(d.rglob("*.gguf")) for d in self._model_dirs())

    def is_running(self) -> bool:
        return any(s.id == self.service_id and s.running for s in detect_services())

    def list_items(self) -> list[InstalledItem]:
        items: list[InstalledItem] = []
        running = self.is_running()
        seen: set[Path] = set()
        for root in self._model_dirs():
            if not root.is_dir():
                continue
            for gguf in root.rglob("*.gguf"):
                resolved = gguf.resolve()
                if resolved in seen:
                    continue
                seen.add(resolved)
                try:
                    size_gb = bytes_to_gb(gguf.stat().st_size)
                except OSError:
                    size_gb = 0.0
                items.append(
                    InstalledItem(
                        id=f"lm-studio:{gguf.name}",
                        name=gguf.stem,
                        runtime="lm-studio",
                        runtime_label="LM Studio",
                        kind="model",
                        disk_gb=size_gb,
                        quantization="GGUF",
                        loaded_in_ram=False,
                        standalone=False,
                        description=(
                            "Local GGUF model managed by LM Studio."
                            if running
                            else "Ready on disk — start LM Studio to use."
                        ),
                        path=str(resolved),
                        tags=["lm-studio", "gguf"],
                    )
                )

        if self.is_installed():
            items.append(
                InstalledItem(
                    id="runtime:lm-studio",
                    name="LM Studio • Local runtime",
                    runtime="lm-studio",
                    runtime_label="LM Studio",
                    kind="runtime",
                    disk_gb=0.6,
                    quantization="Runtime",
                    loaded_in_ram=running,
                    standalone=True,
                    description="LM Studio desktop interface and local server.",
                    path=str(self._binary_path() or self._model_dirs()[0]),
                    tags=["runtime", "lm-studio"],
                )
            )
        return items

    def start(self) -> ActionResult:
        if self.is_running():
            return ActionResult(ok=True, changed=False, message="LM Studio is already running.")
        binary = self._binary_path()
        if binary is None:
            return ActionResult(
                ok=False,
                changed=False,
                message="LM Studio does not appear to be installed on this PC.",
            )
        try:
            cmd = ["open", str(binary)] if sys.platform == "darwin" and binary.suffix == ".app" else [str(binary)]
            subprocess.Popen(
                cmd,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                close_fds=True,
            )
            return ActionResult(ok=True, changed=True, message="LM Studio start requested.")
        except OSError as exc:
            return ActionResult(ok=False, changed=False, message=f"Could not start LM Studio: {exc}")

    def stop(self) -> ActionResult:
        if not self.is_running():
            return ActionResult(ok=True, changed=False, message="LM Studio is already stopped.")
        stopped, errors = _terminate_matching_processes(_PROCESS_TOKENS)
        if errors and stopped == 0:
            return ActionResult(ok=False, changed=False, message="; ".join(errors))
        return ActionResult(
            ok=True,
            changed=stopped > 0,
            message=f"LM Studio stopped ({stopped} processes closed).",
        )

    def unload_model(self, model_name: str) -> ActionResult:
        if not self.is_running():
            return ActionResult(ok=True, changed=False, message="LM Studio is not running.")
        return ActionResult(
            ok=False,
            changed=False,
            message=(
                f"Selective unload for {model_name} requires the LM Studio local server; "
                "you can stop LM Studio from the Status Bar to free memory."
            ),
        )

    def uninstall_item(self, item: InstalledItem) -> ActionResult:
        if item.kind == "runtime":
            res = self.stop()
            return ActionResult(
                ok=res.ok,
                changed=res.changed,
                message="LM Studio stopped. Use your OS app manager to uninstall completely.",
            )
        target = Path(item.path)
        if not target.is_file():
            return ActionResult(ok=True, changed=False, message="GGUF file already removed.")
        try:
            target.unlink()
            return ActionResult(ok=True, changed=True, message=f"Removed {target.name}.")
        except PermissionError:
            return ActionResult(
                ok=False,
                changed=False,
                message=f"File is in use or permissions denied for {target.name}.",
            )
        except OSError as exc:
            return ActionResult(ok=False, changed=False, message=f"Removal error: {exc}")
