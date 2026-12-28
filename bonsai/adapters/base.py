"""Shared interface and dataclasses for BonsAI runtime adapters."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class InstalledItem:
    """A model or runtime detected locally on the user's computer."""

    id: str
    name: str
    runtime: str            # "ollama" | "lm-studio" | "llama-cpp" | "colibri"
    runtime_label: str      # "Ollama" | "LM Studio" | "llama.cpp" | "colibri"
    kind: str               # "model" | "runtime"
    disk_gb: float
    quantization: str = "—"
    loaded_in_ram: bool = False
    ram_gb: float = 0.0
    standalone: bool = False
    description: str = ""
    path: str = ""
    tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ActionResult:
    """Uniform, human-readable result for every runtime operation."""

    ok: bool
    message: str
    changed: bool = False
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class UninstallImpact:
    """Cascade dependency analysis computed before uninstalling an item."""

    item_id: str
    name: str
    kind: str
    shared_runtime: bool
    dependents: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    disk_gb: float = 0.0
    can_uninstall: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class BaseRuntimeAdapter(ABC):
    """Isolated contract for each local inference engine."""

    service_id: str
    display_name: str

    @abstractmethod
    def is_installed(self) -> bool:
        """Return True if the runtime or its local models are present."""

    @abstractmethod
    def is_running(self) -> bool:
        """Return True if the runtime process is currently active."""

    @abstractmethod
    def list_items(self) -> list[InstalledItem]:
        """List locally detected models (and optionally the runtime itself)."""

    @abstractmethod
    def start(self) -> ActionResult:
        """Start the runtime service idempotently."""

    @abstractmethod
    def stop(self) -> ActionResult:
        """Stop the runtime service idempotently."""

    @abstractmethod
    def unload_model(self, model_name: str) -> ActionResult:
        """Unload a model from RAM idempotently."""

    @abstractmethod
    def uninstall_item(self, item: InstalledItem) -> ActionResult:
        """Safely remove the selected model or runtime."""


# Public alias for the unified hybrid runtime adapter contract
RuntimeAdapter = BaseRuntimeAdapter
