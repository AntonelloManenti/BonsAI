"""Typed dataclasses for hardware and process monitoring."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class CpuInfo:
    name: str
    architecture: str
    physical_cores: int
    logical_threads: int
    instructions: list[str] = field(default_factory=list)
    avx2: bool = False
    neon: bool = False


@dataclass(frozen=True)
class GpuInfo:
    detected: bool
    name: str
    vram_gb: float | None
    dedicated: bool
    note: str


@dataclass(frozen=True)
class MemoryInfo:
    total_gb: float
    used_gb: float
    available_gb: float
    percent: float
    memory_type: str = ""
    channels_hint: str = ""


@dataclass(frozen=True)
class DiskInfo:
    path: str
    total_gb: float
    used_gb: float
    free_gb: float
    percent: float


@dataclass(frozen=True)
class LoadedModel:
    name: str
    runtime: str
    size_gb: float


@dataclass(frozen=True)
class ServiceStatus:
    id: str
    name: str
    running: bool
    pids: list[int] = field(default_factory=list)
    note: str = ""


@dataclass(frozen=True)
class HardwareProfile:
    os_platform: str
    os_label: str
    cpu: CpuInfo
    gpu: GpuInfo
    memory: MemoryInfo
    disk: DiskInfo
    os_arch: str = ""
    os_build: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class StatusSnapshot:
    memory: MemoryInfo
    disk: DiskInfo
    services: list[ServiceStatus]
    loaded_models: list[LoadedModel]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
