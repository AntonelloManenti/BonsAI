"""Helper isolati per macOS (darwin): CPU, istruzioni AVX2/NEON e GPU/VRAM."""

from __future__ import annotations

import json
import platform
import subprocess

from bonsai.hardware.common import get_cpu_counts
from bonsai.hardware.models import CpuInfo, GpuInfo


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
            name="Apple Silicon (GPU integrata)",
            vram_gb=None,
            dedicated=False,
            note="Memoria unificata condivisa con la CPU",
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
                note = f"VRAM riportata: {vram_raw}" if vram_raw else "Grafica rilevata su macOS"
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
        name="Sola CPU",
        vram_gb=None,
        dedicated=False,
        note="Sola CPU (nessuna GPU dedicata rilevata)",
    )
