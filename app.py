"""BonsAI — Entrypoint desktop nativo (pywebview + FastAPI/uvicorn su 127.0.0.1)."""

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
            # trust_env=False evita che proxy di sistema intercettino 127.0.0.1
            with httpx.Client(timeout=0.3, trust_env=False) as client:
                resp = client.get(f"{url}/api/health")
                if resp.status_code == 200:
                    return True
        except httpx.HTTPError:
            pass
        time.sleep(0.1)
    return False


class LocalBackend:
    """Gestisce il ciclo di vita di uvicorn in un thread dedicato."""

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
            raise RuntimeError(f"Il backend locale non risponde su {self.url}")

    def stop(self) -> None:
        if self._server is not None:
            self._server.should_exit = True
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=3.0)


def _run_desktop(port: int | None = None) -> int:
    import webview

    backend = LocalBackend(port=port)
    backend.start()

    try:
        window = webview.create_window(
            title="BonsAI — Small Models, Local Power",
            url=backend.url,
            width=1180,
            height=780,
            min_size=(860, 600),
            background_color="#F4F0E6",
        )

        # Arresto pulito del server locale alla chiusura della finestra
        window.events.closed += backend.stop

        # Forza WebView2 su Windows e WKWebView su macOS quando disponibili
        gui = "edgechromium" if sys.platform == "win32" else ("cocoa" if sys.platform == "darwin" else None)
        webview.start(gui=gui, debug=False)
    finally:
        backend.stop()
    return 0


def _run_headless(port: int | None = None) -> int:
    backend = LocalBackend(port=port)
    backend.start()
    print(f"BonsAI server attivo su {backend.url} (Ctrl+C per uscire)", flush=True)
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
        help="Avvia solo il backend locale su 127.0.0.1 senza aprire la finestra pywebview",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help="Porta locale opzionale (default: scelta automatica libera)",
    )
    args = parser.parse_args()

    # Assicura cwd coerente anche se avviata via doppio clic/bundle
    if not getattr(sys, "frozen", False):
        root = Path(__file__).resolve().parent
        if str(root) not in sys.path:
            sys.path.insert(0, str(root))

    if args.serve_only:
        return _run_headless(port=args.port)
    return _run_desktop(port=args.port)


if __name__ == "__main__":
    raise SystemExit(main())
