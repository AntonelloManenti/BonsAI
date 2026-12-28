"""Automatic Specialist-First model router and local runner for the Home hub.

Keeps Home zero-noise: users never pick ports, engines, or quantizations.
BonsAI resolves the Task Spec -> Specialty -> Specialist Model via the
declarative registries in `bonsai.detection.specialty_router`, injects real
deterministic PC metrics when `needs_local_context` is True, and applies
anti-loop `repeat_penalty` on local generation.
"""

from __future__ import annotations

import time
from typing import Any

import httpx

from bonsai.adapters import get_adapter
from bonsai.detection.detector import build_pc_summary
from bonsai.detection.models_manager import get_my_models_payload
from bonsai.detection.specialty_router import (
    DEFAULT_REPEAT_PENALTY,
    LOW_RAM_CRITICAL_GB,
    SPECIALTY_REGISTRY,
    USE_CASE_REGISTRY,
    collect_local_system_context,
    resolve_use_case_spec,
    select_specialist_model,
)
from bonsai.hardware import get_hardware_profile, get_status_snapshot

# Backward-compatible export of prompts derived from USE_CASE_REGISTRY
TASK_SYSTEM_PROMPTS: dict[str, str] = {
    uc_id: str(uc.get("system_prompt") or "")
    for uc_id, uc in USE_CASE_REGISTRY.items()
}


def select_best_model_for_task(
    activity_id: str | None = None,
    managed_models: list[dict[str, Any]] | None = None,
    profile_dict: dict[str, Any] | None = None,
    other_models: list[dict[str, Any]] | None = None,
    *,
    title: str = "",
    description: str = "",
    prompt: str = "",
    preferred_specialty: str | None = None,
) -> dict[str, Any] | None:
    """Deterministically pick the best already-installed specialist model for a task."""
    if managed_models is None:
        inv = get_my_models_payload(force_scan=False)
        managed_models = inv.get("managed_models") or []
        if other_models is None:
            other_models = inv.get("other_models") or []
    if profile_dict is None:
        profile_dict = get_hardware_profile().to_dict()

    spec = resolve_use_case_spec(
        activity_id,
        title=title,
        description=description,
        prompt=prompt,
        preferred_specialty=preferred_specialty,
    )
    decision = select_specialist_model(
        spec,
        managed_models=managed_models,
        other_models=other_models or [],
        profile_dict=profile_dict,
    )
    return decision.get("selected")


def get_home_status(
    activity_id: str | None = None,
    *,
    title: str = "",
    description: str = "",
    prompt: str = "",
    preferred_specialty: str | None = None,
) -> dict[str, Any]:
    """Return specialist-first readiness status for Home."""
    profile_dict = get_hardware_profile().to_dict()
    pc_summary = build_pc_summary(profile_dict)
    inv = get_my_models_payload(force_scan=False)
    managed = inv.get("managed_models") or []
    other = inv.get("other_models") or []

    use_case_spec = resolve_use_case_spec(
        activity_id,
        title=title,
        description=description,
        prompt=prompt,
        preferred_specialty=preferred_specialty,
    )
    decision = select_specialist_model(
        use_case_spec,
        managed_models=managed,
        other_models=other,
        profile_dict=profile_dict,
    )

    low_ram_hint = ""
    if decision.get("low_ram_critical"):
        low_ram_hint = (
            f"Memoria libera molto bassa ({decision['available_ram_gb']:.1f} GB < "
            f"{LOW_RAM_CRITICAL_GB:.1f} GB): chiudi qualche programma prima di avviare il modello."
        )
    elif pc_summary.get("low_ram_warning"):
        low_ram_hint = "Memoria quasi piena: chiudi qualche scheda del browser per risposte più veloci."

    chosen = decision.get("selected")
    if chosen is None:
        return {
            "ready": False,
            "needs_catalog": True,
            "specialist_missing": bool(decision.get("specialist_missing", True)),
            "missing_message": str(decision.get("missing_message") or ""),
            "specialty": decision["specialty"],
            "specialty_label": decision["specialty_label"],
            "secondary_specialty": decision.get("secondary_specialty"),
            "catalog_filter": decision["catalog_filter"],
            "recommended_catalog_ids": decision["recommended_catalog_ids"],
            "standalone_specialists": decision["standalone_specialists"],
            "available_ram_gb": decision["available_ram_gb"],
            "low_ram_critical": decision["low_ram_critical"],
            "auto_resolved": use_case_spec["auto_resolved"],
            "fallback_classification": use_case_spec["fallback_classification"],
            "resolution_reason": use_case_spec["resolution_reason"],
            "model": None,
            "low_ram_hint": low_ram_hint,
        }

    return {
        "ready": True,
        "needs_catalog": False,
        "specialist_missing": False,
        "missing_message": "",
        "specialty": decision["specialty"],
        "specialty_label": decision["specialty_label"],
        "secondary_specialty": decision.get("secondary_specialty"),
        "catalog_filter": decision["catalog_filter"],
        "recommended_catalog_ids": decision["recommended_catalog_ids"],
        "standalone_specialists": decision["standalone_specialists"],
        "available_ram_gb": decision["available_ram_gb"],
        "low_ram_critical": decision["low_ram_critical"],
        "auto_resolved": use_case_spec["auto_resolved"],
        "fallback_classification": use_case_spec["fallback_classification"],
        "resolution_reason": use_case_spec["resolution_reason"],
        "model": chosen,
        "low_ram_hint": low_ram_hint,
    }


def _ensure_ollama_running(timeout_s: float = 12.0) -> bool:
    adapter = get_adapter("ollama")
    if adapter is None:
        return False
    if adapter.is_running():
        return True
    adapter.start()
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            with httpx.Client(timeout=0.6, trust_env=False) as client:
                resp = client.get("http://127.0.0.1:11434/api/tags")
                if resp.status_code == 200:
                    return True
        except httpx.HTTPError:
            pass
        time.sleep(0.5)
    return False


def build_system_prompt(
    use_case_spec: dict[str, Any],
    *,
    target_language: str = "",
    system_context: dict[str, Any] | None = None,
) -> str:
    """Assemble the final system prompt with optional local context injection."""
    base_prompt = str(
        use_case_spec.get("system_prompt")
        or "Sei BonsAI, un assistente locale semplice, chiaro e utile. Rispondi nella lingua dell'utente."
    )
    if use_case_spec.get("id") == "translate_offline" and target_language.strip():
        base_prompt += f" Lingua di destinazione: {target_language.strip()}."
    if system_context and system_context.get("prompt_block"):
        base_prompt += f"\n\n{system_context['prompt_block']}"
    return base_prompt


def run_home_request(
    prompt: str,
    activity_id: str | None = None,
    extra_text: str = "",
    target_language: str = "",
    history: list[dict[str, str]] | None = None,
    *,
    title: str = "",
    description: str = "",
    preferred_specialty: str | None = None,
) -> dict[str, Any]:
    """Select the best specialist model, auto-start engine if stopped, and run locally."""
    use_case_spec = resolve_use_case_spec(
        activity_id,
        title=title,
        description=description,
        prompt=prompt,
        preferred_specialty=preferred_specialty,
    )
    status = get_home_status(
        activity_id=activity_id,
        title=title,
        description=description,
        prompt=prompt,
        preferred_specialty=preferred_specialty,
    )
    if status.get("needs_catalog") or not status.get("model"):
        msg = status.get("missing_message") or (
            "Non hai ancora uno specialista adatto installato sul PC. Apri il Catalogo per scaricarlo."
        )
        return {
            "ok": False,
            "needs_catalog": True,
            "specialist_missing": True,
            "missing_message": msg,
            "specialty": status.get("specialty"),
            "specialty_label": status.get("specialty_label"),
            "catalog_filter": status.get("catalog_filter"),
            "recommended_catalog_ids": status.get("recommended_catalog_ids"),
            "retryable": False,
            "low_ram_hint": status.get("low_ram_hint", ""),
            "reply": msg,
        }

    chosen = status["model"]
    model_name = str(chosen["name"])
    runtime_id = str(chosen["runtime_id"])

    if not _ensure_ollama_running():
        return {
            "ok": False,
            "needs_catalog": False,
            "specialist_missing": False,
            "retryable": True,
            "model": model_name,
            "runtime_id": runtime_id,
            "specialty": status.get("specialty"),
            "specialty_label": status.get("specialty_label"),
            "reason": chosen.get("reason", ""),
            "low_ram_hint": status.get("low_ram_hint", ""),
            "reply": "Il motore locale non risponde al momento. Controlla che non ci siano blocchi e premi Riprova.",
        }

    system_context = None
    if use_case_spec.get("needs_local_context"):
        try:
            profile_dict = get_hardware_profile().to_dict()
            snap_dict = get_status_snapshot().to_dict()
        except Exception:
            profile_dict = {}
            snap_dict = {}
        system_context = collect_local_system_context(profile_dict, snap_dict)

    sys_prompt = build_system_prompt(
        use_case_spec,
        target_language=target_language,
        system_context=system_context,
    )

    messages: list[dict[str, str]] = [{"role": "system", "content": sys_prompt}]
    for msg in history or []:
        role = str(msg.get("role") or "")
        content = str(msg.get("content") or "").strip()
        if role in ("user", "assistant") and content:
            messages.append({"role": role, "content": content})

    user_content = prompt.strip()
    if extra_text.strip():
        user_content = f"{user_content}\n\n{extra_text.strip()}" if user_content else extra_text.strip()

    if not user_content:
        return {
            "ok": False,
            "needs_catalog": False,
            "retryable": False,
            "model": model_name,
            "runtime_id": runtime_id,
            "specialty": status.get("specialty"),
            "specialty_label": status.get("specialty_label"),
            "reason": chosen.get("reason", ""),
            "reply": "Scrivi una richiesta prima di inviare.",
        }

    messages.append({"role": "user", "content": user_content})

    try:
        with httpx.Client(timeout=120.0, trust_env=False) as client:
            resp = client.post(
                "http://127.0.0.1:11434/api/chat",
                json={
                    "model": model_name,
                    "messages": messages,
                    "stream": False,
                    "options": {
                        "repeat_penalty": DEFAULT_REPEAT_PENALTY,
                    },
                },
            )
            if resp.status_code != 200:
                return {
                    "ok": False,
                    "needs_catalog": False,
                    "retryable": True,
                    "model": model_name,
                    "runtime_id": runtime_id,
                    "specialty": status.get("specialty"),
                    "specialty_label": status.get("specialty_label"),
                    "reason": chosen.get("reason", ""),
                    "low_ram_hint": status.get("low_ram_hint", ""),
                    "reply": "Il modello non ha risposto come previsto. Premi Riprova tra qualche secondo.",
                }
            data = resp.json()
            msg = data.get("message") if isinstance(data, dict) else None
            content = str(msg.get("content") or "").strip() if isinstance(msg, dict) else ""
            if not content:
                return {
                    "ok": False,
                    "needs_catalog": False,
                    "retryable": True,
                    "model": model_name,
                    "runtime_id": runtime_id,
                    "specialty": status.get("specialty"),
                    "specialty_label": status.get("specialty_label"),
                    "reason": chosen.get("reason", ""),
                    "low_ram_hint": status.get("low_ram_hint", ""),
                    "reply": "Il modello ha restituito una risposta vuota. Prova a riformulare la domanda.",
                }
            return {
                "ok": True,
                "needs_catalog": False,
                "specialist_missing": False,
                "retryable": False,
                "model": model_name,
                "runtime_id": runtime_id,
                "specialty": status.get("specialty"),
                "specialty_label": status.get("specialty_label"),
                "reason": chosen.get("reason", ""),
                "system_context_used": system_context is not None,
                "low_ram_hint": status.get("low_ram_hint", ""),
                "reply": content,
            }
    except httpx.HTTPError:
        return {
            "ok": False,
            "needs_catalog": False,
            "retryable": True,
            "model": model_name,
            "runtime_id": runtime_id,
            "specialty": status.get("specialty"),
            "specialty_label": status.get("specialty_label"),
            "reason": chosen.get("reason", ""),
            "low_ram_hint": status.get("low_ram_hint", ""),
            "reply": "La connessione locale si è interrotta. Premi Riprova per continuare.",
        }


__all__ = [
    "SPECIALTY_REGISTRY",
    "USE_CASE_REGISTRY",
    "TASK_SYSTEM_PROMPTS",
    "select_best_model_for_task",
    "get_home_status",
    "build_system_prompt",
    "run_home_request",
]
