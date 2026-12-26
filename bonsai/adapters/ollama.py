"""Adapter isolato per Ollama (loopback localhost:11434 + processi + CLI)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import httpx
import psutil

from bonsai.adapters.base import ActionResult, BaseRuntimeAdapter, InstalledItem
from bonsai.hardware.common import bytes_to_gb
from bonsai.services.monitor import detect_services, get_loaded_models_readonly

_OLLAMA_BASE_URL = "http://127.0.0.1:11434"
_PROCESS_TOKENS = ("ollama.exe", "ollama", "ollama app.exe", "ollama_llama_server.exe", "ollama_llama_server")


def _terminate_matching_processes(tokens: tuple[str, ...]) -> tuple[int, list[str]]:
    stopped = 0
    errors: list[str] = []
    self_pid = os.getpid()
    parent_pid = os.getppid()
    normalized = {tok.lower() for tok in tokens}

    for proc in psutil.process_iter(attrs=["pid", "name"]):
        try:
            pid = int(proc.info.get("pid") or 0)
            if pid in {0, self_pid, parent_pid}:
                continue
            name = str(proc.info.get("name") or "").strip().lower()
            stem = name.removesuffix(".exe")
            if name not in normalized and stem not in normalized:
                continue
            proc.terminate()
            try:
                proc.wait(timeout=2.5)
            except psutil.TimeoutExpired:
                proc.kill()
            stopped += 1
        except psutil.NoSuchProcess:
            continue
        except psutil.AccessDenied:
            errors.append(f"Permessi insufficienti per arrestare PID {proc.pid}")
        except OSError as exc:
            errors.append(str(exc))
    return stopped, errors


class OllamaAdapter(BaseRuntimeAdapter):
    service_id = "ollama"
    display_name = "Ollama"

    def _binary_path(self) -> Path | None:
        found = shutil.which("ollama")
        if found:
            return Path(found)
        candidates = [
            Path.home() / "AppData" / "Local" / "Programs" / "Ollama" / "ollama.exe",
            Path("/Applications/Ollama.app/Contents/Resources/ollama"),
            Path("/usr/local/bin/ollama"),
        ]
        for path in candidates:
            if path.is_file():
                return path
        return None

    def _models_dir(self) -> Path:
        return Path.home() / ".ollama" / "models"

    def is_installed(self) -> bool:
        return self._binary_path() is not None or self._models_dir().is_dir()

    def is_running(self) -> bool:
        return any(s.id == self.service_id and s.running for s in detect_services())

    def _fetch_api_tags(self) -> list[dict]:
        try:
            with httpx.Client(timeout=0.45, trust_env=False) as client:
                resp = client.get(f"{_OLLAMA_BASE_URL}/api/tags")
                if resp.status_code != 200:
                    return []
                payload = resp.json()
                models = payload.get("models") if isinstance(payload, dict) else None
                return models if isinstance(models, list) else []
        except (httpx.HTTPError, ValueError):
            return []

    def list_items(self) -> list[InstalledItem]:
        items: list[InstalledItem] = []
        running = self.is_running()
        loaded_map = {
            m.name: m.size_gb
            for m in get_loaded_models_readonly(ollama_running=running)
        }

        if running:
            for entry in self._fetch_api_tags():
                if not isinstance(entry, dict):
                    continue
                name = str(entry.get("name") or entry.get("model") or "").strip()
                if not name:
                    continue
                details = entry.get("details") if isinstance(entry.get("details"), dict) else {}
                quant = str(details.get("quantization_level") or "—")
                family = str(details.get("family") or "").strip()
                param_size = str(details.get("parameter_size") or "").strip()
                size_gb = bytes_to_gb(entry.get("size") or 0)
                is_loaded = name in loaded_map
                tags = [t for t in (family.lower(), "ollama", "chat") if t]
                desc = f"Modello Ollama ({param_size})" if param_size else "Modello locale gestito da Ollama"
                items.append(
                    InstalledItem(
                        id=f"ollama:{name}",
                        name=name,
                        runtime="ollama",
                        runtime_label="Ollama",
                        kind="model",
                        disk_gb=size_gb,
                        quantization=quant,
                        loaded_in_ram=is_loaded,
                        ram_gb=loaded_map.get(name, 0.0),
                        standalone=False,
                        description=desc,
                        path=str(self._models_dir()),
                        tags=tags,
                    )
                )

        if self.is_installed():
            items.append(
                InstalledItem(
                    id="runtime:ollama",
                    name="Ollama • Runtime locale",
                    runtime="ollama",
                    runtime_label="Ollama",
                    kind="runtime",
                    disk_gb=0.4,
                    quantization="Runtime",
                    loaded_in_ram=running,
                    standalone=True,
                    description="Servizio locale loopback localhost:11434 per modelli Ollama.",
                    path=str(self._binary_path() or self._models_dir()),
                    tags=["runtime", "ollama"],
                )
            )
        return items

    def start(self) -> ActionResult:
        if self.is_running():
            return ActionResult(ok=True, changed=False, message="Ollama è già attivo.")

        binary = self._binary_path()
        if binary is None:
            return ActionResult(
                ok=False,
                changed=False,
                message="Ollama non risulta installato su questo PC.",
            )

        creationflags = 0
        if sys.platform == "win32":
            creationflags = (
                getattr(subprocess, "CREATE_NO_WINDOW", 0)
                | getattr(subprocess, "DETACHED_PROCESS", 0)
            )
        try:
            subprocess.Popen(
                [str(binary), "serve"],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=creationflags,
                close_fds=True,
            )
            return ActionResult(
                ok=True,
                changed=True,
                message="Avvio di Ollama richiesto in background.",
            )
        except OSError as exc:
            return ActionResult(ok=False, changed=False, message=f"Impossibile avviare Ollama: {exc}")

    def stop(self) -> ActionResult:
        if not self.is_running():
            return ActionResult(ok=True, changed=False, message="Ollama è già fermo.")

        stopped, errors = _terminate_matching_processes(_PROCESS_TOKENS)
        if errors and stopped == 0:
            return ActionResult(ok=False, changed=False, message="; ".join(errors))
        msg = f"Ollama fermato ({stopped} processi terminati)."
        if errors:
            msg += f" Avvisi: {'; '.join(errors)}"
        return ActionResult(ok=True, changed=stopped > 0, message=msg)

    def unload_model(self, model_name: str) -> ActionResult:
        if not self.is_running():
            return ActionResult(
                ok=True,
                changed=False,
                message=f"Ollama non è attivo: {model_name} non è in RAM.",
            )
        try:
            with httpx.Client(timeout=4.0, trust_env=False) as client:
                resp = client.post(
                    f"{_OLLAMA_BASE_URL}/api/generate",
                    json={"model": model_name, "keep_alive": 0, "stream": False},
                )
            if resp.status_code in {200, 404}:
                return ActionResult(
                    ok=True,
                    changed=resp.status_code == 200,
                    message=f"Modello {model_name} scaricato dalla RAM.",
                )
            return ActionResult(
                ok=False,
                changed=False,
                message=f"Ollama ha risposto HTTP {resp.status_code} allo scarico di {model_name}.",
            )
        except httpx.HTTPError as exc:
            return ActionResult(
                ok=False,
                changed=False,
                message=f"Errore durante lo scarico di {model_name}: {exc}",
            )

    def uninstall_item(self, item: InstalledItem) -> ActionResult:
        if item.kind == "runtime":
            # Prima fermiamo il servizio in modo sicuro, ma non cancelliamo file di sistema senza installer OS
            stop_res = self.stop()
            return ActionResult(
                ok=stop_res.ok,
                changed=stop_res.changed,
                message=(
                    "Servizio Ollama arrestato. Per rimuovere completamente il programma di sistema "
                    "usa Disinstalla app di Windows / rimozione da Applicazioni su macOS."
                ),
            )

        binary = self._binary_path()
        if binary is None:
            return ActionResult(
                ok=False,
                changed=False,
                message="Eseguibile Ollama non trovato per rimuovere il modello.",
            )
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            result = subprocess.run(
                [str(binary), "rm", item.name],
                capture_output=True,
                text=True,
                timeout=15,
                creationflags=creationflags,
                check=False,
            )
            if result.returncode == 0:
                return ActionResult(
                    ok=True,
                    changed=True,
                    message=f"Modello {item.name} rimosso da Ollama.",
                )
            detail = (result.stderr or result.stdout or "").strip() or f"codice {result.returncode}"
            return ActionResult(ok=False, changed=False, message=f"Rimozione non riuscita: {detail}")
        except (OSError, subprocess.SubprocessError) as exc:
            return ActionResult(ok=False, changed=False, message=f"Errore durante ollama rm: {exc}")
