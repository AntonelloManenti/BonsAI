"""Cross-platform memory, disk, and CPU core detection using stdlib and psutil."""

from __future__ import annotations

import os
from pathlib import Path

import psutil

from bonsai.hardware.models import DiskInfo, MemoryInfo

_BYTES_IN_GB = 1024 ** 3


def bytes_to_gb(value: int | float) -> float:
    return round(float(value) / _BYTES_IN_GB, 1)


def get_memory_info(memory_type: str = "", channels_hint: str = "") -> MemoryInfo:
    vm = psutil.virtual_memory()
    return MemoryInfo(
        total_gb=bytes_to_gb(vm.total),
        used_gb=bytes_to_gb(vm.used),
        available_gb=bytes_to_gb(vm.available),
        percent=round(float(vm.percent), 1),
        memory_type=memory_type,
        channels_hint=channels_hint,
    )


def get_disk_info(target_path: Path | None = None) -> DiskInfo:
    path = (target_path or Path.home()).resolve()
    try:
        usage = psutil.disk_usage(str(path))
    except OSError:
        fallback = Path(path.anchor or os.sep)
        usage = psutil.disk_usage(str(fallback))
        path = fallback

    return DiskInfo(
        path=str(path),
        total_gb=bytes_to_gb(usage.total),
        used_gb=bytes_to_gb(usage.used),
        free_gb=bytes_to_gb(usage.free),
        percent=round(float(usage.percent), 1),
    )


def get_cpu_counts() -> tuple[int, int]:
    logical = psutil.cpu_count(logical=True) or os.cpu_count() or 1
    physical = psutil.cpu_count(logical=False) or logical
    return physical, logical
