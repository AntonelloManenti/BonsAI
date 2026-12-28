"""Data-driven Specialist-First router registries for BonsAI Home.

Architecture:
    Task Spec -> Specialty -> Specialist Model

Two declarative registries keep routing auto-extensible without per-card if/else:
  1. SPECIALTY_REGISTRY: model classification rules, catalog recommendations,
     hardware compatibility, allowed fallbacks, and hard cross-domain exclusions.
  2. USE_CASE_REGISTRY: exact mapping of every real Home activity card to its
     preferred_specialty, optional secondary_specialty, and needs_local_context.

Future Home activities:
  - If a new use case declares `preferred_specialty`, routing picks the best
    compatible specialist automatically.
  - Otherwise a deterministic multilingual keyword classifier infers the
    specialty and marks `fallback_classification=True`.
"""

from __future__ import annotations

import re
from typing import Any

import psutil

from bonsai.detection.detector import _is_dedicated_gpu

OS_HEADROOM_GB = 1.5
LOW_RAM_CRITICAL_GB = 1.5
DEFAULT_REPEAT_PENALTY = 1.15

# ---------- 1. Declarative Specialty Registry ----------
SPECIALTY_REGISTRY: dict[str, dict[str, Any]] = {
    "coder": {
        "id": "coder",
        "label": "Codice",
        "catalog_use": "codice",
        "domain_isolated": True,
        "match_tokens": ("coder", "codellama", "starcoder", "deepseek-coder", "devstral", "codegemma", "qwen2.5-coder"),
        "path_tokens": ("coder", "codellama", "starcoder"),
        "preferred_families": ("qwen2.5-coder", "deepseek-coder", "codellama", "starcoder", "codegemma"),
        "recommended_catalog_ids": ("qwen-2.5-coder-1.5b", "qwen-2.5-coder-7b"),
        "allowed_fallbacks": (),
        "hard_exclusions": ("ocr", "asr", "pii", "vision"),
        "keywords": (
            "codice", "code", "script", "python", "javascript", "sql", "query",
            "debug", "bug", "errore", "error", "programmazione", "programming",
            "shell", "bash", "powershell", "terminale", "terminal", "comando", "command",
        ),
        "system_prompt": "Aiuta a scrivere o correggere codice con esempi puliti e spiegazioni brevi.",
    },
    "ocr": {
        "id": "ocr",
        "label": "OCR / Testo da foto",
        "catalog_use": "ocr_privacy",
        "domain_isolated": True,
        "match_tokens": ("ocr", "paddleocr", "pp-ocr", "tesseract", "easyocr", "trocr", "got-ocr", "doctr", "paddlex"),
        "path_tokens": ("paddleocr", "pp-ocr", "paddlex", "ocr", "tesseract", "easyocr"),
        "preferred_families": ("paddleocr", "pp-ocr", "got-ocr", "trocr"),
        "recommended_catalog_ids": ("paddleocr-onnx",),
        "allowed_fallbacks": (),
        "hard_exclusions": ("coder", "asr", "pii"),
        "keywords": (
            "ocr", "scontrino", "receipt", "scansione", "scan", "screenshot",
            "testo da foto", "text from photo", "fattura scansionata", "immagine testo",
        ),
        "system_prompt": "Aiuta a leggere, pulire e riordinare il testo estratto da foto, screenshot o scansioni.",
    },
    "vision": {
        "id": "vision",
        "label": "Visione / Immagini",
        "catalog_use": "ocr_privacy",
        "domain_isolated": True,
        "match_tokens": ("llava", "moondream", "minicpm-v", "qwen2-vl", "qwen2.5-vl", "gemma3", "vision", "bakllava", "pixtral", "smolvlm"),
        "path_tokens": ("llava", "moondream", "minicpm-v", "qwen2-vl", "qwen2.5-vl", "smolvlm"),
        "preferred_families": ("moondream", "qwen2.5-vl", "smolvlm", "minicpm-v", "llava"),
        "recommended_catalog_ids": ("moondream2",),
        "allowed_fallbacks": (),
        "hard_exclusions": ("coder", "asr", "pii"),
        "keywords": (
            "immagine", "immagini", "image", "images", "foto", "photo", "descrivi foto",
            "oggetti", "cataloga immagini", "vision", "multimodale", "picture",
        ),
        "system_prompt": "Fornisci una descrizione chiara e ordinata utile per riconoscere oggetti e catalogare immagini.",
    },
    "asr": {
        "id": "asr",
        "label": "Trascrizione audio",
        "catalog_use": "pdf",
        "domain_isolated": True,
        "match_tokens": ("whisper", "faster-whisper", "asr", "vosk", "parakeet", "wav2vec", "speech-to-text", "stt"),
        "path_tokens": ("whisper", "faster-whisper", "vosk", "parakeet", "asr"),
        "preferred_families": ("faster-whisper", "whisper", "parakeet", "vosk"),
        "recommended_catalog_ids": ("faster-whisper-small",),
        "allowed_fallbacks": (),
        "hard_exclusions": ("coder", "ocr", "pii", "vision"),
        "keywords": (
            "audio", "sbobina", "trascrivi", "trascrizione", "transcribe", "transcription",
            "voce", "voice", "vocale", "riunione", "riunioni", "meeting", "lezione",
            "lezioni", "verbale", "verbali", "minutes", "speech", "podcast", "registrazione",
        ),
        "system_prompt": "Riordina e trasforma la trascrizione o gli appunti audio in un testo chiaro con punti chiave.",
    },
    "pii": {
        "id": "pii",
        "label": "Privacy / PII",
        "catalog_use": "ocr_privacy",
        "domain_isolated": True,
        "match_tokens": ("pii", "rizzo", "presidio", "anonim", "redact", "ner-pii"),
        "path_tokens": ("pii", "rizzo", "presidio"),
        "preferred_families": ("rizzo", "presidio"),
        "recommended_catalog_ids": ("rizzo-pii",),
        "allowed_fallbacks": (),
        "hard_exclusions": ("coder", "ocr", "asr", "vision"),
        "keywords": (
            "pii", "privacy", "anonimizza", "anonimizzazione", "anonymize", "dati personali",
            "personal data", "gdpr", "oscura", "redact", "maschera nomi",
        ),
        "system_prompt": "Identifica e oscura nomi, email, telefoni e altri dati personali senza inventare contenuti.",
    },
    "translate": {
        "id": "translate",
        "label": "Traduzione",
        "catalog_use": "traduzioni",
        "domain_isolated": False,
        "match_tokens": ("nllb", "marian", "opus-mt", "aya", "madlad", "translate", "translategemma"),
        "path_tokens": ("nllb", "marian", "opus-mt", "translate"),
        "preferred_families": ("qwen2.5", "qwen", "aya", "gemma2", "llama3.2"),
        "recommended_catalog_ids": ("qwen-2.5-1.5b", "qwen-2.5-3b", "gemma-2-2b"),
        "allowed_fallbacks": ("writing", "summarize"),
        "hard_exclusions": ("coder", "ocr", "asr", "pii", "vision"),
        "keywords": (
            "traduci", "traduzione", "traduzioni", "translate", "translation",
            "lingua", "language", "inglese", "italiano", "spagnolo", "francese", "tedesco",
        ),
        "system_prompt": "Traduci fedelmente il testo nella lingua richiesta, mantenendo un tono naturale.",
    },
    "rag": {
        "id": "rag",
        "label": "Domande su documenti",
        "catalog_use": "pdf",
        "domain_isolated": False,
        "match_tokens": ("bge", "embed", "nomic-embed", "rerank", "e5-", "mxbai-embed"),
        "path_tokens": ("embed", "rerank", "bge"),
        "preferred_families": ("qwen2.5", "llama3.2", "gemma2", "phi3.5"),
        "recommended_catalog_ids": ("llama-3.2-3b", "qwen-2.5-3b", "gemma-2-2b"),
        "allowed_fallbacks": ("summarize", "extraction", "writing"),
        "hard_exclusions": ("coder", "ocr", "asr", "pii", "vision"),
        "keywords": (
            "file", "documenti", "documento", "pdf", "rag", "chiedi ai tuoi file",
            "ask files", "cerca nei documenti", "parla con pdf", "conoscenza locale",
        ),
        "system_prompt": "Rispondi in modo chiaro e diretto basandoti esclusivamente sul testo fornito.",
    },
    "summarize": {
        "id": "summarize",
        "label": "Riassunti",
        "catalog_use": "pdf",
        "domain_isolated": False,
        "match_tokens": ("summari", "bart-large-cnn", "t5-summary", "pegasus"),
        "path_tokens": ("summari", "bart", "pegasus"),
        "preferred_families": ("gemma2", "llama3.2", "qwen2.5", "phi3.5", "smollm2"),
        "recommended_catalog_ids": ("gemma-2-2b", "llama-3.2-3b", "qwen-2.5-3b"),
        "allowed_fallbacks": ("writing", "rag"),
        "hard_exclusions": ("coder", "ocr", "asr", "pii", "vision"),
        "keywords": (
            "riassumi", "riassunto", "riassunti", "summarize", "summary", "sintesi",
            "sintetizza", "contratti", "testi lunghi", "concetti chiave", "tl;dr",
        ),
        "system_prompt": "Riassumi il testo in modo chiaro, conciso e con punti elenco facili da leggere.",
    },
    "extraction": {
        "id": "extraction",
        "label": "Estrazione dati",
        "catalog_use": "pdf",
        "domain_isolated": False,
        "match_tokens": ("gliner", "nuextract", "extract", "spacy", "ner"),
        "path_tokens": ("gliner", "nuextract", "extract"),
        "preferred_families": ("qwen2.5", "phi3.5", "llama3.2", "gemma2"),
        "recommended_catalog_ids": ("qwen-2.5-3b", "phi-3.5-mini", "qwen-2.5-1.5b"),
        "allowed_fallbacks": ("summarize", "writing"),
        "hard_exclusions": ("coder", "ocr", "asr", "pii", "vision"),
        "keywords": (
            "estrai", "estrazione", "extract", "extraction", "tabelle", "tabella",
            "table", "cifre", "numeri", "date", "nomi", "dati utili", "json", "csv",
        ),
        "system_prompt": "Estrai cifre, date, nomi e tabelle principali dal testo in forma ordinata.",
    },
    "writing": {
        "id": "writing",
        "label": "Scrittura",
        "catalog_use": "testi",
        "domain_isolated": False,
        "match_tokens": ("instruct", "chat", "writing"),
        "path_tokens": (),
        "preferred_families": ("gemma2", "llama3.2", "smollm2", "qwen2.5", "phi3.5"),
        "recommended_catalog_ids": ("smollm2-1.7b", "gemma-2-2b", "llama-3.2-1b", "llama-3.2-3b"),
        "allowed_fallbacks": ("summarize",),
        "hard_exclusions": ("coder", "ocr", "asr", "pii", "vision"),
        "keywords": (
            "scrivi", "riscrivi", "migliora", "bozza", "bozze", "email", "mail",
            "lettera", "tono", "correggi", "brainstorming", "idee", "scaletta",
            "scalette", "write", "rewrite", "draft", "improve", "outline",
        ),
        "system_prompt": "Riscrivi o genera il testo in modo chiaro, naturale e ben strutturato.",
    },
    "system_helper": {
        "id": "system_helper",
        "label": "Assistente PC",
        "catalog_use": "domande",
        "domain_isolated": False,
        "match_tokens": ("system-helper", "pc-helper"),
        "path_tokens": (),
        "preferred_families": ("gemma2", "llama3.2", "qwen2.5", "smollm2", "phi3.5"),
        "recommended_catalog_ids": ("gemma-2-2b", "llama-3.2-3b", "smollm2-1.7b"),
        "allowed_fallbacks": ("writing", "summarize"),
        "hard_exclusions": ("coder", "ocr", "asr", "pii", "vision"),
        "keywords": (
            "ottimizza", "pc", "computer", "memoria", "ram", "disco", "velocità",
            "lento", "processi", "sistema", "optimize", "system", "speed", "memory",
            "personalizza", "app", "flussi", "workflow", "configura", "customize",
        ),
        "system_prompt": (
            "Dai consigli semplici, concreti e pratici adatti a utenti non tecnici. "
            "Non promettere azioni dirette sul disco, cancellazioni o modifiche automatiche al sistema."
        ),
    },
}

# Specialties checked first when classifying models so domain-isolated models
# (like qwen2.5-coder:1.5b) never slip into "general" or "writing".
_MODEL_CLASSIFICATION_ORDER: tuple[str, ...] = (
    "coder",
    "ocr",
    "vision",
    "asr",
    "pii",
    "translate",
    "extraction",
    "rag",
    "summarize",
    "system_helper",
)

# ---------- 2. Declarative Use-Case Registry (exact 14 Home cards) ----------
USE_CASE_REGISTRY: dict[str, dict[str, Any]] = {
    "summarize_pdf": {
        "id": "summarize_pdf",
        "title": "Riassumi PDF o contratti",
        "description": "Estrai concetti chiave da testi lunghi",
        "preferred_specialty": "summarize",
        "secondary_specialty": None,
        "needs_local_context": False,
        "system_prompt": "Riassumi il testo in modo chiaro, conciso e con punti elenco facili da leggere.",
    },
    "ask_files": {
        "id": "ask_files",
        "title": "Fai domande ai tuoi file",
        "description": "Parla con PDF e documenti locali",
        "preferred_specialty": "rag",
        "secondary_specialty": "summarize",
        "needs_local_context": False,
        "system_prompt": "Rispondi in modo chiaro e diretto basandoti esclusivamente sul testo fornito.",
    },
    "extract_data": {
        "id": "extract_data",
        "title": "Estrai dati e tabelle",
        "description": "Trova cifre, nomi e dati utili",
        "preferred_specialty": "extraction",
        "secondary_specialty": None,
        "needs_local_context": False,
        "system_prompt": "Estrai cifre, date, nomi e tabelle principali dal testo in forma ordinata.",
    },
    "rewrite_improve": {
        "id": "rewrite_improve",
        "title": "Riscrivi e migliora",
        "description": "Correggi, cambia tono o ottimizza bozze",
        "preferred_specialty": "writing",
        "secondary_specialty": None,
        "needs_local_context": False,
        "system_prompt": "Riscrivi il testo migliorandone chiarezza, tono e correttezza grammaticale.",
    },
    "translate_offline": {
        "id": "translate_offline",
        "title": "Traduci offline",
        "description": "Testi in qualsiasi lingua senza internet",
        "preferred_specialty": "translate",
        "secondary_specialty": None,
        "needs_local_context": False,
        "system_prompt": "Traduci fedelmente il testo nella lingua richiesta, mantenendo un tono naturale.",
    },
    "brainstorming": {
        "id": "brainstorming",
        "title": "Brainstorming e scalette",
        "description": "Genera idee, riassunti e strutture",
        "preferred_specialty": "writing",
        "secondary_specialty": "summarize",
        "needs_local_context": False,
        "system_prompt": "Proponi idee concrete, strutturate e una scaletta chiara e subito utilizzabile.",
    },
    "write_debug_code": {
        "id": "write_debug_code",
        "title": "Scrivi e debugga codice",
        "description": "Aiuto con script, errori e programmazione",
        "preferred_specialty": "coder",
        "secondary_specialty": None,
        "needs_local_context": False,
        "system_prompt": "Aiuta a scrivere o correggere codice con esempi puliti e spiegazioni brevi.",
    },
    "generate_queries": {
        "id": "generate_queries",
        "title": "Genera query e comandi",
        "description": "Comandi Windows, Mac, SQL o shell",
        "preferred_specialty": "coder",
        "secondary_specialty": None,
        "needs_local_context": False,
        "system_prompt": "Genera il comando o la query richiesta in modo corretto e spiegala in una riga.",
    },
    "transcribe_meetings": {
        "id": "transcribe_meetings",
        "title": "Sbobina riunioni e lezioni",
        "description": "Trascrivi audio e note vocali",
        "preferred_specialty": "asr",
        "secondary_specialty": None,
        "needs_local_context": False,
        "system_prompt": "Riordina e pulisci gli appunti della riunione evidenziando argomenti e decisioni.",
    },
    "create_minutes": {
        "id": "create_minutes",
        "title": "Crea verbali automatici",
        "description": "Sintetizza incontri e punti d'azione",
        "preferred_specialty": "asr",
        "secondary_specialty": "summarize",
        "needs_local_context": False,
        "system_prompt": "Crea un verbale ordinato con sintesi, decisioni prese e prossimi passi.",
    },
    "ocr_photo_text": {
        "id": "ocr_photo_text",
        "title": "Leggi testo da foto (OCR)",
        "description": "Estrai testo da foto e screenshot",
        "preferred_specialty": "ocr",
        "secondary_specialty": None,
        "needs_local_context": False,
        "system_prompt": "Aiuta a pulire, riordinare e correggere il testo estratto da foto o documenti.",
    },
    "describe_images": {
        "id": "describe_images",
        "title": "Descrivi o cataloga immagini",
        "description": "Riconosci oggetti e descrivi foto",
        "preferred_specialty": "vision",
        "secondary_specialty": None,
        "needs_local_context": False,
        "system_prompt": "Fornisci una descrizione chiara e ordinata utile per catalogare contenuti.",
    },
    "optimize_pc": {
        "id": "optimize_pc",
        "title": "Ottimizza il tuo PC",
        "description": "Consigli leggeri per memoria e velocità",
        "preferred_specialty": "system_helper",
        "secondary_specialty": None,
        "needs_local_context": True,
        "system_prompt": (
            "Dai consigli semplici e pratici per liberare memoria RAM e velocizzare il computer "
            "basandoti esclusivamente sui dati reali del PC forniti qui sotto. "
            "NON promettere mai azioni dirette sul disco, cancellazioni automatiche o modifiche al sistema."
        ),
    },
    "customize_apps": {
        "id": "customize_apps",
        "title": "Personalizza le tue app",
        "description": "Adatta strumenti e flussi al tuo lavoro",
        "preferred_specialty": "system_helper",
        "secondary_specialty": None,
        "needs_local_context": False,
        "system_prompt": "Suggerisci configurazioni semplici e flussi pratici adatti a utenti non tecnici.",
    },
}

_STANDALONE_EXTENSIONS = (".onnx", ".pdmodel", ".safetensors", ".pt", ".pth", ".mlmodel")


def get_specialty(specialty_id: str | None) -> dict[str, Any]:
    """Return a specialty entry, defaulting safely to 'writing'."""
    key = str(specialty_id or "").strip().lower()
    if key in SPECIALTY_REGISTRY:
        return SPECIALTY_REGISTRY[key]
    return SPECIALTY_REGISTRY["writing"]


def _classify_text_keywords(text: str) -> tuple[str, int]:
    low = text.lower()
    tokens = set(re.findall(r"[a-z0-9àèéìòù]+", low))
    best_id = "writing"
    best_score = 0
    for spec_id, spec in SPECIALTY_REGISTRY.items():
        score = 0
        for kw in spec.get("keywords") or ():
            kw_low = str(kw).lower()
            if " " in kw_low:
                if kw_low in low:
                    score += 3
            elif kw_low in tokens:
                score += 2
            elif len(kw_low) >= 5 and kw_low in low:
                score += 1
        if score > best_score:
            best_score = score
            best_id = spec_id
    return best_id, best_score


def resolve_use_case_spec(
    activity_id: str | None = None,
    *,
    title: str = "",
    description: str = "",
    prompt: str = "",
    preferred_specialty: str | None = None,
    secondary_specialty: str | None = None,
    needs_local_context: bool | None = None,
) -> dict[str, Any]:
    """Resolve any real or future Home use case into a normalized Task Spec."""
    act_id = str(activity_id or "").strip().lower()

    # 1. Registered real use case
    if act_id and act_id in USE_CASE_REGISTRY:
        entry = dict(USE_CASE_REGISTRY[act_id])
        entry["auto_resolved"] = False
        entry["fallback_classification"] = False
        entry["resolution_reason"] = "use_case_registry"
        return entry

    # 2. Future use case declaring preferred_specialty explicitly
    decl_spec = str(preferred_specialty or "").strip().lower()
    if decl_spec and decl_spec in SPECIALTY_REGISTRY:
        spec = SPECIALTY_REGISTRY[decl_spec]
        sec = str(secondary_specialty or "").strip().lower() or None
        if sec not in SPECIALTY_REGISTRY:
            sec = None
        return {
            "id": act_id or "custom_task",
            "title": title or act_id or "Attività personalizzata",
            "description": description,
            "preferred_specialty": decl_spec,
            "secondary_specialty": sec,
            "needs_local_context": bool(needs_local_context),
            "system_prompt": spec["system_prompt"],
            "auto_resolved": True,
            "fallback_classification": False,
            "resolution_reason": "declared_specialty",
        }

    # 3. Auto-resolution fallback via deterministic multilingual keyword classifier
    haystack = " ".join(part for part in (act_id.replace("_", " "), title, description, prompt) if part)
    inferred_spec, score = _classify_text_keywords(haystack)
    spec = SPECIALTY_REGISTRY[inferred_spec]
    return {
        "id": act_id or "free_prompt",
        "title": title or "Richiesta libera",
        "description": description,
        "preferred_specialty": inferred_spec,
        "secondary_specialty": None,
        "needs_local_context": bool(needs_local_context) if needs_local_context is not None else False,
        "system_prompt": spec["system_prompt"],
        "auto_resolved": True,
        "fallback_classification": True,
        "resolution_reason": "keyword_classifier" if score > 0 else "default_fallback",
    }


def classify_model(model: dict[str, Any]) -> dict[str, Any]:
    """Classify an installed model (Ollama, built-in GGUF, or standalone file)."""
    name = str(model.get("name") or "").lower()
    path = str(model.get("path") or "").replace("\\", "/").lower()
    fmt = str(model.get("format") or "").lower()
    runtime_id = str(model.get("runtime_id") or "").lower()

    is_standalone = any(path.endswith(ext) or fmt == ext.lstrip(".") for ext in _STANDALONE_EXTENSIONS)
    runnable_in_chat = runtime_id in ("ollama", "bonsai-builtin") and not is_standalone

    detected_specialty = "general"
    for spec_id in _MODEL_CLASSIFICATION_ORDER:
        spec = SPECIALTY_REGISTRY[spec_id]
        tokens = spec.get("match_tokens") or ()
        path_tokens = spec.get("path_tokens") or ()
        if any(tok in name for tok in tokens) or (path and any(pt in path for pt in path_tokens)):
            detected_specialty = spec_id
            break

    # Specific file extension hint for PaddleOCR .pdmodel
    if detected_specialty == "general" and (path.endswith(".pdmodel") or "pdmodel" in fmt):
        detected_specialty = "ocr"

    return {
        "specialty": detected_specialty,
        "is_specialist": detected_specialty != "general",
        "domain_isolated": bool(
            SPECIALTY_REGISTRY.get(detected_specialty, {}).get("domain_isolated", False)
        ),
        "runnable_in_chat": runnable_in_chat,
        "is_standalone": is_standalone,
    }


def _estimate_ram_gb(model: dict[str, Any], is_standalone: bool) -> float:
    disk_gb = float(model.get("disk_gb") or 0.0)
    if disk_gb <= 0:
        return 2.0
    if is_standalone:
        return round(max(0.5, disk_gb * 1.5), 2)
    return round(max(1.0, disk_gb * 1.25 + 0.5), 2)


def _extract_available_ram_gb(profile_dict: dict[str, Any] | None) -> float:
    mem = (profile_dict or {}).get("memory") or {}
    if mem.get("available_gb") is not None:
        return float(mem["available_gb"])
    total = float(mem.get("total_gb") or 0.0)
    used = float(mem.get("used_gb") or 0.0)
    if total > 0 and used >= 0:
        return max(0.0, total - used)
    return total


def select_specialist_model(
    use_case_spec: dict[str, Any],
    managed_models: list[dict[str, Any]],
    other_models: list[dict[str, Any]] | None = None,
    profile_dict: dict[str, Any] | None = None,
    *,
    allow_explicit_fallback: bool = False,
) -> dict[str, Any]:
    """Deterministically pick the best specialist model respecting hard exclusions and live RAM."""
    pref_id = str(use_case_spec.get("preferred_specialty") or "writing")
    spec = get_specialty(pref_id)
    hard_exclusions = set(spec.get("hard_exclusions") or ())
    allowed_fallbacks = set(spec.get("allowed_fallbacks") or ())
    preferred_families = tuple(spec.get("preferred_families") or ())

    available_ram = _extract_available_ram_gb(profile_dict)
    usable_ram = max(0.0, available_ram - OS_HEADROOM_GB)
    gpu = (profile_dict or {}).get("gpu") or {}
    dedicated_gpu = _is_dedicated_gpu(gpu)
    low_ram_critical = available_ram > 0 and available_ram < LOW_RAM_CRITICAL_GB

    all_candidates = list(managed_models or []) + list(other_models or [])
    direct_matches: list[tuple[tuple[int, float], dict[str, Any], dict[str, Any], str]] = []
    compatible_general: list[tuple[tuple[int, float], dict[str, Any], dict[str, Any], str]] = []
    standalone_specialists: list[dict[str, Any]] = []

    for m in all_candidates:
        cls = classify_model(m)
        m_spec = cls["specialty"]
        name_low = str(m.get("name") or "").lower()
        disk_gb = float(m.get("disk_gb") or 0.0)
        est_ram = _estimate_ram_gb(m, cls["is_standalone"])

        # Hard exclusion: never let coder/ocr/asr/pii/vision leak into another domain
        if m_spec != pref_id and (m_spec in hard_exclusions or cls["domain_isolated"]):
            continue

        # Record matching standalone specialists (e.g. PaddleOCR .pdmodel/.onnx)
        if m_spec == pref_id and not cls["runnable_in_chat"]:
            standalone_specialists.append(
                {
                    "name": str(m.get("name") or ""),
                    "runtime_id": str(m.get("runtime_id") or "standalone"),
                    "runtime_label": str(m.get("runtime_label") or "Locale"),
                    "path": str(m.get("path") or ""),
                    "format": str(m.get("format") or ""),
                    "disk_gb": float(m.get("disk_gb") or 0.0),
                    "specialty": m_spec,
                    "specialty_label": spec["label"],
                    "is_standalone": True,
                    "can_run_directly": pref_id in ("ocr", "asr"),
                    "engine_running": True,
                    "loaded_in_ram": False,
                    "is_specialist": True,
                    "is_fallback": False,
                    "reason": f"Specialista locale pronto per {spec['label']}",
                }
            )
            continue

        if not cls["runnable_in_chat"]:
            continue

        score = 0
        if m.get("loaded_in_ram"):
            score += 35
        if dedicated_gpu:
            score += 10
        if usable_ram > 0 and est_ram <= usable_ram:
            score += 40
        elif available_ram > 0:
            score -= 50

        # Prefer compact models when RAM is tight or CPU-only
        if not dedicated_gpu and disk_gb <= 3.0:
            score += 15
        elif not dedicated_gpu and disk_gb > 6.0:
            score -= 25

        if m_spec == pref_id:
            score += 100
            reason = f"Specialista per {spec['label']} • adatto a {available_ram:.1f} GB di RAM libera"
            direct_matches.append(((score, -disk_gb), m, cls, reason))
        elif not spec.get("domain_isolated"):
            if m_spec in allowed_fallbacks:
                score += 45
                fb_label = get_specialty(m_spec)["label"]
                reason = f"Compatibile ({fb_label}) • adatto a {available_ram:.1f} GB di RAM libera"
                compatible_general.append(((score, -disk_gb), m, cls, reason))
            elif m_spec == "general":
                fam_bonus = 25 if any(fam in name_low for fam in preferred_families) else 10
                score += fam_bonus
                reason = f"Adatto a {spec['label']} • {available_ram:.1f} GB di RAM libera"
                compatible_general.append(((score, -disk_gb), m, cls, reason))

    direct_matches.sort(key=lambda item: item[0], reverse=True)
    compatible_general.sort(key=lambda item: item[0], reverse=True)

    def _pack_model(m: dict[str, Any], cls: dict[str, Any], reason: str, *, is_fallback: bool = False) -> dict[str, Any]:
        return {
            "name": str(m.get("name") or ""),
            "runtime_id": str(m.get("runtime_id") or "ollama"),
            "runtime_label": str(m.get("runtime_label") or m.get("runtime_id") or "Ollama"),
            "loaded_in_ram": bool(m.get("loaded_in_ram")),
            "engine_running": bool(m.get("engine_running")),
            "disk_gb": float(m.get("disk_gb") or 0.0),
            "specialty": cls["specialty"],
            "specialty_label": (
                spec["label"]
                if cls["specialty"] == pref_id
                else ("Generale" if cls["specialty"] == "general" else get_specialty(cls["specialty"])["label"])
            ),
            "is_specialist": cls["is_specialist"],
            "is_fallback": is_fallback,
            "reason": reason,
        }

    base_result: dict[str, Any] = {
        "specialty": pref_id,
        "specialty_label": spec["label"],
        "secondary_specialty": use_case_spec.get("secondary_specialty"),
        "available_ram_gb": round(available_ram, 2),
        "usable_ram_gb": round(usable_ram, 2),
        "dedicated_gpu": dedicated_gpu,
        "low_ram_critical": low_ram_critical,
        "catalog_filter": {
            "specialty": pref_id,
            "use": spec["catalog_use"],
            "compat": "recommended",
        },
        "recommended_catalog_ids": list(spec.get("recommended_catalog_ids") or ()),
        "standalone_specialists": standalone_specialists,
    }

    # 1. Exact runnable specialist wins
    if direct_matches:
        _sc, m, cls, reason = direct_matches[0]
        return {
            **base_result,
            "selected": _pack_model(m, cls, reason, is_fallback=False),
            "specialist_missing": False,
            "missing_message": "",
            "explicit_fallback_candidates": [],
        }

    # 2. Domain-isolated specialty (ocr, vision, asr, pii, coder) missing a runnable chat model:
    #    if a standalone local specialist (e.g. PP-OCRv6 ONNX / Faster-Whisper) is present,
    #    surface it directly as runnable instead of sending the user to Catalog!
    if spec.get("domain_isolated"):
        if standalone_specialists:
            top_local = standalone_specialists[0]
            if top_local.get("can_run_directly"):
                return {
                    **base_result,
                    "selected": top_local,
                    "specialist_missing": False,
                    "missing_message": "",
                    "explicit_fallback_candidates": [],
                }
            msg = (
                f"Modello consigliato per questa attività: {top_local['name']} "
                "(già sul tuo PC)."
            )
        else:
            msg = f"Per questo compito rende molto meglio uno specialista dedicato ({spec['label']})."
        return {
            **base_result,
            "selected": None,
            "specialist_missing": True,
            "missing_message": msg,
            "explicit_fallback_candidates": [],
        }

    # 3. Non-isolated specialty: use compatible compact model when available
    if compatible_general:
        _sc, m, cls, reason = compatible_general[0]
        return {
            **base_result,
            "selected": _pack_model(m, cls, reason, is_fallback=False),
            "specialist_missing": False,
            "missing_message": "",
            "explicit_fallback_candidates": [],
        }

    # 4. Nothing compatible installed (e.g., only a hard-excluded coder model is on disk!)
    fallback_candidates = []
    if allow_explicit_fallback:
        # Never bypass hard domain isolation automatically; keep list empty for safety.
        fallback_candidates = []
    return {
        **base_result,
        "selected": None,
        "specialist_missing": True,
        "missing_message": f"Per questo compito rende molto meglio uno specialista dedicato ({spec['label']}).",
        "explicit_fallback_candidates": fallback_candidates,
    }


def collect_local_system_context(
    profile_dict: dict[str, Any] | None = None,
    status_snapshot: dict[str, Any] | None = None,
    *,
    top_n: int = 5,
) -> dict[str, Any]:
    """Collect deterministic local PC metrics via psutil for `optimize_pc`."""
    mem = (profile_dict or {}).get("memory") or {}
    disk = (profile_dict or {}).get("disk") or {}
    cpu = (profile_dict or {}).get("cpu") or {}
    gpu = (profile_dict or {}).get("gpu") or {}

    try:
        vm = psutil.virtual_memory()
        ram_total_gb = round(vm.total / (1024 ** 3), 1)
        ram_used_gb = round(vm.used / (1024 ** 3), 1)
        ram_free_gb = round(vm.available / (1024 ** 3), 1)
        ram_percent = round(vm.percent, 1)
    except Exception:
        ram_total_gb = float(mem.get("total_gb") or 0.0)
        ram_used_gb = float(mem.get("used_gb") or 0.0)
        ram_free_gb = float(mem.get("available_gb") or 0.0)
        ram_percent = round((ram_used_gb / ram_total_gb) * 100.0, 1) if ram_total_gb > 0 else 0.0

    disk_free_gb = float(disk.get("free_gb") or 0.0)
    if disk_free_gb <= 0:
        try:
            du = psutil.disk_usage("/")
            disk_free_gb = round(du.free / (1024 ** 3), 1)
        except Exception:
            disk_free_gb = 0.0

    top_processes: list[dict[str, Any]] = []
    try:
        procs: list[tuple[int, str]] = []
        for proc in psutil.process_iter(["name", "memory_info"]):
            try:
                info = proc.info
                rss = info["memory_info"].rss if info.get("memory_info") else 0
                name = str(info.get("name") or "").strip()
                if name and rss > 0:
                    procs.append((int(rss), name))
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
        procs.sort(key=lambda x: x[0], reverse=True)
        for rss, name in procs[:top_n]:
            top_processes.append({"name": name, "ram_mb": round(rss / (1024 ** 2), 1)})
    except Exception:
        pass

    running_engines: list[str] = []
    loaded_models: list[str] = []
    if status_snapshot:
        for svc in status_snapshot.get("services") or []:
            if svc.get("running"):
                running_engines.append(str(svc.get("label") or svc.get("id") or ""))
        for lm in status_snapshot.get("loaded_models") or []:
            nm = str(lm.get("name") or "")
            if nm:
                loaded_models.append(nm)

    cpu_label = str(cpu.get("model") or cpu.get("name") or "CPU")
    gpu_name = str(gpu.get("name") or "Solo CPU")
    gpu_kind = "dedicata" if _is_dedicated_gpu(gpu) else "integrata/CPU"

    lines = [
        "DATI REALI DEL PC (misurati localmente da BonsAI):",
        f"- RAM: {ram_used_gb:.1f} GB usati / {ram_total_gb:.1f} GB totali ({ram_free_gb:.1f} GB liberi, {ram_percent:.0f}% occupata)",
        f"- Spazio libero su disco: {disk_free_gb:.1f} GB",
        f"- CPU: {cpu_label} | GPU: {gpu_name} ({gpu_kind})",
        f"- Motori AI attivi: {', '.join(running_engines) if running_engines else 'nessuno'}",
        f"- Modelli AI in RAM: {', '.join(loaded_models) if loaded_models else 'nessuno'}",
    ]
    if top_processes:
        proc_str = ", ".join(f"{p['name']} ({p['ram_mb']:.0f} MB)" for p in top_processes)
        lines.append(f"- Processi con più RAM: {proc_str}")
    lines.append(
        "VINCOLO: Basati SOLO su questi dati. NON promettere azioni dirette sul disco, "
        "cancellazioni automatiche o modifiche al sistema operativo."
    )

    return {
        "ram_total_gb": ram_total_gb,
        "ram_used_gb": ram_used_gb,
        "ram_free_gb": ram_free_gb,
        "ram_percent": ram_percent,
        "disk_free_gb": disk_free_gb,
        "cpu_label": cpu_label,
        "gpu_name": gpu_name,
        "running_engines": running_engines,
        "loaded_models": loaded_models,
        "top_processes": top_processes,
        "prompt_block": "\n".join(lines),
    }
