"""Facade cross-platform per profilo hardware e snapshot barra di stato."""

from __future__ import annotations

import platform
import sys
from pathlib import Path

from bonsai.hardware.common import get_cpu_counts, get_disk_info, get_memory_info
from bonsai.hardware.models import CpuInfo, GpuInfo, HardwareProfile, StatusSnapshot
from bonsai.services.monitor import get_loaded_models_readonly, detect_services


def _fallback_cpu() -> CpuInfo:
    physical, logical = get_cpu_counts()
    return CpuInfo(
        name=platform.processor() or "CPU generica",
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
        name="Sola CPU",
        vram_gb=None,
        dedicated=False,
        note="Sola CPU (fallback piattaforma)",
    )


def get_hardware_profile(disk_path: Path | None = None) -> HardwareProfile:
    os_platform = sys.platform
    os_label = f"{platform.system()} {platform.release()} ({os_platform})".strip()

    if os_platform == "win32":
        from bonsai.hardware import win32 as os_helper

        cpu = os_helper.detect_cpu()
        gpu = os_helper.detect_gpu()
    elif os_platform == "darwin":
        from bonsai.hardware import darwin as os_helper

        cpu = os_helper.detect_cpu()
        gpu = os_helper.detect_gpu()
    else:
        cpu = _fallback_cpu()
        gpu = _fallback_gpu()

    return HardwareProfile(
        os_platform=os_platform,
        os_label=os_label,
        cpu=cpu,
        gpu=gpu,
        memory=get_memory_info(),
        disk=get_disk_info(disk_path),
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
