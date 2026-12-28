"""Isolated Windows (win32) helpers: CPU, AVX2/NEON flags, and GPU/VRAM."""

from __future__ import annotations

import ctypes
import json
import platform
import subprocess

from bonsai.hardware.common import bytes_to_gb, get_cpu_counts
from bonsai.hardware.models import CpuInfo, GpuInfo

# Win32 IsProcessorFeaturePresent feature IDs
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


_SMBIOS_MEMORY_TYPES = {
    20: "DDR",
    21: "DDR2",
    24: "DDR3",
    26: "DDR4",
    30: "LPDDR4",
    34: "DDR5",
    35: "LPDDR5",
}


def detect_os_details() -> tuple[str, str, str]:
    """Return (os_label, os_arch, os_build) from Windows registry with safe fallbacks."""
    machine = (platform.machine() or "AMD64").strip()
    low_m = machine.lower()
    if low_m in {"amd64", "x86_64"}:
        os_arch = "x64 / AMD64 (64-bit)"
    elif low_m in {"arm64", "aarch64"}:
        os_arch = "ARM64 (64-bit)"
    else:
        os_arch = machine

    product_name = f"{platform.system()} {platform.release()}".strip()
    display_version = ""
    build_number = ""
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SOFTWARE\Microsoft\Windows NT\CurrentVersion",
        ) as key:
            try:
                raw_prod, _ = winreg.QueryValueEx(key, "ProductName")
                if raw_prod:
                    product_name = str(raw_prod).strip()
            except OSError:
                pass
            try:
                raw_ver, _ = winreg.QueryValueEx(key, "DisplayVersion")
                if raw_ver:
                    display_version = str(raw_ver).strip()
            except OSError:
                pass
            try:
                raw_build, _ = winreg.QueryValueEx(key, "CurrentBuildNumber")
                if raw_build:
                    build_number = str(raw_build).strip()
            except OSError:
                pass
    except OSError:
        pass

    # Windows 11 still reports "Windows 10 ..." in ProductName on many builds
    try:
        if build_number and int(build_number) >= 22000 and product_name.startswith("Windows 10"):
            product_name = product_name.replace("Windows 10", "Windows 11", 1)
    except ValueError:
        pass

    os_label = f"{product_name} ({display_version})" if display_version else product_name
    os_build = f"build {build_number}" if build_number else ""
    return os_label, os_arch, os_build


def detect_memory_type() -> tuple[str, str]:
    """Best-effort SMBIOS memory type and channel hint via CIM (no admin required)."""
    cmd = [
        "powershell",
        "-NoProfile",
        "-NonInteractive",
        "-Command",
        "Get-CimInstance Win32_PhysicalMemory | Select-Object SMBIOSMemoryType,DeviceLocator | ConvertTo-Json -Compress",
    ]
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=3,
            creationflags=creationflags,
            check=False,
        )
        if result.returncode != 0 or not result.stdout.strip():
            return "", ""
        raw = json.loads(result.stdout)
        modules = [raw] if isinstance(raw, dict) else (raw if isinstance(raw, list) else [])
        mem_types: list[str] = []
        for mod in modules:
            if not isinstance(mod, dict):
                continue
            code = mod.get("SMBIOSMemoryType")
            if isinstance(code, int) and code in _SMBIOS_MEMORY_TYPES:
                t = _SMBIOS_MEMORY_TYPES[code]
                if t not in mem_types:
                    mem_types.append(t)
        mem_type = " / ".join(mem_types)
        channel_hint = "Dual Channel" if len(modules) >= 2 else ""
        return mem_type, channel_hint
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError, ValueError):
        return "", ""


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
    return platform.processor() or "Unknown CPU"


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


def _fallback_cpu_only(note: str = "CPU only (no dedicated GPU detected)") -> GpuInfo:
    return GpuInfo(
        detected=False,
        name="CPU only",
        vram_gb=None,
        dedicated=False,
        note=note,
    )


def _query_video_controllers() -> list[dict]:
    """Read-only Win32_VideoController query with a short timeout."""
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
        return _fallback_cpu_only("CPU only (fallback: GPU diagnostics unavailable)")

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
            "Dedicated GPU detected"
            if dedicated
            else "Integrated graphics (CPU inference recommended)"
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

    # Prefer a dedicated GPU with the largest VRAM
    candidates.sort(key=lambda g: (g.dedicated, g.vram_gb or 0.0), reverse=True)
    return candidates[0]
