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


def get_live_monitor_snapshot() -> dict[str, object]:
    """Lightweight non-blocking live AI & resource snapshot for sidebar polling."""
    # Lazy imports avoid circular dependency with bonsai.hardware.__init__
    from bonsai.hardware import get_cached_gpu_info
    from bonsai.hardware.common import get_disk_info, get_memory_info

    services = detect_services()
    running_services = [s for s in services if s.running]
    ollama_running = any(s.id == "ollama" for s in running_services)

    loaded_models = get_loaded_models_readonly(ollama_running=ollama_running)
    mem = get_memory_info()
    disk = get_disk_info()
    gpu = get_cached_gpu_info()
    try:
        cpu_percent = round(float(psutil.cpu_percent(interval=None)), 0)
    except OSError:
        cpu_percent = 0.0

    ram_ai_gb = round(sum(max(0.0, float(m.size_gb)) for m in loaded_models), 1)
    ram_ai_percent = round((ram_ai_gb / mem.total_gb) * 100.0, 0) if mem.total_gb > 0 else 0.0

    vram_shared = not bool(gpu.dedicated)
    vram_gb: float | None = None
    vram_label = ""
    if gpu.detected:
        if gpu.dedicated and gpu.vram_gb:
            vram_gb = round(float(gpu.vram_gb), 1)
            vram_label = f"{vram_gb:.1f} GB dedic."
        elif ram_ai_gb > 0 and vram_shared:
            # Show shared memory estimate bounded by integrated GPU cap if known
            cap = float(gpu.vram_gb) if gpu.vram_gb else ram_ai_gb
            est = min(ram_ai_gb, cap) if cap > 0 else ram_ai_gb
            vram_gb = round(est, 1)
            vram_label = f"{vram_gb:.1f} GB cond."
        elif gpu.vram_gb:
            vram_gb = round(float(gpu.vram_gb), 1)
            vram_label = f"fino a {vram_gb:.1f} GB cond."

    # Real resource thresholds matching My PC verdict
    if mem.total_gb >= 14.0:
        ram_danger_thr, ram_warn_thr = 2.0, 3.5
    else:
        ram_danger_thr, ram_warn_thr = 1.5, 2.5

    alerts: list[dict[str, str]] = []
    sidebar_dots: dict[str, list[dict[str, str]]] = {
        "home": [],
        "my_pc": [],
        "my_models": [],
        "catalog": [],
    }

    if mem.available_gb > 0 and mem.available_gb < ram_danger_thr:
        msg = (
            f"RAM libera critica ({mem.available_gb:.1f} GB). "
            "Chiudi app pesanti o spegni il modello e riprova con uno più leggero."
        )
        alerts.append({"level": "danger", "message": msg})
        sidebar_dots["my_pc"].append({"level": "danger", "tooltip": f"RAM libera critica: {mem.available_gb:.1f} GB"})
        if loaded_models:
            sidebar_dots["my_models"].append({"level": "danger", "tooltip": "Modello attivo con RAM libera critica"})
    elif mem.available_gb > 0 and mem.available_gb < ram_warn_thr:
        msg = (
            f"Attenzione: RAM libera {mem.available_gb:.1f} GB (bassa). "
            "Chiudi app pesanti per evitare rallentamenti."
        )
        alerts.append({"level": "warn", "message": msg})
        sidebar_dots["my_pc"].append({"level": "warn", "tooltip": f"RAM quasi piena ({mem.available_gb:.1f} GB liberi)"})
        if loaded_models:
            sidebar_dots["my_models"].append({"level": "warn", "tooltip": "Modello in RAM con poca memoria libera"})

    if disk.free_gb > 0 and disk.free_gb < 8.0:
        sidebar_dots["my_pc"].append({"level": "danger", "tooltip": f"Spazio disco quasi esaurito ({disk.free_gb:.1f} GB)"})
    elif disk.free_gb > 0 and disk.free_gb < 20.0:
        sidebar_dots["my_pc"].append({"level": "warn", "tooltip": f"Spazio disco limitato ({disk.free_gb:.1f} GB)"})

    if cpu_percent >= 90 and loaded_models:
        alerts.append(
            {
                "level": "warn",
                "message": "CPU molto carica. Attendi il completamento o usa un modello più leggero.",
            }
        )

    active = bool(running_services or loaded_models)
    return {
        "active": active,
        "engines": [
            {
                "id": s.id,
                "name": s.name,
                "status": "running",
                "status_label": "in ascolto",
            }
            for s in running_services
        ],
        "loaded_models": [
            {
                "name": m.name,
                "runtime": m.runtime,
                "runtime_id": m.runtime.strip().lower().replace(" ", "-"),
                "size_gb": round(float(m.size_gb), 1),
                "status_label": "Attivo",
            }
            for m in loaded_models
        ],
        "ram_ai_gb": ram_ai_gb,
        "ram_ai_percent": int(ram_ai_percent),
        "ram_total_gb": mem.total_gb,
        "ram_used_gb": mem.used_gb,
        "ram_available_gb": mem.available_gb,
        "ram_percent": mem.percent,
        "cpu_percent": int(cpu_percent),
        "vram_gb": vram_gb,
        "vram_shared": vram_shared,
        "vram_label": vram_label,
        "alerts": alerts,
        "sidebar_dots": sidebar_dots,
    }
