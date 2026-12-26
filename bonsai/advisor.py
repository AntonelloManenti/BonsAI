"""Deterministic recommendation engine: task x quantization x RAM x runtime."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from bonsai.adapters.base import InstalledItem
from bonsai.hardware.models import HardwareProfile

# Transparent preference matrix for each task
_TASK_MATRIX: dict[str, dict[str, Any]] = {
    "email": {
        "label": "Scrivere email",
        "keywords": ("phi", "qwen", "llama", "gemma", "mistral", "smollm"),
        "preferred_quant": ("Q4_K_M", "Q4_0", "Q5_K_M", "GGUF"),
        "min_free_ram_gb": 2.0,
        "explore_suggestion": "Phi-3-mini • 3.8B (Q4_K_M)",
    },
    "pdf": {
        "label": "Riassumere un PDF",
        "keywords": ("phi", "qwen", "llama", "mistral", "embed"),
        "preferred_quant": ("Q4_K_M", "Q4_0", "Q5_K_M", "GGUF"),
        "min_free_ram_gb": 2.5,
        "explore_suggestion": "Phi-3-mini • 3.8B + nomic-embed-text • v1.5",
    },
    "python": {
        "label": "Generare codice Python",
        "keywords": ("coder", "code", "qwen", "deepseek", "phi"),
        "preferred_quant": ("Q4_K_M", "Q5_K_M", "Q4_0", "GGUF"),
        "min_free_ram_gb": 1.8,
        "explore_suggestion": "Qwen2.5-Coder • 1.5B (Q4_K_M)",
    },
    "sql": {
        "label": "Fare query SQL",
        "keywords": ("coder", "sql", "qwen", "smollm", "phi"),
        "preferred_quant": ("Q4_K_M", "Q4_0", "GGUF"),
        "min_free_ram_gb": 1.5,
        "explore_suggestion": "Qwen2.5-Coder • 1.5B (Q4_K_M)",
    },
    "offline": {
        "label": "Offline poca RAM",
        "keywords": ("smollm", "1.5b", "1.7b", "tiny", "mini", "qwen"),
        "preferred_quant": ("Q4_K_M", "Q4_0", "Q3_K_M", "GGUF"),
        "min_free_ram_gb": 1.2,
        "explore_suggestion": "SmolLM2-Instruct • 1.7B (Q4_K_M)",
    },
}


@dataclass(frozen=True)
class Recommendation:
    task: str
    task_label: str
    recommended_item: dict[str, Any] | None
    reason: str
    explore_suggestion: str
    available_ram_gb: float
    total_ram_gb: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _score_model(
    item: InstalledItem,
    rule: dict[str, Any],
    available_ram_gb: float,
) -> float:
    score = 0.0
    haystack = f"{item.name} {' '.join(item.tags)} {item.description}".lower()

    for idx, kw in enumerate(rule["keywords"]):
        if kw in haystack:
            score += max(2.0, 12.0 - idx * 2.0)
            break

    if item.quantization in rule["preferred_quant"]:
        score += 4.0

    # Conservative RAM headroom: ~1.25x the on-disk size
    estimated_ram = max(0.4, item.disk_gb * 1.25)
    if estimated_ram <= available_ram_gb:
        score += 6.0
    elif estimated_ram <= available_ram_gb + 1.0:
        score += 1.0
    else:
        score -= 5.0

    # Small bonus for standalone engines or models already loaded in RAM
    if item.standalone:
        score += 1.5
    if item.loaded_in_ram:
        score += 1.0

    return score


def recommend_for_task(
    task: str,
    profile: HardwareProfile,
    items: list[InstalledItem],
) -> Recommendation:
    key = task.strip().lower()
    if key not in _TASK_MATRIX:
        key = "email"

    rule = _TASK_MATRIX[key]
    models = [item for item in items if item.kind == "model"]
    available_ram = profile.memory.available_gb
    total_ram = profile.memory.total_gb

    if not models:
        return Recommendation(
            task=key,
            task_label=rule["label"],
            recommended_item=None,
            reason=(
                f"Nessun modello locale rilevato (RAM libera: {available_ram:.1f} / {total_ram:.1f} GB). "
                "Apri Esplora per scaricare un modello adatto al tuo PC."
            ),
            explore_suggestion=rule["explore_suggestion"],
            available_ram_gb=available_ram,
            total_ram_gb=total_ram,
        )

    ranked = sorted(
        models,
        key=lambda m: _score_model(m, rule, available_ram),
        reverse=True,
    )
    best = ranked[0]
    est_ram = max(0.4, best.disk_gb * 1.25)
    margin = round(available_ram - est_ram, 1)
    margin_note = (
        f"lascia ~{margin:.1f} GB di margine RAM"
        if margin >= 0
        else f"al limite (stima ~{est_ram:.1f} GB su {available_ram:.1f} GB liberi)"
    )

    return Recommendation(
        task=key,
        task_label=rule["label"],
        recommended_item=best.to_dict(),
        reason=f"{best.name} ({best.quantization}) su {best.runtime_label} — {margin_note}.",
        explore_suggestion=rule["explore_suggestion"],
        available_ram_gb=available_ram,
        total_ram_gb=total_ram,
    )
