"""Safe model inventory, origin ownership checks, and management helpers for My Models.

Enforces the binding safety rule: models residing inside another application's
data directory or shared runtime cache cannot be deleted individually from BonsAI.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Any
from urllib.parse import quote

from bonsai.adapters import get_adapter
from bonsai.detection.detector import get_my_pc_snapshot
from bonsai.hardware import get_status_snapshot
from bonsai.settings import load_settings


_USER_STANDALONE_ROOT_NAMES: tuple[str, ...] = (
    "/models/",
    "/downloads/",
    "/documents/ai/",
)

_KNOWN_APP_MARKERS: tuple[tuple[str, str, str], ...] = (
    ("paddleocr", "PaddleOCR", "https://github.com/PaddlePaddle/PaddleOCR"),
    ("paddlex", "PaddleX / PaddleOCR", "https://github.com/PaddlePaddle/PaddleX"),
    ("rizzo", "Rizzo PII", ""),
    (".cache/huggingface", "Hugging Face Cache (app esterna)", "https://huggingface.co/models"),
    ("appdata/local/programs/", "Applicazione desktop", ""),
    ("appdata/roaming/", "Applicazione desktop", ""),
    ("/library/application support/", "Applicazione desktop", ""),
    ("/.local/share/", "Applicazione locale", ""),
)


def _ollama_repo_url(model_name: str) -> str:
    base = model_name.split(":", 1)[0].strip()
    if not base or "/" in base:
        return "https://ollama.com/library"
    return f"https://ollama.com/library/{quote(base)}"


def _infer_repo_url(model: dict[str, Any]) -> str:
    runtime_id = str(model.get("runtime_id") or "").lower()
    name = str(model.get("name") or "")
    path_low = str(model.get("path") or "").replace("\\", "/").lower()
    if runtime_id == "ollama":
        return _ollama_repo_url(name)
    if runtime_id == "lm-studio":
        return "https://lmstudio.ai/models"
    for marker, _app, url in _KNOWN_APP_MARKERS:
        if marker in path_low and url:
            return url
    return ""


def classify_model_ownership(path_str: str, custom_dirs: list[str]) -> tuple[bool, str]:
    """Return (belongs_to_app, owner_app_name) for a standalone model path.

    Files inside another app's folder or shared cache are locked against
    single-file deletion so BonsAI never breaks third-party applications.
    """
    norm = str(path_str or "").replace("\\", "/").lower()
    if not norm:
        return False, ""

    # User-added custom folders or ~/Models / ~/Downloads / ~/Documents/AI
    for raw in custom_dirs:
        clean = str(raw or "").replace("\\", "/").strip().rstrip("/").lower()
        if clean and norm.startswith(clean + "/"):
            return False, ""

    for marker, app_name, _url in _KNOWN_APP_MARKERS:
        if marker in norm:
            # Extract a friendlier subfolder name when inside AppData / .local/share
            if "appdata/local/programs/" in norm:
                sub = norm.split("appdata/local/programs/", 1)[1].split("/", 1)[0]
                return True, sub.title() if sub else app_name
            if "appdata/roaming/" in norm:
                sub = norm.split("appdata/roaming/", 1)[1].split("/", 1)[0]
                return True, sub.title() if sub else app_name
            if "/.local/share/" in norm:
                sub = norm.split("/.local/share/", 1)[1].split("/", 1)[0]
                return True, sub.title() if sub else app_name
            return True, app_name

    # Check generic %LOCALAPPDATA%\<AppName>\... (not BonsAI's own data dir)
    if "appdata/local/" in norm and "/appdata/local/bonsai" not in norm:
        sub = norm.split("appdata/local/", 1)[1].split("/", 1)[0]
        if sub and sub not in {"temp", "tmp"}:
            return True, sub.title()

    if any(seg in norm for seg in _USER_STANDALONE_ROOT_NAMES):
        return False, ""

    return False, ""


def _locked_message(owner_name: str) -> str:
    return (
        f"Questo modello fa parte di un'altra applicazione ({owner_name}). "
        "Per sicurezza non può essere disinstallato da solo: rimuoverlo farebbe smettere "
        "di funzionare quell'app. Per rimuoverlo, disinstalla prima l'applicazione che lo usa."
    )


def get_my_models_payload(force_scan: bool = False) -> dict[str, Any]:
    """Return structured, safe inventory for the My Models UI."""
    snap = get_my_pc_snapshot(force_scan=force_scan)
    settings = load_settings()
    custom_dirs: list[str] = list(settings.get("custom_scan_dirs") or [])

    # Live RAM status from monitor
    loaded_map: dict[tuple[str, str], float] = {}
    running_services: set[str] = set()
    try:
        status_snap = get_status_snapshot().to_dict()
        for lm in status_snap.get("loaded_models") or []:
            rt = str(lm.get("runtime") or "").strip().lower()
            nm = str(lm.get("name") or "").strip().lower()
            size_gb = float(lm.get("size_gb") or 0.0)
            if rt and nm:
                loaded_map[(rt, nm)] = size_gb
        for svc in status_snap.get("services") or []:
            if svc.get("running") and svc.get("id"):
                running_services.add(str(svc.get("id")).strip().lower())
    except Exception:
        pass

    # 1. Runtime-managed models (visible even when engine is stopped)
    managed_models: list[dict[str, Any]] = []
    counts_by_runtime: dict[str, int] = {}
    for m in snap.get("runtime_models") or []:
        rt_id = str(m.get("runtime_id") or "").strip().lower()
        name = str(m.get("name") or "").strip()
        counts_by_runtime[rt_id] = counts_by_runtime.get(rt_id, 0) + 1
        ram_gb = loaded_map.get((rt_id, name.lower()), 0.0)
        is_loaded = (rt_id, name.lower()) in loaded_map
        is_engine_on = rt_id in running_services
        if is_loaded:
            status_label = f"Attivo in RAM ({ram_gb:.1f} GB)" if ram_gb > 0 else "Attivo in RAM"
        elif is_engine_on:
            status_label = "Fermo"
        else:
            status_label = "Pronto — motore spento"

        managed_models.append(
            {
                "id": str(m.get("id") or f"{rt_id}:{name}"),
                "name": name,
                "runtime_id": rt_id,
                "runtime_label": str(m.get("runtime_label") or rt_id),
                "disk_gb": float(m.get("disk_gb") or 0.0),
                "format": str(m.get("format") or ""),
                "path": str(m.get("path") or ""),
                "folder": str(m.get("folder") or ""),
                "loaded_in_ram": is_loaded,
                "ram_gb": ram_gb,
                "engine_running": is_engine_on,
                "status_label": status_label,
                "repo_url": _infer_repo_url(m),
                "can_unload": is_loaded and rt_id == "ollama",
                "can_uninstall": rt_id == "ollama",
            }
        )

    # 2. Standalone / third-party app models ("Altri modelli sul PC")
    other_models: list[dict[str, Any]] = []
    for m in snap.get("orphan_models") or []:
        path_str = str(m.get("path") or "")
        belongs_to_app, owner_name = classify_model_ownership(path_str, custom_dirs)
        folder = str(m.get("folder") or "")
        origin_label = owner_name if belongs_to_app else (Path(folder).name or "Cartella locale")
        other_models.append(
            {
                "id": str(m.get("id") or path_str),
                "name": str(m.get("name") or ""),
                "file_name": str(m.get("file_name") or ""),
                "estimated_type": str(m.get("estimated_type") or "Modello locale"),
                "format": str(m.get("format") or ""),
                "disk_gb": float(m.get("disk_gb") or 0.0),
                "folder": folder,
                "path": path_str,
                "origin_label": origin_label,
                "belongs_to_app": belongs_to_app,
                "owner_app_name": owner_name,
                "lock_reason": _locked_message(owner_name) if belongs_to_app else "",
                "can_uninstall": not belongs_to_app,
                "repo_url": _infer_repo_url(m),
            }
        )

    # 3. Installed engines quick control (compact)
    engines: list[dict[str, Any]] = []
    builtin = snap.get("builtin_engine") or {}
    engines.append(
        {
            "id": "bonsai-builtin",
            "name": str(builtin.get("name") or "Motore BonsAI (integrato)"),
            "running": False,
            "ready": bool(builtin.get("ready")),
            "status_label": str(builtin.get("status_label") or "Da scaricare al primo utilizzo"),
            "controllable": False,
            "adapter_id": "",
            "model_count": 0,
            "is_builtin": True,
        }
    )
    for rt in snap.get("detected_runtimes") or []:
        rt_id = str(rt.get("id") or "").strip().lower()
        is_on = bool(rt.get("running")) or rt_id in running_services
        m_count = counts_by_runtime.get(rt_id, 0)
        engines.append(
            {
                "id": rt_id,
                "name": str(rt.get("name") or rt_id),
                "running": is_on,
                "ready": True,
                "status_label": "Acceso" if is_on else "Spento",
                "controllable": bool(rt.get("controllable")),
                "adapter_id": str(rt.get("adapter_id") or ""),
                "model_count": m_count,
                "cascade_warning": (
                    f"Questo motore contiene {m_count} modelli locali. "
                    "Fermarlo o rimuoverlo impedirà l'avvio dei modelli collegati."
                    if m_count > 0
                    else ""
                ),
                "is_builtin": False,
            }
        )

    return {
        "managed_models": managed_models,
        "other_models": other_models,
        "engines": engines,
        "custom_scan_dirs": custom_dirs,
        "scanned_at": snap.get("scanned_at"),
        "cached": bool(snap.get("cached")),
    }


def open_model_folder(path_str: str) -> dict[str, Any]:
    """Open the containing folder of a detected model safely using OS defaults."""
    target = Path(str(path_str or "").strip())
    folder = target if target.is_dir() else target.parent
    if not folder.is_dir():
        return {"ok": False, "message": "Cartella non trovata sul disco."}
    try:
        if sys.platform == "win32":
            os.startfile(str(folder))  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(folder)])
        else:
            subprocess.Popen(["xdg-open", str(folder)])
        return {"ok": True, "message": f"Cartella aperta: {folder.name}"}
    except OSError as exc:
        return {"ok": False, "message": f"Impossibile aprire la cartella: {exc}"}


def safe_uninstall_model(
    model_id: str,
    kind: str,
    confirm: bool,
) -> dict[str, Any]:
    """Safely uninstall a managed or truly standalone model; block app-owned files."""
    if not confirm:
        return {"ok": False, "message": "Conferma esplicita richiesta prima della disinstallazione."}

    payload = get_my_models_payload(force_scan=False)
    clean_kind = str(kind or "").strip().lower()

    if clean_kind == "managed":
        target = next((m for m in payload["managed_models"] if m["id"] == model_id), None)
        if target is None:
            return {"ok": False, "message": "Modello non trovato."}
        if not target.get("can_uninstall"):
            return {
                "ok": False,
                "message": "La rimozione automatica da BonsAI non è ancora supportata per questo motore.",
            }
        adapter = get_adapter(target["runtime_id"])
        if adapter is None:
            return {"ok": False, "message": "Motore non disponibile."}
        if target.get("loaded_in_ram"):
            adapter.unload_model(target["name"])
        from bonsai.adapters.base import InstalledItem

        res = adapter.uninstall_item(
            InstalledItem(
                id=target["id"],
                name=target["name"],
                runtime=target["runtime_id"],
                runtime_label=target["runtime_label"],
                kind="model",
                disk_gb=target["disk_gb"],
                path=target["path"],
            )
        )
        return {**res.to_dict(), "inventory": get_my_models_payload(force_scan=True)}

    if clean_kind == "other":
        target = next((m for m in payload["other_models"] if m["id"] == model_id), None)
        if target is None:
            return {"ok": False, "message": "File modello non trovato."}
        if target.get("belongs_to_app") or not target.get("can_uninstall"):
            return {
                "ok": False,
                "blocked": True,
                "message": target.get("lock_reason") or _locked_message(target.get("owner_app_name") or "app esterna"),
            }
        file_path = Path(str(target.get("path") or ""))
        if not file_path.is_file():
            return {"ok": False, "message": "Il file non esiste più sul disco."}
        try:
            file_path.unlink()
            return {
                "ok": True,
                "message": f"Modello rimosso: {target['name']}",
                "inventory": get_my_models_payload(force_scan=True),
            }
        except OSError as exc:
            return {"ok": False, "message": f"Impossibile rimuovere il file: {exc}"}

    return {"ok": False, "message": "Tipo di modello non valido."}
