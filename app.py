"""BonsAI — Native desktop entrypoint (pywebview + FastAPI/uvicorn on 127.0.0.1)."""

from __future__ import annotations

import argparse
import socket
import sys
import threading
import time
from pathlib import Path

import httpx
import uvicorn


def _find_free_port(host: str = "127.0.0.1") -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind((host, 0))
        return int(sock.getsockname()[1])


def _wait_for_server(url: str, timeout_s: float = 6.0) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            # trust_env=False prevents system proxies from intercepting 127.0.0.1
            with httpx.Client(timeout=0.3, trust_env=False) as client:
                resp = client.get(f"{url}/api/health")
                if resp.status_code == 200:
                    return True
        except httpx.HTTPError:
            pass
        time.sleep(0.1)
    return False


class LocalBackend:
    """Manages the uvicorn lifecycle in a dedicated background thread."""

    def __init__(self, host: str = "127.0.0.1", port: int | None = None) -> None:
        self.host = host
        self.port = port or _find_free_port(host)
        self.url = f"http://{self.host}:{self.port}"
        self._server: uvicorn.Server | None = None
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        from bonsai.server import app

        config = uvicorn.Config(
            app,
            host=self.host,
            port=self.port,
            log_level="warning",
            access_log=False,
        )
        self._server = uvicorn.Server(config)
        self._thread = threading.Thread(
            target=self._server.run,
            name="bonsai-uvicorn",
            daemon=True,
        )
        self._thread.start()
        if not _wait_for_server(self.url):
            self.stop()
            raise RuntimeError(f"Local backend did not respond at {self.url}")

    def stop(self) -> None:
        if self._server is not None:
            self._server.should_exit = True
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=3.0)


def _resolve_app_icon() -> str | None:
    """Resolve the official platform app icon for the active channel (stable or beta)."""
    from bonsai.identity import load_app_identity

    stem = load_app_identity()["icon_stem"]
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    brand = base / "assets" / "brand"
    if sys.platform == "win32":
        candidates = (brand / f"{stem}.ico", brand / f"{stem}-512.png")
    elif sys.platform == "darwin":
        candidates = (brand / f"{stem}.icns", brand / f"{stem}-512.png")
    else:
        candidates = (brand / f"{stem}-512.png", brand / f"{stem}-1024.png")
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return None


def _run_desktop(port: int | None = None) -> int:
    import os
    import webview
    from bonsai.identity import load_app_identity
    from bonsai.updater import updater

    ident = load_app_identity()
    backend = LocalBackend(port=port)
    backend.start()

    try:
        window = webview.create_window(
            title=ident["window_title"],
            url=backend.url,
            width=1180,
            height=780,
            min_size=(860, 600),
            maximized=True,
            fullscreen=False,
            background_color="#F4F0E6",
        )

        # Cleanly stop the local server when the native window closes
        window.events.closed += backend.stop

        def _graceful_updater_exit() -> None:
            backend.stop()
            try:
                window.destroy()
            except Exception:
                pass
            time.sleep(0.2)
            os._exit(0)

        updater.set_shutdown_callback(_graceful_updater_exit)

        # Prefer WebView2 on Windows and WKWebView on macOS when available
        gui = "edgechromium" if sys.platform == "win32" else ("cocoa" if sys.platform == "darwin" else None)
        webview.start(gui=gui, debug=False, icon=_resolve_app_icon())
    finally:
        updater.set_shutdown_callback(None)
        backend.stop()
    return 0


def _run_headless(port: int | None = None) -> int:
    backend = LocalBackend(port=port)
    backend.start()
    print(f"BonsAI server running at {backend.url} (Ctrl+C to exit)", flush=True)
    try:
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        backend.stop()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="BonsAI — Local AI Manager")
    parser.add_argument(
        "--serve-only",
        action="store_true",
        help="Start only the local 127.0.0.1 backend without opening the pywebview window",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help="Optional local port (default: auto-selected free port)",
    )
    args = parser.parse_args()

    # Ensure consistent import path when launched via double-click or bundle
    if not getattr(sys, "frozen", False):
        root = Path(__file__).resolve().parent
        if str(root) not in sys.path:
            sys.path.insert(0, str(root))

    if args.serve_only:
        return _run_headless(port=args.port)
    return _run_desktop(port=args.port)


if __name__ == "__main__":
    raise SystemExit(main())
