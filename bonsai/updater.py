"""In-app update checker and installer for BonsAI (GitHub Releases + SemVer).

Reads version and channel from version.json (single source of truth), checks
public GitHub Releases, respects skipped_version in settings.json, and handles
safe Windows silent in-place installation via BonsAI-Setup.exe.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import httpx

from bonsai.identity import get_user_data_dir, load_app_identity
from bonsai.settings import SETTINGS_PATH, load_settings, set_skipped_version


def get_update_log_path() -> Path:
    return get_user_data_dir() / "update.log"


def get_inno_update_log_path() -> Path:
    return get_user_data_dir() / "inno_update.log"


def _log_update(message: str) -> None:
    """Append a timestamped diagnostic line to user data update.log (best effort)."""
    try:
        log_path = get_update_log_path()
        log_path.parent.mkdir(parents=True, exist_ok=True)
        ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(f"[{ts}] {message}\n")
            fh.flush()
    except OSError:
        pass

GITHUB_REPO = "AntonelloManenti/BonsAI"
GITHUB_RELEASES_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases"
CHECK_TIMEOUT_S = 8.0
DOWNLOAD_TIMEOUT_S = 180.0
INSTALLER_ASSET_WIN = "BonsAI-Setup.exe"
INSTALLER_ASSET_WIN_BETA = "BonsAI-Beta-Setup.exe"
LEGACY_ASSET_WIN = "BonsAI-windows-x64.zip"
ASSET_MACOS = "BonsAI-macos.dmg"
ASSET_MACOS_BETA = "BonsAI-Beta-macos.dmg"
ASSET_LINUX = "BonsAI-linux-x64.tar.gz"
ASSET_LINUX_BETA = "BonsAI-Beta-linux-x64.tar.gz"

_SEMVER_RE = re.compile(
    r"^[vV]?(?P<major>\d+)\.(?P<minor>\d+)\.(?P<patch>\d+)"
    r"(?:-(?P<prerelease>[0-9A-Za-z.-]+))?"
    r"(?:\+[0-9A-Za-z.-]+)?$"
)


@dataclass(frozen=True)
class SemVer:
    """Comparable SemVer representation supporting prerelease tags."""

    major: int
    minor: int
    patch: int
    prerelease: str | None = None

    @property
    def is_prerelease(self) -> bool:
        return bool(self.prerelease)

    @property
    def normalized(self) -> str:
        base = f"{self.major}.{self.minor}.{self.patch}"
        return f"{base}-{self.prerelease}" if self.prerelease else base


def parse_semver(raw: str) -> SemVer | None:
    """Parse a SemVer string (with optional leading 'v'). Returns None if invalid."""
    if not raw:
        return None
    match = _SEMVER_RE.match(str(raw).strip())
    if not match:
        return None
    return SemVer(
        major=int(match.group("major")),
        minor=int(match.group("minor")),
        patch=int(match.group("patch")),
        prerelease=match.group("prerelease"),
    )


def _compare_prerelease(pre_a: str | None, pre_b: str | None) -> int:
    """Compare SemVer prerelease strings per SemVer 2.0.0 rules."""
    if pre_a == pre_b:
        return 0
    # A stable release (no prerelease) always has higher precedence than a prerelease
    if pre_a is None:
        return 1
    if pre_b is None:
        return -1

    parts_a = pre_a.split(".")
    parts_b = pre_b.split(".")
    for a, b in zip(parts_a, parts_b):
        if a == b:
            continue
        a_num = a.isdigit()
        b_num = b.isdigit()
        if a_num and b_num:
            return -1 if int(a) < int(b) else 1
        if a_num:
            return -1
        if b_num:
            return 1
        return -1 if a < b else 1
    return -1 if len(parts_a) < len(parts_b) else (1 if len(parts_a) > len(parts_b) else 0)


def compare_semver(version_a: str, version_b: str) -> int:
    """Return -1 if a < b, 0 if a == b, 1 if a > b."""
    parsed_a = parse_semver(version_a)
    parsed_b = parse_semver(version_b)
    if parsed_a is None or parsed_b is None:
        raise ValueError(f"Invalid SemVer comparison: {version_a!r} vs {version_b!r}")

    core_a = (parsed_a.major, parsed_a.minor, parsed_a.patch)
    core_b = (parsed_b.major, parsed_b.minor, parsed_b.patch)
    if core_a != core_b:
        return -1 if core_a < core_b else 1
    return _compare_prerelease(parsed_a.prerelease, parsed_b.prerelease)


def _resolve_version_file() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        bundled = Path(sys._MEIPASS).resolve() / "version.json"  # type: ignore[attr-defined]
        if bundled.is_file():
            return bundled
    return Path(__file__).resolve().parent.parent / "version.json"


def load_version_info(path: Path | None = None) -> dict[str, str]:
    """Load canonical version and channel from version.json."""
    target = path or _resolve_version_file()
    info = {"version": "0.0.0", "channel": "stable"}
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            ver = str(raw.get("version") or "0.0.0").strip().lstrip("vV")
            channel = str(raw.get("channel") or "").strip().lower()
            if channel not in {"stable", "beta"}:
                parsed = parse_semver(ver)
                channel = "beta" if (parsed and parsed.is_prerelease) else "stable"
            info["version"] = ver
            info["channel"] = channel
    except (OSError, ValueError):
        pass
    return info


def _select_asset(
    assets: list[dict[str, Any]],
    platform: str = sys.platform,
    channel: str = "stable",
) -> tuple[str, str]:
    """Pick the best downloadable release asset for the current OS and channel."""
    is_beta = str(channel).strip().lower() == "beta"
    by_name: dict[str, str] = {}
    for asset in assets:
        if not isinstance(asset, dict):
            continue
        name = str(asset.get("name") or "").strip()
        url = str(asset.get("browser_download_url") or "").strip()
        if name and url:
            by_name[name] = url

    def _first_match(predicate: Callable[[str], bool]) -> tuple[str, str]:
        for name, url in by_name.items():
            if predicate(name.lower()):
                return name, url
        return "", ""

    if platform == "win32":
        if is_beta:
            for exact in (INSTALLER_ASSET_WIN_BETA, INSTALLER_ASSET_WIN):
                if exact in by_name:
                    return exact, by_name[exact]
            hit = _first_match(lambda n: n.endswith(".exe") and "beta" in n)
            if hit[0]:
                return hit
            hit = _first_match(lambda n: n.endswith("setup.exe"))
            if hit[0]:
                return hit
        else:
            if INSTALLER_ASSET_WIN in by_name:
                return INSTALLER_ASSET_WIN, by_name[INSTALLER_ASSET_WIN]
            hit = _first_match(lambda n: n.endswith("setup.exe") and "beta" not in n)
            if hit[0]:
                return hit
            if LEGACY_ASSET_WIN in by_name:
                return LEGACY_ASSET_WIN, by_name[LEGACY_ASSET_WIN]
    elif platform == "darwin":
        if is_beta:
            if ASSET_MACOS_BETA in by_name:
                return ASSET_MACOS_BETA, by_name[ASSET_MACOS_BETA]
            hit = _first_match(lambda n: n.endswith(".dmg") and "beta" in n)
            if hit[0]:
                return hit
            hit = _first_match(lambda n: n.endswith(".dmg"))
            if hit[0]:
                return hit
        else:
            if ASSET_MACOS in by_name:
                return ASSET_MACOS, by_name[ASSET_MACOS]
            hit = _first_match(lambda n: n.endswith(".dmg") and "beta" not in n)
            if hit[0]:
                return hit
            hit = _first_match(lambda n: n.endswith(".dmg"))
            if hit[0]:
                return hit
    else:
        if is_beta:
            if ASSET_LINUX_BETA in by_name:
                return ASSET_LINUX_BETA, by_name[ASSET_LINUX_BETA]
            hit = _first_match(lambda n: n.endswith(".tar.gz") and "beta" in n)
            if hit[0]:
                return hit
            hit = _first_match(lambda n: n.endswith(".tar.gz"))
            if hit[0]:
                return hit
        else:
            if ASSET_LINUX in by_name:
                return ASSET_LINUX, by_name[ASSET_LINUX]
            hit = _first_match(lambda n: n.endswith(".tar.gz") and "beta" not in n)
            if hit[0]:
                return hit
            hit = _first_match(lambda n: n.endswith(".tar.gz"))
            if hit[0]:
                return hit

    return "", ""


def _summarize_release_notes(body: str, max_lines: int = 8) -> str:
    """Keep release notes short and readable for non-technical users."""
    if not body:
        return ""
    lines: list[str] = []
    for raw_line in body.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("#"):
            # Skip verbose GitHub autogenerated heading boilerplate
            if "full changelog" in line.lower() or "what's changed" in line.lower():
                continue
            line = line.lstrip("#").strip()
        if line.startswith("**Full Changelog**"):
            continue
        if len(line) > 160:
            line = line[:157].rstrip() + "..."
        lines.append(line)
        if len(lines) >= max_lines:
            break
    return "\n".join(lines)


def select_latest_release(
    releases: list[dict[str, Any]],
    current_version: str,
    channel: str = "stable",
    platform: str = sys.platform,
    skipped_version: str | None = None,
) -> dict[str, Any]:
    """Deterministically evaluate a GitHub Releases payload against SemVer & channel."""
    normalized_channel = "beta" if str(channel).strip().lower() == "beta" else "stable"
    current_parsed = parse_semver(current_version)
    if current_parsed is None:
        current_version = "0.0.0"

    best_release: dict[str, Any] | None = None
    best_version: str = ""

    for rel in releases:
        if not isinstance(rel, dict) or rel.get("draft"):
            continue
        tag = str(rel.get("tag_name") or "").strip()
        parsed = parse_semver(tag)
        if parsed is None:
            continue

        is_pre = bool(rel.get("prerelease")) or parsed.is_prerelease
        if normalized_channel == "stable" and is_pre:
            continue

        if best_release is None or compare_semver(parsed.normalized, best_version) > 0:
            best_release = rel
            best_version = parsed.normalized

    if best_release is None:
        return {
            "update_available": False,
            "current_version": current_version,
            "latest_version": current_version,
            "channel": normalized_channel,
            "release_notes": "",
            "download_url": "",
            "asset_name": "",
            "published_at": "",
            "skipped": False,
        }

    is_newer = compare_semver(best_version, current_version) > 0
    clean_skipped = str(skipped_version or "").strip().lstrip("vV")
    is_skipped = bool(clean_skipped) and best_version == clean_skipped

    assets = best_release.get("assets") if isinstance(best_release.get("assets"), list) else []
    asset_name, download_url = _select_asset(assets, platform=platform, channel=normalized_channel)
    if not download_url:
        download_url = str(best_release.get("html_url") or "")

    return {
        "update_available": bool(is_newer and not is_skipped),
        "current_version": current_version,
        "latest_version": best_version,
        "channel": normalized_channel,
        "release_notes": _summarize_release_notes(str(best_release.get("body") or "")),
        "download_url": download_url,
        "asset_name": asset_name,
        "published_at": str(best_release.get("published_at") or ""),
        "skipped": is_skipped,
    }


class UpdateManager:
    """Thread-safe state tracker for update checks and installer downloads."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._state: dict[str, Any] = {
            "status": "idle",
            "progress": 0,
            "downloaded_bytes": 0,
            "total_bytes": 0,
            "latest_version": "",
            "asset_name": "",
            "download_url": "",
            "message": "",
            "error": "",
            "fallback_required": False,
        }
        self._last_check: dict[str, Any] | None = None
        self._worker: threading.Thread | None = None

    def _set_state(self, **kwargs: Any) -> dict[str, Any]:
        with self._lock:
            self._state.update(kwargs)
            return dict(self._state)

    def get_status(self) -> dict[str, Any]:
        with self._lock:
            return dict(self._state)

    def check(
        self,
        *,
        version_file: Path | None = None,
        settings_path: Path = SETTINGS_PATH,
        api_url: str = GITHUB_RELEASES_API,
    ) -> dict[str, Any]:
        info = load_version_info(path=version_file)
        settings = load_settings(path=settings_path)
        skipped = settings.get("skipped_version")

        self._set_state(status="checking", error="")
        try:
            headers = {
                "Accept": "application/vnd.github+json",
                "User-Agent": f"BonsAI-Updater/{info['version']}",
            }
            with httpx.Client(timeout=CHECK_TIMEOUT_S, follow_redirects=True) as client:
                resp = client.get(api_url, headers=headers)
                resp.raise_for_status()
                releases = resp.json()
            if not isinstance(releases, list):
                raise ValueError("Unexpected GitHub Releases response format.")

            result = select_latest_release(
                releases=releases,
                current_version=info["version"],
                channel=info["channel"],
                platform=sys.platform,
                skipped_version=skipped,
            )
            self._last_check = result
            self._set_state(
                status="ready" if result["update_available"] else "idle",
                progress=0,
                latest_version=result["latest_version"],
                asset_name=result["asset_name"],
                download_url=result["download_url"],
                error="",
                fallback_required=False,
            )
            return result
        except (httpx.HTTPError, ValueError, OSError) as exc:
            self._set_state(status="error", error=str(exc))
            return {
                "update_available": False,
                "current_version": info["version"],
                "latest_version": info["version"],
                "channel": info["channel"],
                "release_notes": "",
                "download_url": "",
                "asset_name": "",
                "published_at": "",
                "skipped": False,
                "error": str(exc),
            }

    def skip(self, version: str, settings_path: Path = SETTINGS_PATH) -> dict[str, Any]:
        clean = str(version or "").strip().lstrip("vV")
        if not clean:
            return {"ok": False, "skipped_version": ""}
        set_skipped_version(clean, path=settings_path)
        if self._last_check and self._last_check.get("latest_version") == clean:
            self._last_check["update_available"] = False
            self._last_check["skipped"] = True
        self._set_state(status="idle", progress=0, error="")
        return {"ok": True, "skipped_version": clean}

    def _download_file(self, url: str, target_path: Path) -> Path:
        headers = {"User-Agent": "BonsAI-Updater"}
        downloaded = 0
        with httpx.Client(timeout=DOWNLOAD_TIMEOUT_S, follow_redirects=True) as client:
            with client.stream("GET", url, headers=headers) as resp:
                resp.raise_for_status()
                total = int(resp.headers.get("content-length") or 0)
                self._set_state(
                    status="downloading",
                    progress=0,
                    downloaded_bytes=0,
                    total_bytes=total,
                    error="",
                )
                with target_path.open("wb") as fh:
                    for chunk in resp.iter_bytes(chunk_size=65536):
                        if not chunk:
                            continue
                        fh.write(chunk)
                        downloaded += len(chunk)
                        pct = int(min(100, (downloaded * 100) / total)) if total > 0 else 0
                        self._set_state(
                            status="downloading",
                            progress=pct,
                            downloaded_bytes=downloaded,
                            total_bytes=total,
                        )
        if not target_path.is_file() or target_path.stat().st_size <= 0:
            _log_update(f"Downloaded installer missing or empty: {target_path}")
            raise OSError("Downloaded installer file is missing or empty.")
        size = target_path.stat().st_size
        _log_update(f"Downloaded update asset: {target_path} ({size} bytes)")
        return target_path

    def _resolve_windows_app_exe(self, app_name: str) -> Path:
        """Resolve the installed Windows executable path for explicit post-update relaunch."""
        if getattr(sys, "frozen", False):
            return Path(sys.executable).resolve()
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            return Path(local_app_data) / "Programs" / app_name / f"{app_name}.exe"
        return Path.home() / "AppData" / "Local" / "Programs" / app_name / f"{app_name}.exe"

    def _build_windows_update_cmd(
        self,
        installer_path: Path,
        pid: int,
        max_wait_seconds: int = 12,
        app_exe: Path | None = None,
    ) -> Path:
        """Create a silent detached %TEMP%\\bonsai_update_<pid>.cmd helper that waits for PID exit, installs, and relaunches."""
        log_path = get_update_log_path()
        inno_log_path = get_inno_update_log_path()
        cmd_path = Path(tempfile.gettempdir()) / f"bonsai_update_{int(pid)}.cmd"
        safe_max = max(5, min(30, int(max_wait_seconds)))
        if app_exe is None:
            ident = load_app_identity()
            app_name = str(ident.get("app_name") or "BonsAI")
            app_exe = self._resolve_windows_app_exe(app_name)
        lines = [
            "@echo off",
            "setlocal enableextensions",
            f'set "LOG={log_path}"',
            f'set "INNO_LOG={inno_log_path}"',
            f'set "INST={installer_path}"',
            f'set "APP_EXE={app_exe}"',
            f'set "OLDPID={int(pid)}"',
            "set /a TRIES=0",
            f"set /a MAX_TRIES={safe_max}",
            'echo [%DATE% %TIME%] Helper started, waiting for exact PID %OLDPID% (max %MAX_TRIES%s) >> "%LOG%"',
            ":waitloop",
            'set "PID_FOUND="',
            'for /f "tokens=2 delims=," %%A in (\'tasklist /FI "PID eq %OLDPID%" /FO CSV /NH 2^>nul\') do (',
            '  if /i "%%~A"=="%OLDPID%" set "PID_FOUND=1"',
            ")",
            "if defined PID_FOUND (",
            "  set /a TRIES+=1",
            "  if %TRIES% GEQ %MAX_TRIES% (",
            '    echo [%DATE% %TIME%] Max wait reached after %MAX_TRIES%s for PID %OLDPID% - proceeding with installer >> "%LOG%"',
            "    goto runinstaller",
            "  )",
            "  ping -n 2 127.0.0.1 >nul",
            "  goto waitloop",
            ")",
            'echo [%DATE% %TIME%] Exact PID %OLDPID% exited after %TRIES%s >> "%LOG%"',
            ":runinstaller",
            'if not exist "%INST%" (',
            '  echo [%DATE% %TIME%] ERROR: Installer missing: "%INST%" >> "%LOG%"',
            "  goto cleanup",
            ")",
            'echo [%DATE% %TIME%] Launching "%INST%" with start /wait >> "%LOG%"',
            'start /wait "" "%INST%" /SILENT /SUPPRESSMSGBOXES /NORESTART /CLOSEAPPLICATIONS /RESTARTAPPLICATIONS /LOG="%INNO_LOG%"',
            'set "RC=%ERRORLEVEL%"',
            'echo [%DATE% %TIME%] Installer exited with code %RC% >> "%LOG%"',
            'if exist "%APP_EXE%" (',
            '  echo [%DATE% %TIME%] Relaunching "%APP_EXE%" >> "%LOG%"',
            '  start "" "%APP_EXE%"',
            ") else (",
            '  echo [%DATE% %TIME%] WARNING: Executable not found for relaunch: "%APP_EXE%" >> "%LOG%"',
            ")",
            ":cleanup",
            'del /f /q "%INST%" >nul 2>&1',
            'del /f /q "%~f0" >nul 2>&1',
        ]
        cmd_path.write_bytes(("\r\n".join(lines) + "\r\n").encode("utf-8"))
        return cmd_path

    def _spawn_detached_windows(self, args: list[str], cwd: Path) -> int:
        base_flags = 0
        for flag_name in ("DETACHED_PROCESS", "CREATE_NEW_PROCESS_GROUP", "CREATE_NO_WINDOW"):
            base_flags |= int(getattr(subprocess, flag_name, 0))
        proc = subprocess.Popen(
            args,
            cwd=str(cwd),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
            creationflags=base_flags,
        )
        helper_pid = int(getattr(proc, "pid", 0) or 0)
        if helper_pid <= 0:
            raise OSError("Detached update helper did not return a valid PID.")
        return helper_pid

    def _launch_installer_and_exit(
        self,
        installer_path: Path,
        on_exit: Callable[[], None] | None = None,
    ) -> None:
        ident = load_app_identity()
        app_name = str(ident.get("app_name") or "BonsAI")
        pid = os.getpid()
        if not installer_path.is_file() or installer_path.stat().st_size <= 0:
            msg = f"Installer file missing or empty: {installer_path}"
            _log_update(f"ERROR: {msg}")
            raise OSError(msg)
        size = installer_path.stat().st_size
        _log_update(
            f"Preparing detached update helper for {app_name} "
            f"(platform={sys.platform}, pid={pid}, asset={installer_path.name}, size={size} bytes)"
        )

        if sys.platform == "win32":
            if installer_path.suffix.lower() != ".exe":
                msg = f"Unexpected Windows installer extension: {installer_path.name}"
                _log_update(f"ERROR: {msg}")
                raise OSError(msg)
            cmd_path = self._build_windows_update_cmd(installer_path, pid)
            helper_pid = self._spawn_detached_windows(["cmd.exe", "/c", str(cmd_path)], cwd=installer_path.parent)
            if helper_pid <= 0:
                msg = f"Failed to spawn detached Windows update helper (invalid pid={helper_pid})."
                _log_update(f"ERROR: {msg}")
                raise OSError(msg)
            _log_update(f"Spawned Windows update helper: {cmd_path} (helper_pid={helper_pid})")
        elif sys.platform == "darwin":
            self._launch_macos_updater(installer_path, app_name, pid)
        else:
            self._launch_linux_updater(installer_path, app_name, pid)

        # Give the HTTP response a brief moment to flush before exiting cleanly
        def _delayed_exit() -> None:
            time.sleep(0.8)
            _log_update("Exiting old BonsAI process so updater can install and relaunch.")
            if on_exit is not None:
                on_exit()
            else:
                os._exit(0)

        threading.Thread(target=_delayed_exit, name="bonsai-update-exit", daemon=True).start()

    def _launch_macos_updater(self, dmg_path: Path, app_name: str, pid: int) -> None:
        """Spawn a detached shell script on macOS to mount DMG, replace .app, and relaunch."""
        log_path = get_update_log_path()
        app_bundle = f"{app_name}.app"
        target_app = Path("/Applications") / app_bundle
        if getattr(sys, "frozen", False):
            exe_parent = Path(sys.executable).resolve()
            for p in exe_parent.parents:
                if p.name.endswith(".app"):
                    target_app = p
                    break

        script_path = dmg_path.parent / "run_bonsai_update_macos.sh"
        script = f"""#!/bin/sh
LOG="{log_path}"
DMG="{dmg_path}"
TARGET_APP="{target_app}"
APP_BUNDLE="{app_bundle}"
OLDPID="{pid}"
echo "[$(date -u +%FT%TZ)] macOS helper started, waiting for PID $OLDPID" >> "$LOG"
while kill -0 "$OLDPID" 2>/dev/null; do
  sleep 0.3
done
MNT="$(mktemp -d /tmp/bonsai-mnt.XXXXXX)"
if hdiutil attach -nobrowse -readonly -mountpoint "$MNT" "$DMG" >> "$LOG" 2>&1; then
  if [ -d "$MNT/$APP_BUNDLE" ]; then
    rm -rf "$TARGET_APP"
    cp -R "$MNT/$APP_BUNDLE" "$TARGET_APP" >> "$LOG" 2>&1
    xattr -cr "$TARGET_APP" >> "$LOG" 2>&1 || true
  fi
  hdiutil detach "$MNT" -quiet >> "$LOG" 2>&1 || true
fi
rmdir "$MNT" 2>/dev/null || true
echo "[$(date -u +%FT%TZ)] Relaunching $TARGET_APP" >> "$LOG"
open -n "$TARGET_APP" >> "$LOG" 2>&1 || true
rm -f "$DMG" "$0"
"""
        script_path.write_text(script, encoding="utf-8")
        try:
            script_path.chmod(0o755)
        except OSError:
            pass
        subprocess.Popen(
            ["nohup", "sh", str(script_path)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
            start_new_session=True,
        )
        _log_update(f"Spawned macOS update helper: {script_path} -> {target_app}")

    def _launch_linux_updater(self, tar_path: Path, app_name: str, pid: int) -> None:
        """Spawn a detached shell script on Linux to extract tar.gz, chmod +x, and relaunch."""
        log_path = get_update_log_path()
        install_root = Path(sys.executable).resolve().parent.parent if getattr(sys, "frozen", False) else Path.home() / ".local" / "share" / app_name
        bin_path = install_root / app_name / app_name
        script_path = tar_path.parent / "run_bonsai_update_linux.sh"
        script = f"""#!/bin/sh
LOG="{log_path}"
ARCHIVE="{tar_path}"
INSTALL_ROOT="{install_root}"
BIN_PATH="{bin_path}"
OLDPID="{pid}"
echo "[$(date -u +%FT%TZ)] Linux helper started, waiting for PID $OLDPID" >> "$LOG"
while kill -0 "$OLDPID" 2>/dev/null; do
  sleep 0.3
done
mkdir -p "$INSTALL_ROOT"
tar -xzf "$ARCHIVE" -C "$INSTALL_ROOT" >> "$LOG" 2>&1 || true
chmod +x "$BIN_PATH" >> "$LOG" 2>&1 || true
echo "[$(date -u +%FT%TZ)] Relaunching $BIN_PATH" >> "$LOG"
nohup "$BIN_PATH" >/dev/null 2>&1 &
rm -f "$ARCHIVE" "$0"
"""
        script_path.write_text(script, encoding="utf-8")
        try:
            script_path.chmod(0o755)
        except OSError:
            pass
        subprocess.Popen(
            ["nohup", "sh", str(script_path)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
            start_new_session=True,
        )
        _log_update(f"Spawned Linux update helper: {script_path} -> {bin_path}")

    def _open_downloaded_asset(self, target_path: Path) -> str:
        """Open the downloaded .dmg on macOS or containing Downloads folder on Linux."""
        if sys.platform == "darwin":
            try:
                subprocess.Popen(["open", str(target_path)])
            except OSError:
                pass
            return "Aggiornamento scaricato e aperto: trascina BonsAI nella cartella Applicazioni per completare."
        # Linux: open the Downloads folder safely if xdg-open is available
        try:
            subprocess.Popen(["xdg-open", str(target_path.parent)])
        except OSError:
            pass
        return "Pacchetto scaricato in Download. Estrai l'archivio per aggiornare BonsAI."

    def start_download_and_install(
        self,
        download_url: str | None = None,
        asset_name: str | None = None,
        *,
        on_exit: Callable[[], None] | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            if self._state["status"] == "downloading":
                return {
                    "ok": True,
                    "started": False,
                    "status": "downloading",
                    "message": "Download already in progress.",
                    "download_url": self._state["download_url"],
                    "fallback_required": False,
                }

        url = (download_url or (self._last_check or {}).get("download_url") or "").strip()
        name = (asset_name or (self._last_check or {}).get("asset_name") or "").strip()

        if not url or not name:
            latest = self.check()
            url = str(latest.get("download_url") or url)
            name = str(latest.get("asset_name") or name)

        if not url or not name:
            msg = "Nessun asset compatibile trovato per questo sistema operativo."
            self._set_state(status="error", error=msg, message=msg, fallback_required=True)
            return {
                "ok": False,
                "started": False,
                "status": "error",
                "message": msg,
                "download_url": url,
                "fallback_required": True,
            }

        safe_name = Path(name).name
        self._set_state(
            status="downloading",
            progress=0,
            downloaded_bytes=0,
            total_bytes=0,
            asset_name=safe_name,
            download_url=url,
            message="",
            error="",
            fallback_required=False,
        )

        def _worker() -> None:
            try:
                if sys.platform == "win32" and safe_name.lower().endswith(".exe"):
                    tmp_dir = Path(tempfile.mkdtemp(prefix="bonsai-update-"))
                    target_path = tmp_dir / safe_name
                    self._download_file(url, target_path)
                    self._set_state(
                        status="ready",
                        progress=100,
                        message="Download completato. BonsAI si riavvierà per completare l'aggiornamento.",
                        error="",
                        fallback_required=False,
                    )
                    self._launch_installer_and_exit(target_path, on_exit=on_exit)
                elif sys.platform == "darwin" and safe_name.lower().endswith(".dmg") and getattr(sys, "frozen", False):
                    tmp_dir = Path(tempfile.mkdtemp(prefix="bonsai-update-"))
                    target_path = tmp_dir / safe_name
                    self._download_file(url, target_path)
                    self._set_state(
                        status="ready",
                        progress=100,
                        message="Download completato. BonsAI si riavvierà per completare l'aggiornamento.",
                        error="",
                        fallback_required=False,
                    )
                    self._launch_installer_and_exit(target_path, on_exit=on_exit)
                elif sys.platform.startswith("linux") and safe_name.lower().endswith(".tar.gz") and getattr(sys, "frozen", False):
                    tmp_dir = Path(tempfile.mkdtemp(prefix="bonsai-update-"))
                    target_path = tmp_dir / safe_name
                    self._download_file(url, target_path)
                    self._set_state(
                        status="ready",
                        progress=100,
                        message="Download completato. BonsAI si riavvierà per completare l'aggiornamento.",
                        error="",
                        fallback_required=False,
                    )
                    self._launch_installer_and_exit(target_path, on_exit=on_exit)
                else:
                    downloads_dir = Path.home() / "Downloads"
                    downloads_dir.mkdir(parents=True, exist_ok=True)
                    target_path = downloads_dir / safe_name
                    self._download_file(url, target_path)
                    done_msg = self._open_downloaded_asset(target_path)
                    self._set_state(
                        status="completed",
                        progress=100,
                        message=done_msg,
                        error="",
                        fallback_required=False,
                    )
            except Exception as exc:  # noqa: BLE001 - report clean fallback to UI
                self._set_state(
                    status="error",
                    error=str(exc),
                    message=str(exc),
                    download_url=url,
                    asset_name=safe_name,
                    fallback_required=True,
                )

        self._worker = threading.Thread(target=_worker, name="bonsai-update-dl", daemon=True)
        self._worker.start()
        return {
            "ok": True,
            "started": True,
            "status": "downloading",
            "message": "Downloading update...",
            "download_url": url,
            "asset_name": safe_name,
            "fallback_required": False,
        }


updater = UpdateManager()
