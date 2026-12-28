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
from bonsai.detection.local_runner import (
    AUDIO_EXTENSIONS,
    IMAGE_EXTENSIONS,
    decode_attachment,
    extract_document_text,
    run_local_asr,
    run_local_ocr,
)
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


def _resolve_recommended_catalog_entry(
    recommended_ids: list[str] | tuple[str, ...],
    ollama_installed: bool,
) -> dict[str, Any] | None:
    """Resolve the first recommended catalog entry for direct in-app download."""
    if not recommended_ids:
        return None
    from bonsai.detection.catalog_manager import CURATED_CATALOG

    by_id = {str(e.get("id") or ""): e for e in CURATED_CATALOG}
    for eid in recommended_ids:
        entry = by_id.get(str(eid))
        if entry:
            has_ollama_tag = bool(str(entry.get("ollama_tag") or "").strip())
            dest = "ollama" if (ollama_installed and has_ollama_tag) else "bonsai-builtin"
            return {
                "entry_id": str(entry["id"]),
                "name": str(entry["name"]),
                "specialty": str(entry.get("specialty") or ""),
                "ollama_tag": str(entry.get("ollama_tag") or ""),
                "disk_gb": float(entry.get("disk_gb") or 0.0),
                "ram_gb": float(entry.get("ram_gb") or 0.0),
                "reason": str(entry.get("role_summary") or entry.get("description") or ""),
                "destination": dest,
            }
    return None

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
    engines = inv.get("engines") or []
    ollama_installed = any(str(e.get("id") or "").lower() == "ollama" for e in engines)
    if chosen is None:
        rec_entry = _resolve_recommended_catalog_entry(
            decision.get("recommended_catalog_ids") or [],
            ollama_installed=ollama_installed,
        )
        rec_name = rec_entry["name"] if rec_entry else decision["specialty_label"]
        missing_msg = f"Per questa attività ti consiglio {rec_name} (non ancora installato)."
        return {
            "ready": False,
            "needs_catalog": True,
            "specialist_missing": True,
            "resolution_state": "missing",
            "action_type": "download_and_start",
            "recommended_model": rec_entry,
            "missing_message": missing_msg,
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

    is_standalone = bool(chosen.get("is_standalone"))
    engine_running = bool(chosen.get("engine_running", True))
    action_type = "use" if (is_standalone or engine_running) else "start_and_use"
    rec_installed = {
        "entry_id": "",
        "name": str(chosen.get("name") or ""),
        "runtime_id": str(chosen.get("runtime_id") or ""),
        "runtime_label": str(chosen.get("runtime_label") or ""),
        "path": str(chosen.get("path") or ""),
        "is_standalone": is_standalone,
        "can_run_directly": bool(chosen.get("can_run_directly", not is_standalone)),
        "engine_running": engine_running,
        "loaded_in_ram": bool(chosen.get("loaded_in_ram")),
        "reason": str(chosen.get("reason") or ""),
        "specialty": str(chosen.get("specialty") or decision["specialty"]),
        "specialty_label": str(chosen.get("specialty_label") or decision["specialty_label"]),
    }
    return {
        "ready": True,
        "needs_catalog": False,
        "specialist_missing": False,
        "resolution_state": "installed",
        "action_type": action_type,
        "recommended_model": rec_installed,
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
    attachments: list[dict[str, Any]] | None = None,
    *,
    title: str = "",
    description: str = "",
    preferred_specialty: str | None = None,
) -> dict[str, Any]:
    """Select the best specialist model, run local OCR/file/audio handlers, and respond locally."""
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

    # Decode optional uploaded files safely
    decoded_files: list[tuple[str, str, bytes]] = []
    attachment_notes: list[str] = []
    vision_images_b64: list[str] = []
    extracted_doc_blocks: list[str] = []
    for att in attachments or []:
        if not isinstance(att, dict):
            continue
        try:
            fname, fext, fraw = decode_attachment(att)
        except ValueError as exc:
            attachment_notes.append(str(exc))
            continue
        if not fraw:
            continue
        decoded_files.append((fname, fext, fraw))

    chosen = status.get("model")

    # Direct local OCR runner (works for standalone PP-OCRv6 ONNX / PaddleOCR / Tesseract / Windows OCR)
    if (
        str(activity_id or "") == "ocr_photo_text"
        or (chosen and chosen.get("is_standalone") and chosen.get("specialty") == "ocr")
    ):
        if decoded_files:
            ocr_texts: list[str] = []
            ocr_engines: list[str] = []
            ocr_errors: list[str] = []
            m_name = str((chosen or {}).get("name") or "PP-OCRv6")
            m_path = str((chosen or {}).get("path") or "") or None
            for fname, fext, fraw in decoded_files:
                res = run_local_ocr(fname, fext, fraw, model_name=m_name, model_path=m_path)
                if res.get("ok"):
                    ocr_engines.append(str(res.get("engine") or "ocr"))
                    body = str(res.get("text") or "").strip() or "(nessun testo rilevato nell'immagine)"
                    ocr_texts.append(f"Testo estratto da '{fname}':\n{body}")
                else:
                    ocr_errors.append(str(res.get("message") or f"Errore OCR su '{fname}'."))
            parts = ocr_texts + ocr_errors
            ok_any = bool(ocr_texts)
            return {
                "ok": ok_any,
                "needs_catalog": False,
                "specialist_missing": False,
                "resolution_state": status.get("resolution_state", "installed"),
                "action_type": status.get("action_type", "use"),
                "recommended_model": status.get("recommended_model"),
                "retryable": False,
                "model": m_name,
                "runtime_id": str((chosen or {}).get("runtime_id") or "standalone"),
                "specialty": "ocr",
                "specialty_label": status.get("specialty_label"),
                "reason": (chosen or {}).get("reason", ""),
                "ocr_engine": ", ".join(dict.fromkeys(ocr_engines)),
                "low_ram_hint": status.get("low_ram_hint", ""),
                "reply": "\n\n".join(parts) if parts else "Nessun testo estratto.",
            }
        # If no image/PDF was attached yet, check if user pasted text to organize
        if extra_text.strip() or prompt.strip():
            # If only standalone OCR is present without a chat model, return clear guidance
            if chosen and chosen.get("is_standalone"):
                return {
                    "ok": True,
                    "needs_catalog": False,
                    "specialist_missing": False,
                    "resolution_state": "installed",
                    "action_type": "use",
                    "recommended_model": status.get("recommended_model"),
                    "retryable": False,
                    "model": str(chosen.get("name") or ""),
                    "runtime_id": str(chosen.get("runtime_id") or "standalone"),
                    "specialty": "ocr",
                    "specialty_label": status.get("specialty_label"),
                    "low_ram_hint": status.get("low_ram_hint", ""),
                    "reply": (
                        "Per leggere testo con l'OCR locale, carica un'immagine (.png, .jpg, .webp) "
                        "o un PDF tramite il riquadro 'Allega immagine o PDF' qui sopra."
                    ),
                }

    # Direct local ASR handling for meeting transcription / minutes
    if decoded_files and any(fext in AUDIO_EXTENSIONS for _fn, fext, _fr in decoded_files):
        m_name = str((chosen or {}).get("name") or "Faster-Whisper")
        asr_texts: list[str] = []
        asr_errors: list[str] = []
        for fname, fext, fraw in decoded_files:
            if fext not in AUDIO_EXTENSIONS:
                continue
            res = run_local_asr(fname, fext, fraw, model_name=m_name)
            if res.get("ok") and res.get("text"):
                asr_texts.append(f"Trascrizione di '{fname}':\n{res['text']}")
            else:
                asr_errors.append(str(res.get("message") or ""))
        if asr_texts:
            extracted_doc_blocks.extend(asr_texts)
        elif asr_errors and not extra_text.strip():
            return {
                "ok": False,
                "needs_catalog": status.get("needs_catalog", False),
                "specialist_missing": status.get("specialist_missing", False),
                "resolution_state": status.get("resolution_state", "missing"),
                "action_type": status.get("action_type", "download_and_start"),
                "recommended_model": status.get("recommended_model"),
                "retryable": False,
                "model": m_name if chosen else None,
                "specialty": status.get("specialty"),
                "specialty_label": status.get("specialty_label"),
                "low_ram_hint": status.get("low_ram_hint", ""),
                "reply": "\n\n".join(asr_errors),
            }

    # Extract text from document attachments and collect images for vision models
    for fname, fext, fraw in decoded_files:
        if fext in IMAGE_EXTENSIONS:
            import base64 as _b64

            vision_images_b64.append(_b64.b64encode(fraw).decode("ascii"))
            continue
        if fext in AUDIO_EXTENSIONS:
            continue
        doc_text, note = extract_document_text(fname, fext, fraw)
        if doc_text:
            extracted_doc_blocks.append(f"--- File allegato: {fname} ---\n{doc_text}")
        if note:
            attachment_notes.append(note)

    if status.get("needs_catalog") or not status.get("model"):
        msg = status.get("missing_message") or (
            "Per questa attività ti consiglio di scaricare il modello consigliato."
        )
        return {
            "ok": False,
            "needs_catalog": True,
            "specialist_missing": True,
            "resolution_state": "missing",
            "action_type": "download_and_start",
            "recommended_model": status.get("recommended_model"),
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
            "resolution_state": "installed",
            "action_type": "start_and_use",
            "recommended_model": status.get("recommended_model"),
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

    messages: list[dict[str, Any]] = [{"role": "system", "content": sys_prompt}]
    for msg in history or []:
        role = str(msg.get("role") or "")
        content = str(msg.get("content") or "").strip()
        if role in ("user", "assistant") and content:
            messages.append({"role": role, "content": content})

    user_parts = [p for p in (prompt.strip(), extra_text.strip(), "\n\n".join(extracted_doc_blocks)) if p]
    user_content = "\n\n".join(user_parts).strip()

    if not user_content and vision_images_b64:
        user_content = "Descrivi in dettaglio questa immagine."

    if not user_content:
        note_msg = "\n".join(attachment_notes) if attachment_notes else "Scrivi una richiesta o allega un file prima di inviare."
        return {
            "ok": False,
            "needs_catalog": False,
            "retryable": False,
            "model": model_name,
            "runtime_id": runtime_id,
            "specialty": status.get("specialty"),
            "specialty_label": status.get("specialty_label"),
            "reason": chosen.get("reason", ""),
            "reply": note_msg,
        }

    user_msg: dict[str, Any] = {"role": "user", "content": user_content}
    if vision_images_b64:
        user_msg["images"] = vision_images_b64
    messages.append(user_msg)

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
