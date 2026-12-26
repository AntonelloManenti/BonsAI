"""Adapter isolato per colibri (rilevamento processo e controllo idempotente)."""

from __future__ import annotations

import shutil
from pathlib import Path

from bonsai.adapters.base import ActionResult, BaseRuntimeAdapter, InstalledItem
from bonsai.adapters.ollama import _terminate_matching_processes
from bonsai.services.monitor import detect_services

_PROCESS_TOKENS = ("colibri",)


class ColibriAdapter(BaseRuntimeAdapter):
    service_id = "colibri"
    display_name = "colibri"

    def _binary_path(self) -> Path | None:
        found = shutil.which("colibri")
        return Path(found) if found else None

    def is_installed(self) -> bool:
        return self._binary_path() is not None

    def is_running(self) -> bool:
        return any(s.id == self.service_id and s.running for s in detect_services())

    def list_items(self) -> list[InstalledItem]:
        if not self.is_installed() and not self.is_running():
            return []
        return [
            InstalledItem(
                id="runtime:colibri",
                name="colibri • Runtime locale",
                runtime="colibri",
                runtime_label="colibri",
                kind="runtime",
                disk_gb=0.1,
                quantization="Runtime",
                loaded_in_ram=self.is_running(),
                standalone=True,
                description="Motore locale colibri rilevato sul sistema.",
                path=str(self._binary_path() or "processo attivo"),
                tags=["runtime", "colibri"],
            )
        ]

    def start(self) -> ActionResult:
        if self.is_running():
            return ActionResult(ok=True, changed=False, message="colibri è già attivo.")
        if not self.is_installed():
            return ActionResult(
                ok=False,
                changed=False,
                message="colibri non risulta installato su questo PC.",
            )
        return ActionResult(
            ok=False,
            changed=False,
            message="Avvio automatico di colibri non ancora configurato: avvialo dal percorso di installazione.",
        )

    def stop(self) -> ActionResult:
        if not self.is_running():
            return ActionResult(ok=True, changed=False, message="colibri è già fermo.")
        stopped, errors = _terminate_matching_processes(_PROCESS_TOKENS)
        if errors and stopped == 0:
            return ActionResult(ok=False, changed=False, message="; ".join(errors))
        return ActionResult(
            ok=True,
            changed=stopped > 0,
            message=f"colibri fermato ({stopped} processi terminati).",
        )

    def unload_model(self, model_name: str) -> ActionResult:
        res = self.stop()
        return ActionResult(
            ok=res.ok,
            changed=res.changed,
            message=f"Scarico RAM ({model_name}): {res.message}",
        )

    def uninstall_item(self, item: InstalledItem) -> ActionResult:
        res = self.stop()
        return ActionResult(
            ok=res.ok,
            changed=res.changed,
            message="colibri fermato. Rimuovi l'eseguibile locale manualmente se non più necessario.",
        )
