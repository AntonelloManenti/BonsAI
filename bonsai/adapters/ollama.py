"""Isolated Ollama adapter (localhost:11434 loopback + disk manifests + processes + CLI)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import httpx
import psutil

from bonsai.adapters.base import ActionResult, BaseRuntimeAdapter, InstalledItem
from bonsai.hardware.common import bytes_to_gb
from bonsai.services.monitor import detect_services, get_loaded_models_readonly

_OLLAMA_BASE_URL = "http://127.0.0.1:11434"
_PROCESS_TOKENS = ("ollama.exe", "ollama", "ollama app.exe", "ollama_llama_server.exe", "ollama_llama_server")
_START_POLL_INTERVAL_S = 0.5
_START_POLL_TIMEOUT_S = 12.0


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
            errors.append(f"Insufficient permissions to stop PID {proc.pid}")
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
        env_dir = os.environ.get("OLLAMA_MODELS")
        if env_dir:
            return Path(env_dir)
        return Path.home() / ".ollama" / "models"

    def is_installed(self) -> bool:
        return self._binary_path() is not None or self._models_dir().is_dir()

    def is_running(self) -> bool:
        return any(s.id == self.service_id and s.running for s in detect_services())

    def _fetch_api_tags(self, timeout_s: float = 0.6) -> list[dict] | None:
        try:
            with httpx.Client(timeout=timeout_s, trust_env=False) as client:
                resp = client.get(f"{_OLLAMA_BASE_URL}/api/tags")
                if resp.status_code != 200:
                    return None
                payload = resp.json()
                models = payload.get("models") if isinstance(payload, dict) else None
                return models if isinstance(models, list) else []
        except (httpx.HTTPError, ValueError):
            return None

    def _scan_disk_manifests(self) -> list[InstalledItem]:
        """Read installed Ollama models directly from disk manifests even when Ollama is stopped."""
        manifests_root = self._models_dir() / "manifests"
        if not manifests_root.is_dir():
            return []

        items: list[InstalledItem] = []
        seen_names: set[str] = set()
        for manifest_file in manifests_root.rglob("*"):
            if not manifest_file.is_file():
                continue
            try:
                rel = manifest_file.relative_to(manifests_root)
            except ValueError:
                continue
            parts = rel.parts
            # Expected: <registry>/<namespace>/<model>/<tag>
            if len(parts) < 4:
                continue
            registry, namespace, model, tag = parts[0], parts[1], parts[2], parts[-1]
            if registry == "registry.ollama.ai" and namespace == "library":
                name = f"{model}:{tag}"
            elif registry == "registry.ollama.ai":
                name = f"{namespace}/{model}:{tag}"
            else:
                name = f"{registry}/{namespace}/{model}:{tag}"
            if name in seen_names:
                continue
            seen_names.add(name)

            size_bytes = 0
            try:
                data = json.loads(manifest_file.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    cfg = data.get("config")
                    if isinstance(cfg, dict) and isinstance(cfg.get("size"), (int, float)):
                        size_bytes += int(cfg["size"])
                    for layer in data.get("layers") or []:
                        if isinstance(layer, dict) and isinstance(layer.get("size"), (int, float)):
                            size_bytes += int(layer["size"])
            except (OSError, ValueError):
                pass

            items.append(
                InstalledItem(
                    id=f"ollama:{name}",
                    name=name,
                    runtime="ollama",
                    runtime_label="Ollama",
                    kind="model",
                    disk_gb=bytes_to_gb(size_bytes),
                    quantization="—",
                    loaded_in_ram=False,
                    ram_gb=0.0,
                    standalone=False,
                    description="Ready on disk — start Ollama to use.",
                    path=str(manifest_file),
                    tags=["ollama", "chat"],
                )
            )
        return items

    def list_items(self) -> list[InstalledItem]:
        items: list[InstalledItem] = []
        running = self.is_running()
        loaded_map = {
            m.name: m.size_gb
            for m in get_loaded_models_readonly(ollama_running=running)
        }

        by_name: dict[str, InstalledItem] = {}
        # 1. Always read disk manifests so models remain visible even when Ollama is stopped
        for disk_item in self._scan_disk_manifests():
            by_name[disk_item.name] = disk_item

        # 2. Enrich / override with live API metadata when Ollama is running
        if running:
            live_tags = self._fetch_api_tags() or []
            for entry in live_tags:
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
                desc = f"Ollama model ({param_size})" if param_size else "Local model managed by Ollama"
                by_name[name] = InstalledItem(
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

        items.extend(sorted(by_name.values(), key=lambda x: x.name.lower()))

        if self.is_installed():
            items.append(
                InstalledItem(
                    id="runtime:ollama",
                    name="Ollama • Local runtime",
                    runtime="ollama",
                    runtime_label="Ollama",
                    kind="runtime",
                    disk_gb=0.4,
                    quantization="Runtime",
                    loaded_in_ram=running,
                    standalone=True,
                    description="Local loopback service (localhost:11434) for Ollama models.",
                    path=str(self._binary_path() or self._models_dir()),
                    tags=["runtime", "ollama"],
                )
            )
        return items

    def _wait_until_api_ready(
        self,
        timeout_s: float = _START_POLL_TIMEOUT_S,
        interval_s: float = _START_POLL_INTERVAL_S,
    ) -> bool:
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            if self._fetch_api_tags(timeout_s=0.45) is not None:
                return True
            time.sleep(interval_s)
        return False

    def start(self) -> ActionResult:
        if self.is_running() and self._fetch_api_tags(timeout_s=0.45) is not None:
            return ActionResult(ok=True, changed=False, message="Ollama is already running.", details={"ready": True})

        binary = self._binary_path()
        if binary is None:
            return ActionResult(
                ok=False,
                changed=False,
                message="Ollama is not installed on this PC.",
            )

        creationflags = 0
        if sys.platform == "win32":
            creationflags = (
                getattr(subprocess, "CREATE_NO_WINDOW", 0)
                | getattr(subprocess, "DETACHED_PROCESS", 0)
            )
        try:
            if not self.is_running():
                subprocess.Popen(
                    [str(binary), "serve"],
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=creationflags,
                    close_fds=True,
                )
            ready = self._wait_until_api_ready()
            return ActionResult(
                ok=True,
                changed=True,
                message="Ollama started and ready." if ready else "Ollama start requested (still warming up).",
                details={"ready": ready},
            )
        except OSError as exc:
            return ActionResult(ok=False, changed=False, message=f"Could not start Ollama: {exc}")

    def stop(self) -> ActionResult:
        if not self.is_running():
            return ActionResult(ok=True, changed=False, message="Ollama is already stopped.")

        stopped, errors = _terminate_matching_processes(_PROCESS_TOKENS)
        if errors and stopped == 0:
            return ActionResult(ok=False, changed=False, message="; ".join(errors))
        msg = f"Ollama stopped ({stopped} processes closed)."
        if errors:
            msg += f" Warnings: {'; '.join(errors)}"
        return ActionResult(ok=True, changed=stopped > 0, message=msg)

    def unload_model(self, model_name: str) -> ActionResult:
        if not self.is_running():
            return ActionResult(
                ok=True,
                changed=False,
                message=f"Ollama is stopped: {model_name} is not in RAM.",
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
                    message=f"Model {model_name} unloaded from RAM.",
                )
            return ActionResult(
                ok=False,
                changed=False,
                message=f"Ollama returned HTTP {resp.status_code} while unloading {model_name}.",
            )
        except httpx.HTTPError as exc:
            return ActionResult(
                ok=False,
                changed=False,
                message=f"Error while unloading {model_name}: {exc}",
            )

    def uninstall_item(self, item: InstalledItem) -> ActionResult:
        if item.kind == "runtime":
            stop_res = self.stop()
            return ActionResult(
                ok=stop_res.ok,
                changed=stop_res.changed,
                message=(
                    "Ollama service stopped. To uninstall completely use Windows Apps "
                    "or remove from Applications on macOS."
                ),
            )

        binary = self._binary_path()
        if binary is None:
            return ActionResult(
                ok=False,
                changed=False,
                message="Ollama binary not found to remove the model.",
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
                    message=f"Model {item.name} removed from Ollama.",
                )
            detail = (result.stderr or result.stdout or "").strip() or f"code {result.returncode}"
            return ActionResult(ok=False, changed=False, message=f"Removal failed: {detail}")
        except (OSError, subprocess.SubprocessError) as exc:
            return ActionResult(ok=False, changed=False, message=f"Error during ollama rm: {exc}")
