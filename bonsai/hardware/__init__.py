"""Cross-platform facade for hardware profile and status bar snapshots."""

from __future__ import annotations

import platform
import sys
import threading
from pathlib import Path

from bonsai.hardware.common import get_cpu_counts, get_disk_info, get_memory_info
from bonsai.hardware.models import CpuInfo, GpuInfo, HardwareProfile, StatusSnapshot
from bonsai.services.monitor import detect_services, get_loaded_models_readonly

_CACHE_LOCK = threading.Lock()
_CACHED_STATIC_HW: dict[str, object] | None = None


def _fallback_cpu() -> CpuInfo:
    physical, logical = get_cpu_counts()
    return CpuInfo(
        name=platform.processor() or "Generic CPU",
        architecture=platform.machine() or "unknown",
        physical_cores=physical,
        logical_threads=logical,
        instructions=[],
        avx2=False,
        neon=False,
    )


def _fallback_gpu() -> GpuInfo:
    return GpuInfo(
        detected=False,
        name="CPU only",
        vram_gb=None,
        dedicated=False,
        note="CPU only (platform fallback)",
    )


def _get_static_hardware_info() -> dict[str, object]:
    """Cache slow read-only hardware queries (CPU, GPU, OS build, RAM type)."""
    global _CACHED_STATIC_HW
    with _CACHE_LOCK:
        if _CACHED_STATIC_HW is not None:
            return _CACHED_STATIC_HW

    os_platform = sys.platform
    os_label = f"{platform.system()} {platform.release()}".strip()
    machine = (platform.machine() or "unknown").strip()
    os_arch = machine
    os_build = ""
    mem_type = ""
    channels_hint = ""

    if os_platform == "win32":
        from bonsai.hardware import win32 as os_helper

        cpu = os_helper.detect_cpu()
        gpu = os_helper.detect_gpu()
        os_label, os_arch, os_build = os_helper.detect_os_details()
        mem_type, channels_hint = os_helper.detect_memory_type()
    elif os_platform == "darwin":
        from bonsai.hardware import darwin as os_helper

        cpu = os_helper.detect_cpu()
        gpu = os_helper.detect_gpu()
        os_label, os_arch, os_build = os_helper.detect_os_details()
        mem_type, channels_hint = os_helper.detect_memory_type()
    else:
        cpu = _fallback_cpu()
        gpu = _fallback_gpu()
        low_m = machine.lower()
        if low_m in {"x86_64", "amd64"}:
            os_arch = "x64 / AMD64 (64-bit)"
        elif low_m in {"arm64", "aarch64"}:
            os_arch = "ARM64 (64-bit)"
        os_build = platform.release() or ""

    info: dict[str, object] = {
        "os_platform": os_platform,
        "os_label": os_label,
        "os_arch": os_arch,
        "os_build": os_build,
        "cpu": cpu,
        "gpu": gpu,
        "mem_type": mem_type,
        "channels_hint": channels_hint,
    }
    with _CACHE_LOCK:
        _CACHED_STATIC_HW = info
    return info


def get_cached_gpu_info() -> GpuInfo:
    """Return cached GPU metadata without spawning OS subprocesses."""
    info = _get_static_hardware_info()
    return info["gpu"]  # type: ignore[return-value]


def get_hardware_profile(disk_path: Path | None = None, refresh: bool = False) -> HardwareProfile:
    if refresh:
        global _CACHED_STATIC_HW
        with _CACHE_LOCK:
            _CACHED_STATIC_HW = None
    info = _get_static_hardware_info()
    return HardwareProfile(
        os_platform=str(info["os_platform"]),
        os_label=str(info["os_label"]),
        cpu=info["cpu"],  # type: ignore[arg-type]
        gpu=info["gpu"],  # type: ignore[arg-type]
        memory=get_memory_info(
            memory_type=str(info["mem_type"]),
            channels_hint=str(info["channels_hint"]),
        ),
        disk=get_disk_info(disk_path),
        os_arch=str(info["os_arch"]),
        os_build=str(info["os_build"]),
    )


def get_status_snapshot(disk_path: Path | None = None) -> StatusSnapshot:
    services = detect_services()
    ollama_running = any(s.id == "ollama" and s.running for s in services)
    loaded_models = get_loaded_models_readonly(ollama_running=ollama_running)
    return StatusSnapshot(
        memory=get_memory_info(),
        disk=get_disk_info(disk_path),
        services=services,
        loaded_models=loaded_models,
    )
