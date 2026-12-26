"""Adapter isolato per LM Studio (processi + modelli GGUF locali)."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from bonsai.adapters.base import ActionResult, BaseRuntimeAdapter, InstalledItem
from bonsai.adapters.ollama import _terminate_matching_processes
from bonsai.hardware.common import bytes_to_gb
from bonsai.services.monitor import detect_services

_PROCESS_TOKENS = ("lm studio", "lmstudio", "lms.exe")


class LMStudioAdapter(BaseRuntimeAdapter):
    service_id = "lm-studio"
    display_name = "LM Studio"

    def _model_dirs(self) -> list[Path]:
        return [
            Path.home() / ".lmstudio" / "models",
            Path.home() / ".cache" / "lm-studio" / "models",
        ]

    def _binary_path(self) -> Path | None:
        found = shutil.which("lms")
        if found:
            return Path(found)
        candidates = [
            Path.home() / "AppData" / "Local" / "LM-Studio" / "LM Studio.exe",
            Path("/Applications/LM Studio.app"),
        ]
        for path in candidates:
            if path.exists():
                return path
        return None

    def is_installed(self) -> bool:
        return self._binary_path() is not None or any(d.is_dir() for d in self._model_dirs())

    def is_running(self) -> bool:
        return any(s.id == self.service_id and s.running for s in detect_services())

    def list_items(self) -> list[InstalledItem]:
        items: list[InstalledItem] = []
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
                        description="Modello GGUF nella libreria locale di LM Studio.",
                        path=str(resolved),
                        tags=["lm-studio", "gguf"],
                    )
                )

        if self.is_installed():
            items.append(
                InstalledItem(
                    id="runtime:lm-studio",
                    name="LM Studio • Runtime locale",
                    runtime="lm-studio",
                    runtime_label="LM Studio",
                    kind="runtime",
                    disk_gb=0.6,
                    quantization="Runtime",
                    loaded_in_ram=self.is_running(),
                    standalone=True,
                    description="Interfaccia e server locale LM Studio.",
                    path=str(self._binary_path() or self._model_dirs()[0]),
                    tags=["runtime", "lm-studio"],
                )
            )
        return items

    def start(self) -> ActionResult:
        if self.is_running():
            return ActionResult(ok=True, changed=False, message="LM Studio è già attivo.")
        binary = self._binary_path()
        if binary is None:
            return ActionResult(
                ok=False,
                changed=False,
                message="LM Studio non risulta installato su questo PC.",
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
            return ActionResult(ok=True, changed=True, message="Avvio di LM Studio richiesto.")
        except OSError as exc:
            return ActionResult(ok=False, changed=False, message=f"Impossibile avviare LM Studio: {exc}")

    def stop(self) -> ActionResult:
        if not self.is_running():
            return ActionResult(ok=True, changed=False, message="LM Studio è già fermo.")
        stopped, errors = _terminate_matching_processes(_PROCESS_TOKENS)
        if errors and stopped == 0:
            return ActionResult(ok=False, changed=False, message="; ".join(errors))
        return ActionResult(
            ok=True,
            changed=stopped > 0,
            message=f"LM Studio fermato ({stopped} processi terminati).",
        )

    def unload_model(self, model_name: str) -> ActionResult:
        if not self.is_running():
            return ActionResult(ok=True, changed=False, message="LM Studio non è attivo.")
        return ActionResult(
            ok=False,
            changed=False,
            message=(
                f"Lo scarico selettivo di {model_name} via API LM Studio richiede server locale attivo; "
                "puoi fermare LM Studio dalla Barra di Stato per liberare tutta la RAM."
            ),
        )

    def uninstall_item(self, item: InstalledItem) -> ActionResult:
        if item.kind == "runtime":
            res = self.stop()
            return ActionResult(
                ok=res.ok,
                changed=res.changed,
                message="LM Studio fermato. Per la disinstallazione completa usa la gestione applicazioni del sistema.",
            )
        target = Path(item.path)
        if not target.is_file():
            return ActionResult(ok=True, changed=False, message="File GGUF già rimosso.")
        try:
            target.unlink()
            return ActionResult(ok=True, changed=True, message=f"File {target.name} rimosso.")
        except PermissionError:
            return ActionResult(
                ok=False,
                changed=False,
                message=f"File in uso o permessi mancanti per rimuovere {target.name}.",
            )
        except OSError as exc:
            return ActionResult(ok=False, changed=False, message=f"Errore rimozione: {exc}")
