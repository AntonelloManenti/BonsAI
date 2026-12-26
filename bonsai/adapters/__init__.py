"""Centralized registry of local runtime adapters."""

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
    """Compute cascading side effects before removing a model or runtime."""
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
                f"Removing/stopping {item.runtime_label} will prevent "
                f"{len(dependents)} linked model{'s' if len(dependents) != 1 else ''} from starting."
            )
        else:
            warnings.append(
                f"The {item.runtime_label} service will be stopped. External integrations "
                "using this engine will need to be reconfigured."
            )
    else:
        if item.loaded_in_ram:
            warnings.append(
                f"{item.name} is currently loaded in RAM and will be unloaded before removal."
            )
        warnings.append(
            f"Removes the local model (~{item.disk_gb:.1f} GB). The {item.runtime_label} runtime will stay installed."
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
