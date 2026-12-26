"""Rilevamento reale dei processi runtime locali (Ollama, LM Studio, llama.cpp, colibri)."""

from __future__ import annotations

import httpx
import psutil

from bonsai.hardware.common import bytes_to_gb
from bonsai.hardware.models import LoadedModel, ServiceStatus

# Mappatura deterministica dei servizi monitorati (match sul nome processo, non su cmdline)
_SERVICE_SIGNATURES: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("ollama", "Ollama", ("ollama", "ollama app", "ollama_llama_server")),
    ("lm-studio", "LM Studio", ("lm studio", "lmstudio", "lms")),
    ("llama-cpp", "llama.cpp", ("llama-server", "llama-cli", "llama.cpp")),
    ("colibri", "colibri", ("colibri",)),
)

_OLLAMA_PS_URL = "http://127.0.0.1:11434/api/ps"


def _matches_process_name(proc_name: str, tokens: tuple[str, ...]) -> bool:
    stem = proc_name.strip().lower().removesuffix(".exe")
    return stem in tokens or proc_name.strip().lower() in tokens


def detect_services() -> list[ServiceStatus]:
    """Scansiona i processi attivi in modo sicuro (gestendo permessi e processi chiusi)."""
    found_pids: dict[str, list[int]] = {sid: [] for sid, _, _ in _SERVICE_SIGNATURES}

    try:
        iterator = psutil.process_iter(attrs=["pid", "name"])
        for proc in iterator:
            try:
                info = proc.info
                pid = int(info.get("pid") or 0)
                name = str(info.get("name") or "")

                for sid, _, tokens in _SERVICE_SIGNATURES:
                    if _matches_process_name(name, tokens):
                        found_pids[sid].append(pid)
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
    except OSError:
        pass

    results: list[ServiceStatus] = []
    for sid, display_name, _ in _SERVICE_SIGNATURES:
        pids = sorted(set(found_pids[sid]))
        running = len(pids) > 0
        note = f"PID attivi: {len(pids)}" if running else "Non attivo"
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
    """Legge i modelli caricati in memoria da Ollama (loopback read-only, timeout breve)."""
    if not ollama_running:
        return []

    try:
        # trust_env=False garantisce che il loopback locale non passi da proxy di sistema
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
