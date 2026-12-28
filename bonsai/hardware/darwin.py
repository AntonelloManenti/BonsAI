"""Isolated macOS (darwin) helpers: CPU, AVX2/NEON flags, and GPU/VRAM."""

from __future__ import annotations

import json
import platform
import subprocess

from bonsai.hardware.common import get_cpu_counts
from bonsai.hardware.models import CpuInfo, GpuInfo


def detect_os_details() -> tuple[str, str, str]:
    """Return (os_label, os_arch, os_build) on macOS."""
    mac_ver = platform.mac_ver()[0] or platform.release()
    machine = (platform.machine() or "unknown").strip()
    low_m = machine.lower()
    if low_m in {"arm64", "aarch64"}:
        os_arch = "ARM64 (Apple Silicon)"
    elif low_m in {"x86_64", "amd64"}:
        os_arch = "x64 / Intel (64-bit)"
    else:
        os_arch = machine
    os_label = f"macOS {mac_ver}".strip()
    return os_label, os_arch, ""


def detect_memory_type() -> tuple[str, str]:
    """Return unified memory hint on Apple Silicon, empty fallback on Intel."""
    arch = (platform.machine() or "").lower()
    if arch in {"arm64", "aarch64"}:
        return "Memoria unificata", ""
    return "", ""


def _run_sysctl(key: str) -> str:
    try:
        result = subprocess.run(
            ["sysctl", "-n", key],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return ""


def detect_cpu() -> CpuInfo:
    physical, logical = get_cpu_counts()
    arch = platform.machine() or "unknown"
    brand = _run_sysctl("machdep.cpu.brand_string") or platform.processor() or "Apple CPU"

    avx2 = _run_sysctl("hw.optional.avx2_0") == "1"
    neon = (
        _run_sysctl("hw.optional.neon") == "1"
        or arch.lower() in {"arm64", "aarch64"}
    )

    instructions: list[str] = []
    if avx2:
        instructions.append("AVX2")
    if neon:
        instructions.append("NEON")
    if _run_sysctl("hw.optional.sse4_2") == "1":
        instructions.append("SSE4.2")

    return CpuInfo(
        name=brand,
        architecture=arch,
        physical_cores=physical,
        logical_threads=logical,
        instructions=instructions,
        avx2=avx2,
        neon=neon,
    )


def detect_gpu() -> GpuInfo:
    arch = (platform.machine() or "").lower()
    if arch in {"arm64", "aarch64"}:
        return GpuInfo(
            detected=True,
            name="Apple Silicon (integrated GPU)",
            vram_gb=None,
            dedicated=False,
            note="Unified memory shared with CPU",
        )

    try:
        result = subprocess.run(
            ["system_profiler", "SPDisplaysDataType", "-json"],
            capture_output=True,
            text=True,
            timeout=4,
            check=False,
        )
        if result.returncode == 0 and result.stdout.strip():
            payload = json.loads(result.stdout)
            displays = payload.get("SPDisplaysDataType") or []
            if displays and isinstance(displays, list):
                first = displays[0]
                name = str(first.get("sppci_model") or "GPU macOS").strip()
                vram_raw = str(first.get("spdisplays_vram") or "").strip()
                note = f"Reported VRAM: {vram_raw}" if vram_raw else "Graphics adapter detected on macOS"
                return GpuInfo(
                    detected=True,
                    name=name,
                    vram_gb=None,
                    dedicated="radeon" in name.lower() or "amd" in name.lower(),
                    note=note,
                )
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError, ValueError):
        pass

    return GpuInfo(
        detected=False,
        name="CPU only",
        vram_gb=None,
        dedicated=False,
        note="CPU only (no dedicated GPU detected)",
    )
