"""Adapter isolato per llama.cpp (eseguibili standalone e file GGUF locali)."""

from __future__ import annotations

import shutil
from pathlib import Path

from bonsai.adapters.base import ActionResult, BaseRuntimeAdapter, InstalledItem
from bonsai.adapters.ollama import _terminate_matching_processes
from bonsai.hardware.common import bytes_to_gb
from bonsai.services.monitor import detect_services

_PROCESS_TOKENS = ("llama-server", "llama-cli", "llama.cpp")


class LlamaCppAdapter(BaseRuntimeAdapter):
    service_id = "llama-cpp"
    display_name = "llama.cpp"

    def _binary_path(self) -> Path | None:
        for exe in ("llama-server", "llama-cli"):
            found = shutil.which(exe)
            if found:
                return Path(found)
        return None

    def _model_dirs(self) -> list[Path]:
        return [
            Path.home() / ".bonsai" / "models",
            Path.home() / ".cache" / "llama.cpp",
        ]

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
                        id=f"llama-cpp:{gguf.name}",
                        name=gguf.stem,
                        runtime="llama-cpp",
                        runtime_label="llama.cpp",
                        kind="model",
                        disk_gb=size_gb,
                        quantization="GGUF",
                        loaded_in_ram=False,
                        standalone=True,
                        description="Modello GGUF standalone eseguibile senza Ollama.",
                        path=str(resolved),
                        tags=["llama.cpp", "standalone", "gguf"],
                    )
                )

        if self._binary_path() is not None:
            items.append(
                InstalledItem(
                    id="runtime:llama-cpp",
                    name="llama.cpp • Runtime standalone",
                    runtime="llama-cpp",
                    runtime_label="llama.cpp",
                    kind="runtime",
                    disk_gb=0.1,
                    quantization="Runtime",
                    loaded_in_ram=self.is_running(),
                    standalone=True,
                    description="Motore C/C++ leggero per inferenza locale GGUF.",
                    path=str(self._binary_path()),
                    tags=["runtime", "llama.cpp"],
                )
            )
        return items

    def start(self) -> ActionResult:
        if self.is_running():
            return ActionResult(ok=True, changed=False, message="llama.cpp è già attivo.")
        binary = self._binary_path()
        if binary is None:
            return ActionResult(
                ok=False,
                changed=False,
                message="llama-server / llama-cli non trovato nel PATH di sistema.",
            )
        return ActionResult(
            ok=False,
            changed=False,
            message="Avvio diretto di llama-server richiede la selezione di un file .gguf in Fase 3b/Usa.",
        )

    def stop(self) -> ActionResult:
        if not self.is_running():
            return ActionResult(ok=True, changed=False, message="llama.cpp è già fermo.")
        stopped, errors = _terminate_matching_processes(_PROCESS_TOKENS)
        if errors and stopped == 0:
            return ActionResult(ok=False, changed=False, message="; ".join(errors))
        return ActionResult(
            ok=True,
            changed=stopped > 0,
            message=f"llama.cpp fermato ({stopped} processi terminati).",
        )

    def unload_model(self, model_name: str) -> ActionResult:
        res = self.stop()
        return ActionResult(
            ok=res.ok,
            changed=res.changed,
            message=f"Scarico RAM ({model_name}): {res.message}",
        )

    def uninstall_item(self, item: InstalledItem) -> ActionResult:
        if item.kind == "runtime":
            res = self.stop()
            return ActionResult(
                ok=res.ok,
                changed=res.changed,
                message="llama.cpp fermato. Rimuovi manualmente il binario dal PATH se non più necessario.",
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
