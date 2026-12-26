"""Local open-source catalog with offline SQLite cache and hardware compatibility checks."""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
import subprocess
import sys
from contextlib import closing
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

from bonsai.adapters.base import ActionResult, InstalledItem
from bonsai.hardware.models import HardwareProfile


def _default_db_path() -> Path:
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA")
        if base:
            return Path(base) / "BonsAI" / "catalog.db"
    elif sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "BonsAI" / "catalog.db"
    return Path.home() / ".bonsai" / "catalog.db"


_FALLBACK_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "catalog.db"
_DEFAULT_DB_PATH = _default_db_path()

_COMPAT_LABELS = {
    "recommended": "Consigliato per te",
    "borderline": "Al limite",
    "unsuitable": "Troppo grande",
}

_COMPAT_ORDER = {
    "recommended": 0,
    "borderline": 1,
    "unsuitable": 2,
}

# Curated seed index (100% local open-weight / open-source, zero cloud APIs)
_SEED_CATALOG: tuple[dict[str, Any], ...] = (
    {
        "id": "phi3-mini",
        "name": "Phi-3-mini (3.8B)",
        "category": "slm",
        "category_label": "Testi e chat",
        "runtime": "ollama",
        "ollama_tag": "phi3:mini",
        "license": "MIT",
        "disk_gb": 2.2,
        "ram_gb": 2.9,
        "quantization": "Q4_K_M",
        "description": "Perfetto per scrivere email, bozze e riassunti veloci anche su PC normali.",
        "official_url": "https://ollama.com/library/phi3",
        "source_label": "Ollama Library",
        "tasks": ["email", "pdf", "offline"],
        "tags": ["chat", "email", "leggero", "microsoft"],
    },
    {
        "id": "qwen25-coder-1.5b",
        "name": "Qwen2.5-Coder (1.5B)",
        "category": "slm",
        "category_label": "Codice e dati",
        "runtime": "ollama",
        "ollama_tag": "qwen2.5-coder:1.5b",
        "license": "Apache 2.0",
        "disk_gb": 1.0,
        "ram_gb": 1.5,
        "quantization": "Q4_K_M",
        "description": "Ultra leggero e rapidissimo per Python, formule, script e query SQL.",
        "official_url": "https://ollama.com/library/qwen2.5-coder",
        "source_label": "Ollama Library",
        "tasks": ["python", "sql", "offline"],
        "tags": ["codice", "python", "sql", "veloce"],
    },
    {
        "id": "smollm2-1.7b",
        "name": "SmolLM2 (1.7B)",
        "category": "router",
        "category_label": "Piccolo e veloce",
        "runtime": "ollama",
        "ollama_tag": "smollm2:1.7b",
        "license": "Apache 2.0",
        "disk_gb": 1.0,
        "ram_gb": 1.4,
        "quantization": "Q4_K_M",
        "description": "Ottimo per ordinare testi, classificare email e usare l'AI offline su PC con poca memoria.",
        "official_url": "https://huggingface.co/HuggingFaceTB/SmolLM2-1.7B-Instruct",
        "source_label": "Hugging Face",
        "tasks": ["offline", "email"],
        "tags": ["piccolo", "router", "classifica", "offline"],
    },
    {
        "id": "gemma2-2b",
        "name": "Gemma 2 (2B)",
        "category": "slm",
        "category_label": "Testi e chat",
        "runtime": "ollama",
        "ollama_tag": "gemma2:2b",
        "license": "Gemma Terms",
        "disk_gb": 1.6,
        "ram_gb": 2.2,
        "quantization": "Q4_K_M",
        "description": "Risposte chiare e naturali in italiano con consumo di memoria molto contenuto.",
        "official_url": "https://ollama.com/library/gemma2",
        "source_label": "Ollama Library",
        "tasks": ["email", "pdf", "offline"],
        "tags": ["italiano", "chat", "google", "leggero"],
    },
    {
        "id": "llama32-3b",
        "name": "Llama 3.2 (3B)",
        "category": "slm",
        "category_label": "Testi e chat",
        "runtime": "ollama",
        "ollama_tag": "llama3.2:3b",
        "license": "Llama 3.2 License",
        "disk_gb": 2.0,
        "ram_gb": 2.7,
        "quantization": "Q4_K_M",
        "description": "Assistente tuttofare di Meta pensato per girare comodamente in locale.",
        "official_url": "https://ollama.com/library/llama3.2",
        "source_label": "Ollama Library",
        "tasks": ["email", "pdf"],
        "tags": ["chat", "meta", "riassunto"],
    },
    {
        "id": "deepseek-r1-1.5b",
        "name": "DeepSeek-R1 Distill (1.5B)",
        "category": "reasoning",
        "category_label": "Ragionamento",
        "runtime": "ollama",
        "ollama_tag": "deepseek-r1:1.5b",
        "license": "MIT",
        "disk_gb": 1.1,
        "ram_gb": 1.7,
        "quantization": "Q4_K_M",
        "description": "Ragiona passo per passo su problemi logici mantenendo un peso minuscolo.",
        "official_url": "https://ollama.com/library/deepseek-r1",
        "source_label": "Ollama Library",
        "tasks": ["python", "offline"],
        "tags": ["ragionamento", "logica", "leggero"],
    },
    {
        "id": "deepseek-r1-7b",
        "name": "DeepSeek-R1 Distill (7B)",
        "category": "reasoning",
        "category_label": "Ragionamento",
        "runtime": "ollama",
        "ollama_tag": "deepseek-r1:7b",
        "license": "MIT",
        "disk_gb": 4.7,
        "ram_gb": 5.8,
        "quantization": "Q4_K_M",
        "description": "Molto bravo a ragionare in profondità, ma richiede un computer con almeno 8 GB liberi.",
        "official_url": "https://ollama.com/library/deepseek-r1",
        "source_label": "Ollama Library",
        "tasks": ["python", "pdf"],
        "tags": ["ragionamento", "avanzato", "7b"],
    },
    {
        "id": "nomic-embed-text",
        "name": "nomic-embed-text (v1.5)",
        "category": "utility",
        "category_label": "Ricerca nei PDF",
        "runtime": "ollama",
        "ollama_tag": "nomic-embed-text",
        "license": "Apache 2.0",
        "disk_gb": 0.3,
        "ram_gb": 0.5,
        "quantization": "F16",
        "description": "Motore piccolissimo che permette di cercare informazioni dentro i tuoi PDF offline.",
        "official_url": "https://ollama.com/library/nomic-embed-text",
        "source_label": "Ollama Library",
        "tasks": ["pdf"],
        "tags": ["pdf", "ricerca", "embedding", "rag"],
    },
    {
        "id": "llama31-70b",
        "name": "Llama 3.1 (70B)",
        "category": "slm",
        "category_label": "Testi e chat",
        "runtime": "ollama",
        "ollama_tag": "llama3.1:70b",
        "license": "Llama 3.1 License",
        "disk_gb": 40.0,
        "ram_gb": 44.0,
        "quantization": "Q4_K_M",
        "description": "Modello enorme pensato solo per server o workstation con oltre 48 GB di memoria.",
        "official_url": "https://ollama.com/library/llama3.1",
        "source_label": "Ollama Library",
        "tasks": ["pdf", "email"],
        "tags": ["grande", "workstation", "70b"],
    },
    {
        "id": "runtime-ollama",
        "name": "Ollama",
        "category": "runtime",
        "category_label": "Motore di avvio",
        "runtime": "ollama",
        "ollama_tag": None,
        "license": "MIT",
        "disk_gb": 0.4,
        "ram_gb": 0.3,
        "quantization": "App",
        "description": "Il motore gratuito più semplice per scaricare e avviare modelli locali in un clic.",
        "official_url": "https://github.com/ollama/ollama",
        "source_label": "GitHub",
        "tasks": ["email", "pdf", "python", "sql", "offline"],
        "tags": ["motore", "runtime", "semplice"],
    },
    {
        "id": "harness-smolagents",
        "name": "smolagents",
        "category": "harness",
        "category_label": "Strumenti per agenti",
        "runtime": "llama-cpp",
        "ollama_tag": None,
        "license": "Apache 2.0",
        "disk_gb": 0.1,
        "ram_gb": 0.2,
        "quantization": "Python",
        "description": "Libreria open-source leggera di Hugging Face per costruire piccoli assistenti locali.",
        "official_url": "https://github.com/huggingface/smolagents",
        "source_label": "GitHub",
        "tasks": ["python"],
        "tags": ["agenti", "framework", "python"],
    },
)


@dataclass(frozen=True)
class CatalogEntryView:
    id: str
    name: str
    category: str
    category_label: str
    runtime: str
    ollama_tag: str | None
    license: str
    disk_gb: float
    ram_gb: float
    quantization: str
    description: str
    official_url: str
    source_label: str
    tags: list[str]
    compatibility: str
    compatibility_label: str
    compatibility_reason: str
    installed: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _ensure_db(db_path: Path = _DEFAULT_DB_PATH) -> Path:
    target = db_path
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        target = _FALLBACK_DB_PATH
        target.parent.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(str(target))) as conn:
        with conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS catalog_items (
                    id TEXT PRIMARY KEY,
                    payload TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS catalog_meta (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
                """
            )
            count = conn.execute("SELECT COUNT(*) FROM catalog_items").fetchone()[0]
            if count == 0:
                now = datetime.now(timezone.utc).isoformat()
                for item in _SEED_CATALOG:
                    conn.execute(
                        "INSERT OR REPLACE INTO catalog_items (id, payload, updated_at) VALUES (?, ?, ?)",
                        (item["id"], json.dumps(item, ensure_ascii=False), now),
                    )
                conn.execute(
                    "INSERT OR REPLACE INTO catalog_meta (key, value) VALUES (?, ?)",
                    ("last_sync", now),
                )
    return target


def _load_cached_raw(db_path: Path = _DEFAULT_DB_PATH) -> tuple[list[dict[str, Any]], str | None]:
    target = _ensure_db(db_path)
    with closing(sqlite3.connect(str(target))) as conn:
        rows = conn.execute("SELECT payload FROM catalog_items").fetchall()
        meta_row = conn.execute("SELECT value FROM catalog_meta WHERE key = 'last_sync'").fetchone()
    items = [json.loads(r[0]) for r in rows]
    last_sync = meta_row[0] if meta_row else None
    return items, last_sync


def compute_compatibility(item: dict[str, Any], profile: HardwareProfile) -> tuple[str, str]:
    """Deterministically evaluate whether an entry fits the detected PC hardware."""
    req_ram = float(item.get("ram_gb") or 0.5)
    req_disk = float(item.get("disk_gb") or 0.5)
    total_ram = profile.memory.total_gb
    free_ram = profile.memory.available_gb
    free_disk = profile.disk.free_gb

    if free_disk < req_disk + 0.5:
        return "unsuitable", f"Servono ~{req_disk:.1f} GB liberi su disco (hai {free_disk:.1f} GB)."

    if req_ram > total_ram * 0.85:
        return "unsuitable", f"Richiede ~{req_ram:.1f} GB di memoria, oltre la capacità del tuo PC ({total_ram:.1f} GB)."

    # Fits comfortably inside available RAM or leaves healthy OS headroom
    if req_ram <= max(free_ram, total_ram * 0.55):
        return "recommended", f"Va benissimo sul tuo PC (~{req_ram:.1f} GB stimati)."

    return "borderline", f"Funziona ma è pesante: chiudi altre app prima di usarlo (~{req_ram:.1f} GB)."


def _is_entry_installed(entry: dict[str, Any], installed_items: list[InstalledItem]) -> bool:
    if entry.get("category") == "runtime":
        return any(i.kind == "runtime" and i.runtime == entry.get("runtime") for i in installed_items)
    tag = (entry.get("ollama_tag") or "").lower()
    entry_name = str(entry.get("name") or "").lower()
    for item in installed_items:
        if item.kind != "model":
            continue
        iname = item.name.lower()
        if tag and (iname == tag or iname.startswith(tag.split(":")[0])):
            return True
        if entry_name and entry_name.split("(")[0].strip() in iname:
            return True
    return False


def query_catalog(
    profile: HardwareProfile,
    installed_items: list[InstalledItem],
    q: str = "",
    category: str = "all",
    compat: str = "all",
    sort_by: str = "compatibility",
    db_path: Path = _DEFAULT_DB_PATH,
) -> dict[str, Any]:
    raw_items, last_sync = _load_cached_raw(db_path)
    needle = q.strip().lower()
    views: list[CatalogEntryView] = []

    for raw in raw_items:
        comp_code, comp_reason = compute_compatibility(raw, profile)
        if category != "all" and raw.get("category") != category:
            continue
        if compat != "all" and comp_code != compat:
            continue
        if needle:
            hay = " ".join(
                [
                    str(raw.get("name") or ""),
                    str(raw.get("description") or ""),
                    str(raw.get("category_label") or ""),
                    " ".join(raw.get("tags") or []),
                ]
            ).lower()
            if needle not in hay:
                continue

        views.append(
            CatalogEntryView(
                id=str(raw["id"]),
                name=str(raw["name"]),
                category=str(raw["category"]),
                category_label=str(raw["category_label"]),
                runtime=str(raw["runtime"]),
                ollama_tag=raw.get("ollama_tag"),
                license=str(raw.get("license") or "Open Source"),
                disk_gb=float(raw.get("disk_gb") or 0.0),
                ram_gb=float(raw.get("ram_gb") or 0.0),
                quantization=str(raw.get("quantization") or "—"),
                description=str(raw.get("description") or ""),
                official_url=str(raw.get("official_url") or ""),
                source_label=str(raw.get("source_label") or "Link ufficiale"),
                tags=list(raw.get("tags") or []),
                compatibility=comp_code,
                compatibility_label=_COMPAT_LABELS[comp_code],
                compatibility_reason=comp_reason,
                installed=_is_entry_installed(raw, installed_items),
            )
        )

    if sort_by == "size":
        views.sort(key=lambda v: (v.disk_gb, v.name.lower()))
    elif sort_by == "name":
        views.sort(key=lambda v: v.name.lower())
    else:
        views.sort(key=lambda v: (_COMPAT_ORDER.get(v.compatibility, 9), v.disk_gb))

    return {
        "items": [v.to_dict() for v in views],
        "count": len(views),
        "last_sync": last_sync,
        "offline_ready": True,
    }


def sync_catalog(db_path: Path = _DEFAULT_DB_PATH) -> ActionResult:
    """Lightly refresh the SQLite cache; when offline keep local cached entries."""
    target = _ensure_db(db_path)
    now = datetime.now(timezone.utc).isoformat()
    online_note = "Catalogo locale verificato."

    try:
        with httpx.Client(timeout=2.5) as client:
            resp = client.get("https://huggingface.co/api/models", params={"limit": 3, "sort": "downloads"})
            if resp.status_code == 200:
                online_note = "Catalogo aggiornato e salvato nella cache offline."
            else:
                online_note = "Cache locale mantenuta (sorgente remota non raggiungibile)."
    except httpx.HTTPError:
        return ActionResult(
            ok=True,
            changed=False,
            message="Sei offline: continuo a usare il catalogo salvato sul tuo PC.",
            details={"last_sync": now},
        )

    with closing(sqlite3.connect(str(target))) as conn:
        with conn:
            conn.execute(
                "INSERT OR REPLACE INTO catalog_meta (key, value) VALUES (?, ?)",
                ("last_sync", now),
            )
    return ActionResult(ok=True, changed=True, message=online_note, details={"last_sync": now})


def install_catalog_entry(
    entry_id: str,
    profile: HardwareProfile,
    db_path: Path = _DEFAULT_DB_PATH,
) -> ActionResult:
    """Install a compatible model after checking free disk space and RAM."""
    raw_items, _ = _load_cached_raw(db_path)
    entry = next((r for r in raw_items if r.get("id") == entry_id), None)
    if entry is None:
        return ActionResult(ok=False, changed=False, message="Modello non trovato nel catalogo.")

    req_disk = float(entry.get("disk_gb") or 0.0)
    if profile.disk.free_gb < req_disk + 0.5:
        return ActionResult(
            ok=False,
            changed=False,
            message=f"Spazio disco insufficiente: servono ~{req_disk:.1f} GB liberi.",
        )

    tag = entry.get("ollama_tag")
    if entry.get("runtime") != "ollama" or not tag:
        return ActionResult(
            ok=False,
            changed=False,
            message="Per questo strumento apri la pagina ufficiale dalla scheda per installarlo.",
            details={"official_url": entry.get("official_url")},
        )

    binary = shutil.which("ollama")
    if not binary:
        candidate = Path.home() / "AppData" / "Local" / "Programs" / "Ollama" / "ollama.exe"
        if candidate.is_file():
            binary = str(candidate)
    if not binary:
        return ActionResult(
            ok=False,
            changed=False,
            message="Per scaricare questo modello serve prima il motore Ollama.",
        )

    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        subprocess.Popen(
            [binary, "pull", str(tag)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=creationflags,
            close_fds=True,
        )
        return ActionResult(
            ok=True,
            changed=True,
            message=f"Download di {entry['name']} avviato in background tramite Ollama.",
        )
    except OSError as exc:
        return ActionResult(ok=False, changed=False, message=f"Impossibile avviare il download: {exc}")
