"""Registry centralizzato degli adapter runtime locali."""

from __future__ import annotations

from bonsai.adapters.base import BaseRuntimeAdapter, InstalledItem, UninstallImpact
from bonsai.adapters.colibri import ColibriAdapter
from bonsai.adapters.llamacpp import LlamaCppAdapter
from bonsai.adapters.lmstudio import LMStudioAdapter
from bonsai.adapters.ollama import OllamaAdapter


def get_adapters() -> list[BaseRuntimeAdapter]:
    return [
        OllamaAdapter(),
        LMStudioAdapter(),
        LlamaCppAdapter(),
        ColibriAdapter(),
    ]


def get_adapter(service_id: str) -> BaseRuntimeAdapter | None:
    target = service_id.strip().lower()
    for adapter in get_adapters():
        if adapter.service_id == target:
            return adapter
    return None


def list_installed_items() -> list[InstalledItem]:
    items: list[InstalledItem] = []
    for adapter in get_adapters():
        items.extend(adapter.list_items())
    return items


def find_installed_item(item_id: str) -> InstalledItem | None:
    for item in list_installed_items():
        if item.id == item_id:
            return item
    return None


def compute_uninstall_impact(
    item: InstalledItem,
    all_items: list[InstalledItem] | None = None,
) -> UninstallImpact:
    """Calcola gli effetti collaterali a cascata prima della rimozione."""
    items = all_items if all_items is not None else list_installed_items()
    dependents: list[str] = []
    warnings: list[str] = []
    shared_runtime = False

    if item.kind == "runtime":
        dependents = [
            other.name
            for other in items
            if other.kind == "model" and other.runtime == item.runtime
        ]
        if dependents:
            shared_runtime = True
            warnings.append(
                f"La rimozione/arresto di {item.runtime_label} impedirà l'avvio di "
                f"{len(dependents)} modell{'o' if len(dependents) == 1 else 'i'} collegat{'o' if len(dependents) == 1 else 'i'}."
            )
        else:
            warnings.append(
                f"Il servizio {item.runtime_label} verrà arrestato. Le integrazioni esterne "
                "che puntano a questo motore dovranno essere riconfigurate."
            )
    else:
        if item.loaded_in_ram:
            warnings.append(
                f"{item.name} è attualmente caricato in RAM: verrà scaricato prima della rimozione."
            )
        warnings.append(
            f"Rimuove il modello locale (~{item.disk_gb:.1f} GB). Il runtime {item.runtime_label} resterà installato."
        )

    return UninstallImpact(
        item_id=item.id,
        name=item.name,
        kind=item.kind,
        shared_runtime=shared_runtime,
        dependents=dependents,
        warnings=warnings,
        disk_gb=item.disk_gb,
        can_uninstall=True,
    )
