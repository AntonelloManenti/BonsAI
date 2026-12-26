"""Real-time detection of local runtime processes (Ollama, LM Studio, llama.cpp, colibri)."""

from __future__ import annotations

import httpx
import psutil

from bonsai.hardware.common import bytes_to_gb
from bonsai.hardware.models import LoadedModel, ServiceStatus

# Deterministic process-name signatures (exact executable stem match only)
# NOTE: Do NOT include generic names like "lms" which collide with Intel LMS.exe on Windows!
_SERVICE_SIGNATURES: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("ollama", "Ollama", ("ollama", "ollama app", "ollama_llama_server")),
    ("lm-studio", "LM Studio", ("lm studio", "lmstudio")),
    ("llama-cpp", "llama.cpp", ("llama-server", "llama-cli", "llama.cpp")),
    ("colibri", "colibri", ("colibri",)),
)

_OLLAMA_PS_URL = "http://127.0.0.1:11434/api/ps"


def _matches_process(proc_name: str, proc_exe: str, service_id: str, tokens: tuple[str, ...]) -> bool:
    stem = proc_name.strip().lower().removesuffix(".exe")
    if stem not in tokens and proc_name.strip().lower() not in tokens:
        return False

    # Extra guard for LM Studio: confirm the parent install path belongs to LM Studio
    # Normalize both Windows ('\') and POSIX ('/') separators for cross-platform safety
    if service_id == "lm-studio" and proc_exe:
        normalized_exe = proc_exe.replace("\\", "/")
        parent_lower = normalized_exe.rsplit("/", 1)[0].lower() if "/" in normalized_exe else ""
        if not any(marker in parent_lower for marker in ("lm studio", "lm-studio", "lmstudio")):
            return False

    return True


def detect_services() -> list[ServiceStatus]:
    """Safely scan active processes (handling access errors and exited processes)."""
    found_pids: dict[str, list[int]] = {sid: [] for sid, _, _ in _SERVICE_SIGNATURES}

    try:
        iterator = psutil.process_iter(attrs=["pid", "name", "exe"])
        for proc in iterator:
            try:
                info = proc.info
                pid = int(info.get("pid") or 0)
                name = str(info.get("name") or "")
                exe = str(info.get("exe") or "")

                for sid, _, tokens in _SERVICE_SIGNATURES:
                    if _matches_process(name, exe, sid, tokens):
                        found_pids[sid].append(pid)
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
    except OSError:
        pass

    results: list[ServiceStatus] = []
    for sid, display_name, _ in _SERVICE_SIGNATURES:
        pids = sorted(set(found_pids[sid]))
        running = len(pids) > 0
        note = f"Active PIDs: {len(pids)}" if running else "Not running"
        results.append(
            ServiceStatus(
                id=sid,
                name=display_name,
                running=running,
                pids=pids,
                note=note,
            )
        )
    return results


def get_loaded_models_readonly(ollama_running: bool = False) -> list[LoadedModel]:
    """Read models currently loaded in memory by Ollama (read-only loopback)."""
    if not ollama_running:
        return []

    try:
        # trust_env=False guarantees loopback requests bypass system proxies
        with httpx.Client(timeout=0.35, trust_env=False) as client:
            resp = client.get(_OLLAMA_PS_URL)
            if resp.status_code != 200:
                return []
            payload = resp.json()
    except (httpx.HTTPError, ValueError):
        return []

    models_raw = payload.get("models") if isinstance(payload, dict) else None
    if not isinstance(models_raw, list):
        return []

    loaded: list[LoadedModel] = []
    for item in models_raw:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or item.get("model") or "").strip()
        if not name:
            continue
        size_bytes = item.get("size_vram") or item.get("size") or 0
        size_gb = bytes_to_gb(size_bytes) if isinstance(size_bytes, (int, float)) else 0.0
        loaded.append(LoadedModel(name=name, runtime="Ollama", size_gb=size_gb))
    return loaded
