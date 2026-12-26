"""Helper isolati per Windows (win32): CPU, istruzioni AVX2/NEON e GPU/VRAM."""

from __future__ import annotations

import ctypes
import json
import platform
import subprocess

from bonsai.hardware.common import bytes_to_gb, get_cpu_counts
from bonsai.hardware.models import CpuInfo, GpuInfo

# Costanti Win32 IsProcessorFeaturePresent
_PF_XMMI64_INSTRUCTIONS_AVAILABLE = 10   # SSE2
_PF_SSE3_INSTRUCTIONS_AVAILABLE = 13     # SSE3
_PF_ARM_NEON_INSTRUCTIONS_AVAILABLE = 19 # ARM NEON
_PF_AVX_INSTRUCTIONS_AVAILABLE = 39      # AVX
_PF_AVX2_INSTRUCTIONS_AVAILABLE = 40     # AVX2

_INTEGRATED_KEYWORDS = (
    "intel(r) uhd",
    "intel(r) hd",
    "intel(r) iris",
    "radeon(tm) graphics",
    "microsoft basic display",
    "vmware",
    "virtualbox",
    "parallels",
    "hyper-v",
    "parsec",
    "remote desktop",
)


def _cpu_name_from_registry() -> str:
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"HARDWARE\DESCRIPTION\System\CentralProcessor\0",
        ) as key:
            value, _ = winreg.QueryValueEx(key, "ProcessorNameString")
            name = str(value).strip()
            if name:
                return name
    except OSError:
        pass
    return platform.processor() or "CPU sconosciuta"


def _has_feature(feature_id: int) -> bool:
    try:
        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        return bool(kernel32.IsProcessorFeaturePresent(feature_id))
    except (AttributeError, OSError):
        return False


def detect_cpu() -> CpuInfo:
    physical, logical = get_cpu_counts()
    arch = platform.machine() or "x86_64"
    avx2 = _has_feature(_PF_AVX2_INSTRUCTIONS_AVAILABLE)
    neon = _has_feature(_PF_ARM_NEON_INSTRUCTIONS_AVAILABLE) or arch.lower() in {
        "arm64",
        "aarch64",
    }

    instructions: list[str] = []
    if avx2:
        instructions.append("AVX2")
    if _has_feature(_PF_AVX_INSTRUCTIONS_AVAILABLE):
        instructions.append("AVX")
    if neon:
        instructions.append("NEON")
    if _has_feature(_PF_SSE3_INSTRUCTIONS_AVAILABLE):
        instructions.append("SSE3")
    if _has_feature(_PF_XMMI64_INSTRUCTIONS_AVAILABLE):
        instructions.append("SSE2")

    return CpuInfo(
        name=_cpu_name_from_registry(),
        architecture=arch,
        physical_cores=physical,
        logical_threads=logical,
        instructions=instructions,
        avx2=avx2,
        neon=neon,
    )


def _fallback_cpu_only(note: str = "Sola CPU (nessuna GPU dedicata rilevata)") -> GpuInfo:
    return GpuInfo(
        detected=False,
        name="Sola CPU",
        vram_gb=None,
        dedicated=False,
        note=note,
    )


def _query_video_controllers() -> list[dict]:
    """Interroga Win32_VideoController in sola lettura con timeout breve."""
    cmd = [
        "powershell",
        "-NoProfile",
        "-NonInteractive",
        "-Command",
        "Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM | ConvertTo-Json -Compress",
    ]
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=4,
        creationflags=creationflags,
        check=False,
    )
    if result.returncode != 0 or not result.stdout.strip():
        return []

    raw = json.loads(result.stdout)
    if isinstance(raw, dict):
        return [raw]
    if isinstance(raw, list):
        return [item for item in raw if isinstance(item, dict)]
    return []


def detect_gpu() -> GpuInfo:
    try:
        controllers = _query_video_controllers()
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError, ValueError):
        return _fallback_cpu_only("Sola CPU (fallback: diagnostica GPU non disponibile)")

    if not controllers:
        return _fallback_cpu_only()

    candidates: list[GpuInfo] = []
    for ctrl in controllers:
        name = str(ctrl.get("Name") or "").strip()
        if not name:
            continue
        low = name.lower()
        adapter_ram = ctrl.get("AdapterRAM")
        vram_gb: float | None = None
        if isinstance(adapter_ram, (int, float)) and adapter_ram > 0:
            vram_gb = bytes_to_gb(adapter_ram)

        is_integrated = any(k in low for k in _INTEGRATED_KEYWORDS)
        dedicated = not is_integrated and (vram_gb is None or vram_gb >= 1.5)
        note = (
            "GPU dedicata rilevata"
            if dedicated
            else "Grafica integrata (inferenza consigliata su CPU)"
        )
        candidates.append(
            GpuInfo(
                detected=True,
                name=name,
                vram_gb=vram_gb,
                dedicated=dedicated,
                note=note,
            )
        )

    if not candidates:
        return _fallback_cpu_only()

    # Privilegia eventuale GPU dedicata con VRAM maggiore
    candidates.sort(key=lambda g: (g.dedicated, g.vram_gb or 0.0), reverse=True)
    return candidates[0]
