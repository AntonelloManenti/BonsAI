"""Interfaccia comune e dataclass per gli adapter runtime di BonsAI."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class InstalledItem:
    """Modello o runtime effettivamente presente sul PC."""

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
    """Risultato uniforme e leggibile di ogni operazione runtime."""

    ok: bool
    message: str
    changed: bool = False
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class UninstallImpact:
    """Analisi delle dipendenze a cascata prima della rimozione."""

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
    """Contratto isolato per ogni motore di inferenza locale."""

    service_id: str
    display_name: str

    @abstractmethod
    def is_installed(self) -> bool:
        """Indica se il runtime o suoi modelli sono presenti sul PC."""

    @abstractmethod
    def is_running(self) -> bool:
        """Indica se il processo del runtime è attualmente attivo."""

    @abstractmethod
    def list_items(self) -> list[InstalledItem]:
        """Elenca i modelli (ed eventualmente il runtime) rilevati in locale."""

    @abstractmethod
    def start(self) -> ActionResult:
        """Avvia il servizio in modo idempotente."""

    @abstractmethod
    def stop(self) -> ActionResult:
        """Ferma il servizio in modo idempotente."""

    @abstractmethod
    def unload_model(self, model_name: str) -> ActionResult:
        """Scarica un modello dalla RAM in modo idempotente."""

    @abstractmethod
    def uninstall_item(self, item: InstalledItem) -> ActionResult:
        """Rimuove in sicurezza il modello o il runtime selezionato."""
