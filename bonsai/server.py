"""Lightweight local FastAPI backend for BonsAI (served only on 127.0.0.1)."""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from bonsai import __version__
from bonsai.adapters import (
    compute_uninstall_impact,
    find_installed_item,
    get_adapter,
    list_installed_items,
)
from bonsai.advisor import recommend_for_task
from bonsai.catalog import install_catalog_entry, query_catalog, sync_catalog
from bonsai.detection import get_my_pc_snapshot
from bonsai.detection.models_manager import (
    get_my_models_payload,
    open_model_folder,
    safe_uninstall_model,
)
from bonsai.detection.catalog_manager import (
    get_install_status,
    query_catalog_v2,
    start_catalog_install,
    sync_catalog_v2,
)
from bonsai.detection.home_router import get_home_status, run_home_request
from bonsai.hardware import get_hardware_profile, get_status_snapshot
from bonsai.services.monitor import get_live_monitor_snapshot
from bonsai.i18n_manager import download_language, list_languages, load_language_dict
from bonsai.identity import load_app_identity
from bonsai.scanner import get_full_inventory
from bonsai.settings import (
    get_home_activity_stats,
    load_settings,
    record_home_activity_click,
    save_settings,
    set_custom_scan_dirs,
)
from bonsai.updater import load_version_info, updater


def _resolve_base_dir() -> Path:
    """Return resource root directory both in dev mode and inside a PyInstaller bundle."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS).resolve()  # type: ignore[attr-defined]
    return Path(__file__).resolve().parent.parent


BASE_DIR = _resolve_base_dir()

app = FastAPI(
    title="BonsAI Local API",
    version=__version__,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)


@app.middleware("http")
async def _disable_ui_cache(request: Any, call_next: Any) -> Any:
    """Prevent stale HTML/JS/CSS in browsers and WebView2 after local updates."""
    response = await call_next(request)
    path = request.url.path
    if path == "/" or path.startswith("/ui/") or path.startswith("/theme/"):
        response.headers["Cache-Control"] = "no-store, max-age=0"
    return response

# Mount static frontend assets (vanilla UI + Design System + SVGs + modular sections)
_THEME_DIR = BASE_DIR / "theme"
_ASSETS_DIR = BASE_DIR / "assets"
_UI_DIR = BASE_DIR / "ui"
if _THEME_DIR.is_dir():
    app.mount("/theme", StaticFiles(directory=str(_THEME_DIR)), name="theme")
if _ASSETS_DIR.is_dir():
    app.mount("/assets", StaticFiles(directory=str(_ASSETS_DIR)), name="assets")
if _UI_DIR.is_dir():
    app.mount("/ui", StaticFiles(directory=str(_UI_DIR)), name="ui")


class UnloadRequest(BaseModel):
    runtime: str
    name: str


class UninstallRequest(BaseModel):
    item_id: str
    confirm: bool = False


class InstallCatalogRequest(BaseModel):
    entry_id: str


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    runtime: str = "ollama"
    model: str
    messages: list[ChatMessage]


class SettingsRequest(BaseModel):
    language: str = "en"
    auto_check_updates: bool | None = None


class ScanDirsRequest(BaseModel):
    dirs: list[str] = []


class LanguageDownloadRequest(BaseModel):
    lang: str


class UpdateSkipRequest(BaseModel):
    version: str


class UpdateDownloadRequest(BaseModel):
    download_url: str | None = None
    asset_name: str | None = None


class HomeActivityClickRequest(BaseModel):
    activity_id: str


class HomeRunRequest(BaseModel):
    prompt: str = ""
    activity_id: str | None = None
    extra_text: str = ""
    target_language: str = ""
    history: list[dict[str, str]] = []
    attachments: list[dict[str, Any]] = []
    title: str = ""
    description: str = ""
    preferred_specialty: str | None = None


class MyModelsOpenFolderRequest(BaseModel):
    path: str


class MyModelsUninstallRequest(BaseModel):
    id: str
    kind: str = "managed"
    confirm: bool = False


class CatalogV2InstallRequest(BaseModel):
    entry_id: str
    destination: str = "bonsai-builtin"
    confirm_unsuitable: bool = False


@app.get("/", include_in_schema=False)
def read_index() -> FileResponse:
    return FileResponse(str(BASE_DIR / "index.html"))


@app.get("/api/app-info")
def api_app_info() -> JSONResponse:
    ident = load_app_identity()
    stem = ident["icon_stem"]
    return JSONResponse({
        **ident,
        "icon_favicon": f"assets/brand/{stem}-512.png",
        "icon_ico": f"assets/brand/{stem}.ico",
        "icon_apple": f"assets/brand/{stem}-1024.png",
    })


@app.get("/api/health")
def health() -> dict[str, str]:
    info = load_version_info()
    return {"status": "ok", "version": info["version"], "channel": info["channel"]}


@app.get("/api/update/check")
def api_update_check() -> JSONResponse:
    return JSONResponse(updater.check())


@app.get("/api/update/status")
def api_update_status() -> JSONResponse:
    return JSONResponse(updater.get_status())


@app.post("/api/update/skip")
def api_update_skip(payload: UpdateSkipRequest) -> JSONResponse:
    return JSONResponse(updater.skip(payload.version))


@app.post("/api/update/download-and-install")
def api_update_download_and_install(payload: UpdateDownloadRequest | None = None) -> JSONResponse:
    url = payload.download_url if payload else None
    asset_name = payload.asset_name if payload else None
    return JSONResponse(updater.start_download_and_install(download_url=url, asset_name=asset_name))


@app.get("/api/settings")
def api_get_settings() -> JSONResponse:
    return JSONResponse(load_settings())


@app.post("/api/settings")
def api_save_settings(payload: SettingsRequest) -> JSONResponse:
    return JSONResponse(save_settings(payload.language, auto_check_updates=payload.auto_check_updates))


@app.post("/api/settings/scan-dirs")
def api_save_scan_dirs(payload: ScanDirsRequest) -> JSONResponse:
    return JSONResponse(set_custom_scan_dirs(payload.dirs))


@app.get("/api/home/activity-stats")
def api_home_activity_stats() -> JSONResponse:
    return JSONResponse(get_home_activity_stats())


@app.post("/api/home/activity-click")
def api_home_activity_click(payload: HomeActivityClickRequest) -> JSONResponse:
    return JSONResponse(record_home_activity_click(payload.activity_id))


@app.get("/api/home/status")
def api_home_status(
    activity_id: str = Query(""),
    title: str = Query(""),
    description: str = Query(""),
    preferred_specialty: str = Query(""),
) -> JSONResponse:
    return JSONResponse(
        get_home_status(
            activity_id=activity_id or None,
            title=title,
            description=description,
            preferred_specialty=preferred_specialty or None,
        )
    )


@app.post("/api/home/run")
def api_home_run(payload: HomeRunRequest) -> JSONResponse:
    return JSONResponse(
        run_home_request(
            prompt=payload.prompt,
            activity_id=payload.activity_id,
            extra_text=payload.extra_text,
            target_language=payload.target_language,
            history=payload.history,
            attachments=payload.attachments,
            title=payload.title,
            description=payload.description,
            preferred_specialty=payload.preferred_specialty,
        )
    )


@app.get("/api/inventory")
def api_inventory() -> JSONResponse:
    return JSONResponse(get_full_inventory(force_scan=False))


@app.post("/api/inventory/scan")
def api_inventory_scan() -> JSONResponse:
    return JSONResponse(get_full_inventory(force_scan=True))


@app.get("/api/system/report")
def api_system_report(refresh: bool = Query(False)) -> JSONResponse:
    return JSONResponse(get_my_pc_snapshot(force_scan=refresh))


@app.get("/api/system/monitor")
def api_system_monitor() -> JSONResponse:
    return JSONResponse(get_live_monitor_snapshot())


@app.get("/api/my-models")
def api_my_models(refresh: bool = Query(False)) -> JSONResponse:
    return JSONResponse(get_my_models_payload(force_scan=refresh))


@app.post("/api/my-models/open-folder")
def api_my_models_open_folder(payload: MyModelsOpenFolderRequest) -> JSONResponse:
    return JSONResponse(open_model_folder(payload.path))


@app.post("/api/my-models/uninstall")
def api_my_models_uninstall(payload: MyModelsUninstallRequest) -> JSONResponse:
    return JSONResponse(safe_uninstall_model(payload.id, payload.kind, payload.confirm))


@app.get("/api/catalog-v2")
def api_catalog_v2(
    q: str = Query(""),
    compat: str = Query("all"),
    use: str = Query("all"),
    specialty: str = Query("all"),
    sort: str = Query("compatibility"),
) -> JSONResponse:
    return JSONResponse(query_catalog_v2(q=q, compat=compat, use=use, specialty=specialty, sort_by=sort))


@app.post("/api/catalog-v2/sync")
def api_catalog_v2_sync() -> JSONResponse:
    return JSONResponse(sync_catalog_v2())


@app.post("/api/catalog-v2/install")
def api_catalog_v2_install(payload: CatalogV2InstallRequest) -> JSONResponse:
    return JSONResponse(
        start_catalog_install(
            entry_id=payload.entry_id,
            destination=payload.destination,
            confirm_unsuitable=payload.confirm_unsuitable,
        )
    )


@app.get("/api/catalog-v2/install-status")
def api_catalog_v2_install_status() -> JSONResponse:
    return JSONResponse(get_install_status())


@app.get("/api/my-pc")
def api_my_pc() -> JSONResponse:
    return JSONResponse(get_my_pc_snapshot(force_scan=False))


@app.post("/api/my-pc/scan")
def api_my_pc_scan() -> JSONResponse:
    return JSONResponse(get_my_pc_snapshot(force_scan=True))


@app.post("/api/my-pc/runtime/{runtime_id}/start")
def api_my_pc_runtime_start(runtime_id: str) -> JSONResponse:
    adapter = get_adapter(runtime_id)
    if adapter is None:
        raise HTTPException(status_code=404, detail=f"Motore non controllabile: {runtime_id}")
    result = adapter.start()
    snapshot = get_my_pc_snapshot(force_scan=True)
    return JSONResponse({**result.to_dict(), "snapshot": snapshot})


@app.post("/api/my-pc/runtime/{runtime_id}/stop")
def api_my_pc_runtime_stop(runtime_id: str) -> JSONResponse:
    adapter = get_adapter(runtime_id)
    if adapter is None:
        raise HTTPException(status_code=404, detail=f"Motore non controllabile: {runtime_id}")
    result = adapter.stop()
    snapshot = get_my_pc_snapshot(force_scan=True)
    return JSONResponse({**result.to_dict(), "snapshot": snapshot})


@app.get("/api/i18n/languages")
def api_i18n_languages() -> JSONResponse:
    return JSONResponse({"languages": list_languages()})


@app.get("/api/i18n/{lang}.json")
def api_i18n_dict(lang: str) -> JSONResponse:
    resolved, data, found = load_language_dict(lang)
    return JSONResponse(data, headers={"X-BonsAI-Lang": resolved, "X-BonsAI-Found": "1" if found else "0"})


@app.post("/api/i18n/download")
def api_i18n_download(payload: LanguageDownloadRequest) -> JSONResponse:
    return JSONResponse(download_language(payload.lang))


@app.get("/api/profile")
def api_profile() -> JSONResponse:
    profile = get_hardware_profile()
    return JSONResponse(profile.to_dict())


@app.get("/api/status")
def api_status() -> JSONResponse:
    snapshot = get_status_snapshot()
    return JSONResponse(snapshot.to_dict())


@app.get("/api/models")
def api_models() -> JSONResponse:
    items = list_installed_items()
    return JSONResponse(
        {
            "items": [item.to_dict() for item in items],
            "count": len(items),
        }
    )


@app.get("/api/models/impact")
def api_model_impact(item_id: str = Query(..., min_length=1)) -> JSONResponse:
    items = list_installed_items()
    target = next((item for item in items if item.id == item_id), None)
    if target is None:
        raise HTTPException(status_code=404, detail="Modello o runtime non trovato.")
    impact = compute_uninstall_impact(target, all_items=items)
    return JSONResponse(impact.to_dict())


@app.post("/api/services/{service_id}/start")
def api_service_start(service_id: str) -> JSONResponse:
    adapter = get_adapter(service_id)
    if adapter is None:
        raise HTTPException(status_code=404, detail=f"Servizio sconosciuto: {service_id}")
    result = adapter.start()
    return JSONResponse(result.to_dict())


@app.post("/api/services/{service_id}/stop")
def api_service_stop(service_id: str) -> JSONResponse:
    adapter = get_adapter(service_id)
    if adapter is None:
        raise HTTPException(status_code=404, detail=f"Servizio sconosciuto: {service_id}")
    result = adapter.stop()
    return JSONResponse(result.to_dict())


@app.post("/api/models/unload")
def api_model_unload(payload: UnloadRequest) -> JSONResponse:
    adapter = get_adapter(payload.runtime)
    if adapter is None:
        raise HTTPException(status_code=404, detail=f"Runtime sconosciuto: {payload.runtime}")
    result = adapter.unload_model(payload.name)
    return JSONResponse(result.to_dict())


@app.post("/api/models/uninstall")
def api_model_uninstall(payload: UninstallRequest) -> JSONResponse:
    if not payload.confirm:
        raise HTTPException(
            status_code=400,
            detail="Conferma esplicita richiesta prima di rimuovere modelli o runtime.",
        )
    items = list_installed_items()
    target = next((item for item in items if item.id == payload.item_id), None)
    if target is None:
        return JSONResponse(
            {
                "ok": True,
                "changed": False,
                "message": "Elemento già rimosso o non più presente sul disco.",
                "details": {},
            }
        )

    adapter = get_adapter(target.runtime)
    if adapter is None:
        raise HTTPException(status_code=404, detail=f"Runtime sconosciuto: {target.runtime}")

    # If loaded in RAM, attempt an idempotent unload before removal
    if target.kind == "model" and target.loaded_in_ram:
        adapter.unload_model(target.name)

    impact = compute_uninstall_impact(target, all_items=items)
    result = adapter.uninstall_item(target)
    data: dict[str, Any] = result.to_dict()
    data["impact"] = impact.to_dict()
    return JSONResponse(data)


@app.get("/api/advisor")
def api_advisor(task: str = Query("email")) -> JSONResponse:
    profile = get_hardware_profile()
    items = list_installed_items()
    rec = recommend_for_task(task, profile, items)
    return JSONResponse(rec.to_dict())


@app.get("/api/catalog")
def api_catalog(
    q: str = Query(""),
    category: str = Query("all"),
    compat: str = Query("all"),
    sort: str = Query("compatibility"),
) -> JSONResponse:
    profile = get_hardware_profile()
    items = list_installed_items()
    result = query_catalog(
        profile=profile,
        installed_items=items,
        q=q,
        category=category,
        compat=compat,
        sort_by=sort,
    )
    return JSONResponse(result)


@app.post("/api/catalog/sync")
def api_catalog_sync() -> JSONResponse:
    result = sync_catalog()
    return JSONResponse(result.to_dict())


@app.post("/api/catalog/install")
def api_catalog_install(payload: InstallCatalogRequest) -> JSONResponse:
    profile = get_hardware_profile()
    result = install_catalog_entry(payload.entry_id, profile)
    return JSONResponse(result.to_dict())


def _find_windows_uninstaller() -> Path | None:
    """Locate the Inno Setup uninstaller inside the BonsAI installation folder."""
    install_dir = (
        Path(sys.executable).resolve().parent
        if getattr(sys, "frozen", False)
        else Path(__file__).resolve().parent.parent
    )
    preferred = install_dir / "unins000.exe"
    if preferred.is_file():
        return preferred
    candidates = sorted(install_dir.glob("unins*.exe"))
    return candidates[0] if candidates else None


@app.post("/api/system/uninstall")
def api_system_uninstall() -> JSONResponse:
    """Uninstall the currently running BonsAI edition (Stable or Beta).

    Never removes external/Ollama models or the side-by-side edition.
    """
    ident = load_app_identity()
    app_name = str(ident.get("app_name") or "BonsAI")
    is_beta = bool(ident.get("is_beta"))
    other_edition = "BonsAI Stabile" if is_beta else "BonsAI Beta"

    if sys.platform == "win32":
        uninstaller = _find_windows_uninstaller()
        if uninstaller is None:
            return JSONResponse(
                {
                    "ok": True,
                    "platform": "win32",
                    "manual_required": True,
                    "message": (
                        f"Non è stato trovato il disinstallatore automatico nella cartella corrente di {app_name} "
                        "(versione portatile o ambiente di sviluppo). Puoi rimuovere manualmente la cartella "
                        f"di {app_name}: {other_edition} e i modelli Ollama ed esterni non verranno toccati."
                    ),
                }
            )
        flags = 0
        for flag_name in ("DETACHED_PROCESS", "CREATE_NEW_PROCESS_GROUP", "CREATE_NO_WINDOW"):
            flags |= int(getattr(subprocess, flag_name, 0))
        try:
            subprocess.Popen(
                [str(uninstaller), "/SILENT"],
                cwd=str(uninstaller.parent),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                close_fds=True,
                creationflags=flags,
            )
        except OSError as exc:
            return JSONResponse(
                status_code=500,
                content={
                    "ok": False,
                    "platform": "win32",
                    "error": f"Impossibile avviare il disinstallatore: {exc}",
                },
            )

        def _delayed_exit() -> None:
            time.sleep(0.6)
            os._exit(0)

        threading.Thread(target=_delayed_exit, name="bonsai-uninstall-exit", daemon=True).start()
        return JSONResponse(
            {
                "ok": True,
                "platform": "win32",
                "manual_required": False,
                "message": f"Disinstallazione di {app_name} avviata. L'app si chiuderà ora per completare la rimozione.",
            }
        )

    if sys.platform == "darwin":
        app_bundle = Path(f"/Applications/{app_name}.app")
        if getattr(sys, "frozen", False):
            for parent in Path(sys.executable).resolve().parents:
                if parent.name.endswith(".app"):
                    app_bundle = parent
                    break
        try:
            target = app_bundle if app_bundle.exists() else Path("/Applications")
            cmd = ["open", "-R", str(target)] if target.name.endswith(".app") else ["open", str(target)]
            subprocess.Popen(cmd)
        except OSError:
            pass
        return JSONResponse(
            {
                "ok": True,
                "platform": "darwin",
                "manual_required": True,
                "message": (
                    f"Trascina {app_name}.app dalla cartella Applicazioni nel Cestino per disinstallare "
                    f"l'applicazione. {other_edition} e i modelli Ollama ed esterni resteranno intatti."
                ),
            }
        )

    install_dir = (
        Path(sys.executable).resolve().parent
        if getattr(sys, "frozen", False)
        else Path(__file__).resolve().parent.parent
    )
    try:
        subprocess.Popen(["xdg-open", str(install_dir.parent)])
    except OSError:
        pass
    return JSONResponse(
        {
            "ok": True,
            "platform": sys.platform,
            "manual_required": True,
            "message": (
                f"Per disinstallare {app_name} su Linux, elimina la cartella dell'applicazione ({install_dir}). "
                f"{other_edition} e i modelli Ollama ed esterni resteranno intatti."
            ),
        }
    )


@app.post("/api/chat")
def api_chat(payload: ChatRequest) -> JSONResponse:
    if payload.runtime.strip().lower() != "ollama":
        return JSONResponse(
            {
                "ok": False,
                "reply": (
                    f"La chat diretta integrata supporta al momento modelli gestiti da Ollama. "
                    f"Per {payload.model} puoi usare l'interfaccia del motore {payload.runtime}."
                ),
            }
        )

    adapter = get_adapter("ollama")
    if adapter is None or not adapter.is_running():
        return JSONResponse(
            {
                "ok": False,
                "reply": "Il motore locale Ollama è spento. Clicca su Ollama nella barra in alto per accenderlo, poi riprova.",
            }
        )

    clean_messages = [
        {"role": m.role, "content": m.content}
        for m in payload.messages
        if m.role in {"user", "assistant", "system"} and m.content.strip()
    ]
    if not clean_messages:
        return JSONResponse({"ok": False, "reply": "Scrivi un messaggio prima di inviare."})

    try:
        # trust_env=False prevents corporate proxies from intercepting loopback traffic
        with httpx.Client(timeout=120.0, trust_env=False) as client:
            resp = client.post(
                "http://127.0.0.1:11434/api/chat",
                json={
                    "model": payload.model,
                    "messages": clean_messages,
                    "stream": False,
                },
            )
            if resp.status_code != 200:
                return JSONResponse(
                    {
                        "ok": False,
                        "reply": f"Non riesco a ricevere risposta da {payload.model} (codice {resp.status_code}).",
                    }
                )
            data = resp.json()
            msg = data.get("message") if isinstance(data, dict) else None
            content = str(msg.get("content") or "").strip() if isinstance(msg, dict) else ""
            if not content:
                return JSONResponse({"ok": False, "reply": "Il modello ha restituito una risposta vuota."})
            return JSONResponse({"ok": True, "reply": content})
    except httpx.HTTPError as exc:
        return JSONResponse(
            {
                "ok": False,
                "reply": f"Connessione locale interrotta mentre aspettavo la risposta: {exc}",
            }
        )
