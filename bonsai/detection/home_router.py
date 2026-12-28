"""Automatic model router and task-aware local runner for the Home hub.

Keeps Home zero-noise: users never pick ports, engines, or quantizations.
BonsAI selects the best installed local model, starts its engine if stopped,
and executes the request locally with friendly error messages.
"""

from __future__ import annotations

import time
from typing import Any

import httpx

from bonsai.adapters import get_adapter
from bonsai.detection.detector import build_pc_summary
from bonsai.detection.models_manager import get_my_models_payload
from bonsai.hardware import get_hardware_profile

TASK_SYSTEM_PROMPTS: dict[str, str] = {
    "summarize_pdf": "Riassumi il testo in modo chiaro, conciso e con punti elenco facili da leggere.",
    "ask_files": "Rispondi in modo chiaro e diretto basandoti esclusivamente sul testo fornito.",
    "extract_data": "Estrai cifre, date, nomi e tabelle principali dal testo in forma ordinata.",
    "rewrite_improve": "Riscrivi il testo migliorandone chiarezza, tono e correttezza grammaticale.",
    "translate_offline": "Traduci fedelmente il testo nella lingua richiesta, mantenendo un tono naturale.",
    "brainstorming": "Proponi idee concrete, strutturate e una scaletta chiara e subito utilizzabile.",
    "write_debug_code": "Aiuta a scrivere o correggere codice con esempi puliti e spiegazioni brevi.",
    "generate_queries": "Genera il comando o la query richiesta in modo corretto e spiegala in una riga.",
    "transcribe_meetings": "Riordina e pulisci gli appunti della riunione evidenziando argomenti e decisioni.",
    "create_minutes": "Crea un verbale ordinato con sintesi, decisioni prese e prossimi passi.",
    "ocr_photo_text": "Aiuta a pulire, riordinare e correggere il testo estratto da foto o documenti.",
    "describe_images": "Fornisci una descrizione chiara e ordinata utile per catalogare contenuti.",
    "optimize_pc": "Dai consigli semplici e pratici per liberare memoria RAM e velocizzare il computer.",
    "customize_apps": "Suggerisci configurazioni semplici e flussi pratici adatti a utenti non tecnici.",
}


def select_best_model_for_task(
    activity_id: str | None = None,
    managed_models: list[dict[str, Any]] | None = None,
    profile_dict: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Deterministically pick the best already-installed local model for a task."""
    if managed_models is None:
        managed_models = get_my_models_payload(force_scan=False).get("managed_models") or []
    if profile_dict is None:
        profile_dict = get_hardware_profile().to_dict()

    # Only Ollama models can run directly via the built-in local /api/chat runner today
    runnable = [m for m in managed_models if str(m.get("runtime_id") or "").lower() == "ollama"]
    if not runnable:
        return None

    total_ram = float((profile_dict.get("memory") or {}).get("total_gb") or 0.0)
    act = str(activity_id or "").strip().lower()

    def _score(m: dict[str, Any]) -> tuple[int, float]:
        name = str(m.get("name") or "").lower()
        disk_gb = float(m.get("disk_gb") or 0.0)
        score = 0
        if m.get("loaded_in_ram"):
            score += 50  # Prefer already loaded model for instant reply
        if act in ("write_debug_code", "generate_queries") and "coder" in name:
            score += 40
        if act == "translate_offline" and ("qwen" in name or "gemma" in name):
            score += 20
        if act in ("summarize_pdf", "ask_files", "rewrite_improve") and (
            "llama3.2" in name or "gemma2" in name or "qwen2.5" in name
        ):
            score += 15
        # Favor compact models on <= 16 GB RAM PCs
        if total_ram <= 18.0 and disk_gb <= 3.0:
            score += 20
        elif total_ram <= 18.0 and disk_gb > 6.0:
            score -= 30
        return (score, -disk_gb)

    runnable.sort(key=_score, reverse=True)
    return runnable[0]


def get_home_status(activity_id: str | None = None) -> dict[str, Any]:
    """Return lightweight status for Home: chosen model, low-RAM hint, no-models flag."""
    profile_dict = get_hardware_profile().to_dict()
    pc_summary = build_pc_summary(profile_dict)
    inv = get_my_models_payload(force_scan=False)
    managed = inv.get("managed_models") or []
    best = select_best_model_for_task(activity_id=activity_id, managed_models=managed, profile_dict=profile_dict)

    low_ram_hint = ""
    if pc_summary.get("low_ram_warning"):
        low_ram_hint = "Memoria quasi piena: chiudi qualche scheda del browser per risposte più veloci."

    if best is None:
        return {
            "ready": False,
            "needs_catalog": True,
            "model": None,
            "low_ram_hint": low_ram_hint,
        }
    return {
        "ready": True,
        "needs_catalog": False,
        "model": {
            "name": best["name"],
            "runtime_id": best["runtime_id"],
            "runtime_label": best["runtime_label"],
            "loaded_in_ram": bool(best.get("loaded_in_ram")),
            "engine_running": bool(best.get("engine_running")),
        },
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


def run_home_request(
    prompt: str,
    activity_id: str | None = None,
    extra_text: str = "",
    target_language: str = "",
    history: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Select the best local model, auto-start its engine if stopped, and run the request."""
    status = get_home_status(activity_id=activity_id)
    if status.get("needs_catalog") or not status.get("model"):
        return {
            "ok": False,
            "needs_catalog": True,
            "retryable": False,
            "low_ram_hint": status.get("low_ram_hint", ""),
            "reply": "Non hai ancora nessun modello installato sul PC. Apri il Catalogo per scaricare un modello consigliato.",
        }

    chosen = status["model"]
    model_name = str(chosen["name"])
    runtime_id = str(chosen["runtime_id"])

    if not _ensure_ollama_running():
        return {
            "ok": False,
            "needs_catalog": False,
            "retryable": True,
            "model": model_name,
            "runtime_id": runtime_id,
            "low_ram_hint": status.get("low_ram_hint", ""),
            "reply": "Il motore locale non risponde al momento. Controlla che non ci siano blocchi e premi Riprova.",
        }

    sys_prompt = TASK_SYSTEM_PROMPTS.get(
        str(activity_id or "").strip().lower(),
        "Sei BonsAI, un assistente locale semplice, chiaro e utile. Rispondi nella lingua dell'utente.",
    )
    if activity_id == "translate_offline" and target_language.strip():
        sys_prompt += f" Lingua di destinazione: {target_language.strip()}."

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
                },
            )
            if resp.status_code != 200:
                return {
                    "ok": False,
                    "needs_catalog": False,
                    "retryable": True,
                    "model": model_name,
                    "runtime_id": runtime_id,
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
                    "low_ram_hint": status.get("low_ram_hint", ""),
                    "reply": "Il modello ha restituito una risposta vuota. Prova a riformulare la domanda.",
                }
            return {
                "ok": True,
                "needs_catalog": False,
                "retryable": False,
                "model": model_name,
                "runtime_id": runtime_id,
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
            "low_ram_hint": status.get("low_ram_hint", ""),
            "reply": "La connessione locale si è interrotta. Premi Riprova per continuare.",
        }
