"""Unit tests for BonsAI SemVer updater, channel rules, and skipped_version persistence."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from bonsai.server import app
from bonsai.settings import load_settings, save_settings, set_skipped_version
from bonsai.updater import (
    compare_semver,
    load_version_info,
    parse_semver,
    select_latest_release,
)


class SemVerAndChannelTests(unittest.TestCase):
    def test_parse_and_compare_semver(self) -> None:
        self.assertIsNotNone(parse_semver("v0.2.4-beta.1"))
        self.assertEqual(compare_semver("0.2.3", "0.2.3"), 0)
        self.assertEqual(compare_semver("0.2.3", "0.2.4"), -1)
        self.assertEqual(compare_semver("0.2.4", "0.2.4-beta.1"), 1)
        self.assertEqual(compare_semver("0.2.4-beta.2", "0.2.4-beta.1"), 1)
        self.assertEqual(compare_semver("0.2.4-beta.10", "0.2.4-beta.2"), 1)
        self.assertEqual(compare_semver("1.0.0", "0.9.9"), 1)

    def test_stable_channel_ignores_prereleases(self) -> None:
        releases = [
            {
                "tag_name": "v0.3.0-beta.1",
                "prerelease": True,
                "body": "Beta preview",
                "assets": [{"name": "BonsAI-Setup.exe", "browser_download_url": "https://example.com/beta.exe"}],
            },
            {
                "tag_name": "v0.2.5",
                "prerelease": False,
                "body": "- Bug fixes\n- Faster startup",
                "published_at": "2026-12-26T12:00:00Z",
                "assets": [{"name": "BonsAI-Setup.exe", "browser_download_url": "https://example.com/stable.exe"}],
            },
        ]
        res = select_latest_release(releases, current_version="0.2.3", channel="stable", platform="win32")
        self.assertTrue(res["update_available"])
        self.assertEqual(res["latest_version"], "0.2.5")
        self.assertEqual(res["asset_name"], "BonsAI-Setup.exe")
        self.assertEqual(res["download_url"], "https://example.com/stable.exe")

    def test_beta_channel_only_sees_beta_prereleases(self) -> None:
        releases = [
            {
                "tag_name": "v0.2.4-beta.2",
                "prerelease": True,
                "body": "Beta 2",
                "assets": [{"name": "BonsAI-Beta-Setup.exe", "browser_download_url": "https://example.com/b2.exe"}],
            },
            {
                "tag_name": "v0.2.4",
                "prerelease": False,
                "body": "Stable 0.2.4",
                "assets": [{"name": "BonsAI-Setup.exe", "browser_download_url": "https://example.com/s.exe"}],
            },
        ]
        res = select_latest_release(releases, current_version="0.2.4-beta.1", channel="beta", platform="win32")
        self.assertTrue(res["update_available"])
        self.assertEqual(res["latest_version"], "0.2.4-beta.2")
        self.assertEqual(res["asset_name"], "BonsAI-Beta-Setup.exe")
        self.assertEqual(res["download_url"], "https://example.com/b2.exe")

        # Already on latest beta: newer stable must NOT trigger a loop
        res_current = select_latest_release(releases, current_version="0.2.4-beta.2", channel="beta", platform="win32")
        self.assertFalse(res_current["update_available"])

    def test_skipped_version_suppresses_update(self) -> None:
        releases = [
            {
                "tag_name": "v0.2.5",
                "prerelease": False,
                "body": "Minor update",
                "assets": [{"name": "BonsAI-Setup.exe", "browser_download_url": "https://example.com/025.exe"}],
            }
        ]
        res = select_latest_release(
            releases,
            current_version="0.2.3",
            channel="stable",
            platform="win32",
            skipped_version="0.2.5",
        )
        self.assertFalse(res["update_available"])
        self.assertTrue(res["skipped"])
        self.assertEqual(res["latest_version"], "0.2.5")

    def test_settings_preserves_language_and_skipped_version(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            save_settings("it", path=path)
            set_skipped_version("v0.2.5", path=path)
            cfg = load_settings(path=path)
            self.assertEqual(cfg["language"], "it")
            self.assertEqual(cfg["skipped_version"], "0.2.5")
            # Updating language later keeps skipped_version intact
            save_settings("en", path=path)
            cfg2 = load_settings(path=path)
            self.assertEqual(cfg2["language"], "en")
            self.assertEqual(cfg2["skipped_version"], "0.2.5")

    def test_load_version_info_from_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vfile = Path(tmp) / "version.json"
            vfile.write_text(json.dumps({"version": "0.3.0-beta.1", "channel": "beta"}), encoding="utf-8")
            info = load_version_info(path=vfile)
            self.assertEqual(info["version"], "0.3.0-beta.1")
            self.assertEqual(info["channel"], "beta")

    def test_api_update_endpoints(self) -> None:
        client = TestClient(app)
        status_resp = client.get("/api/update/status")
        self.assertEqual(status_resp.status_code, 200)
        self.assertIn("status", status_resp.json())
        self.assertIn("progress", status_resp.json())

        fake_check = {
            "update_available": False,
            "current_version": "0.2.4-beta.1",
            "latest_version": "0.2.4-beta.1",
            "channel": "beta",
            "release_notes": "",
            "download_url": "",
            "asset_name": "",
            "published_at": "",
            "skipped": False,
        }
        with patch("bonsai.server.updater.check", return_value=fake_check):
            resp = client.get("/api/update/check")
            self.assertEqual(resp.status_code, 200)
            self.assertFalse(resp.json()["update_available"])

    def test_beta_channel_ignores_stable_and_mismatched_prereleases(self) -> None:
        releases = [
            # Higher version stable release must ALWAYS be ignored on beta channel
            {
                "tag_name": "v0.2.17",
                "prerelease": False,
                "body": "Newer stable",
                "assets": [{"name": "BonsAI-Setup.exe", "browser_download_url": "https://example.com/s17.exe"}],
            },
            # prerelease=True WITHOUT -beta in tag must be ignored
            {
                "tag_name": "v0.2.18-rc.1",
                "prerelease": True,
                "body": "Non-beta prerelease",
                "assets": [{"name": "BonsAI-Setup.exe", "browser_download_url": "https://example.com/rc1.exe"}],
            },
            # -beta in tag WITH prerelease=False must be ignored
            {
                "tag_name": "v0.2.12-beta.11",
                "prerelease": False,
                "body": "Non-prerelease beta tag",
                "assets": [{"name": "BonsAI-Beta-Setup.exe", "browser_download_url": "https://example.com/bad.exe"}],
            },
            # Valid beta prerelease
            {
                "tag_name": "v0.2.12-beta.10",
                "prerelease": True,
                "body": "Valid beta 10",
                "assets": [{"name": "BonsAI-Beta-Setup.exe", "browser_download_url": "https://example.com/b10.exe"}],
            },
        ]
        res = select_latest_release(releases, current_version="0.2.12-beta.9", channel="beta", platform="win32")
        self.assertTrue(res["update_available"])
        self.assertEqual(res["latest_version"], "0.2.12-beta.10")
        self.assertEqual(res["tag_name"], "v0.2.12-beta.10")
        self.assertEqual(res["asset_name"], "BonsAI-Beta-Setup.exe")
        self.assertEqual(res["download_url"], "https://example.com/b10.exe")

        # When only a higher stable release exists, beta stays idle
        res_only_stable = select_latest_release(
            [releases[0]],
            current_version="0.2.12-beta.10",
            channel="beta",
            platform="win32",
        )
        self.assertFalse(res_only_stable["update_available"])
        self.assertEqual(res_only_stable["asset_name"], "")
        self.assertEqual(res_only_stable["download_url"], "")

    def test_beta_channel_never_falls_back_to_stable_asset(self) -> None:
        releases = [
            {
                "tag_name": "v0.2.12-beta.10",
                "prerelease": True,
                "html_url": "https://github.com/AntonelloManenti/BonsAI/releases/tag/v0.2.12-beta.10",
                "body": "Beta missing beta exe",
                "assets": [
                    {"name": "BonsAI-Setup.exe", "browser_download_url": "https://example.com/BonsAI-Setup.exe"},
                ],
            }
        ]
        res = select_latest_release(releases, current_version="0.2.12-beta.9", channel="beta", platform="win32")
        self.assertFalse(res["update_available"])
        self.assertTrue(res["missing_beta_asset"])
        self.assertEqual(res["asset_name"], "")
        self.assertEqual(res["download_url"], "")

    def test_beta_channel_rejects_releases_latest_endpoint(self) -> None:
        from bonsai.updater import UpdateManager

        mgr = UpdateManager()
        with tempfile.TemporaryDirectory() as tmp:
            vfile = Path(tmp) / "version.json"
            vfile.write_text(json.dumps({"version": "0.2.12-beta.9", "channel": "beta"}), encoding="utf-8")
            settings_path = Path(tmp) / "settings.json"
            res = mgr.check(
                version_file=vfile,
                settings_path=settings_path,
                api_url="https://api.github.com/repos/AntonelloManenti/BonsAI/releases/latest",
            )
            self.assertFalse(res["update_available"])
            self.assertIn("/releases/latest", res["error"])

    def test_beta_download_blocks_non_beta_asset(self) -> None:
        from bonsai.updater import UpdateManager

        mgr = UpdateManager()
        with patch(
            "bonsai.updater.load_app_identity",
            return_value={"channel": "beta", "is_beta": True, "app_name": "BonsAI Beta"},
        ):
            res = mgr.start_download_and_install(
                download_url="https://example.com/BonsAI-Setup.exe",
                asset_name="BonsAI-Setup.exe",
            )
        self.assertFalse(res["ok"])
        self.assertFalse(res["started"])
        self.assertEqual(res["status"], "error")

    def test_windows_update_cmd_uses_exact_pid_and_bounded_wait(self) -> None:
        from bonsai.updater import UpdateManager

        mgr = UpdateManager()
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch(
                "bonsai.updater.load_app_identity",
                return_value={"channel": "beta", "is_beta": True, "app_name": "BonsAI Beta", "data_dir_name": "BonsAI-Beta"},
            ),
            patch(
                "bonsai.updater.get_update_log_path",
                return_value=Path(tmp) / "BonsAI-Beta" / "update.log",
            ),
            patch(
                "bonsai.updater.get_inno_update_log_path",
                return_value=Path(tmp) / "BonsAI-Beta" / "inno_update.log",
            ),
        ):
            expected_log = Path(tmp) / "BonsAI-Beta" / "update.log"
            expected_inno_log = Path(tmp) / "BonsAI-Beta" / "inno_update.log"
            inst = Path(tmp) / "BonsAI-Beta-Setup.exe"
            inst.write_bytes(b"fake-beta-installer")
            install_dir = Path(tmp) / "Programs" / "BonsAI Beta"
            cmd_path = mgr._build_windows_update_cmd(
                inst,
                pid=32084,
                max_wait_seconds=18,
                channel="beta",
                install_dir=install_dir,
                script_dir=Path(tmp),
            )
            self.assertEqual(cmd_path.name, "bonsai_beta_update_32084.cmd")
            text = cmd_path.read_text(encoding="utf-8")
            self.assertNotIn("find /I", text)
            self.assertNotIn("timeout /t", text)
            self.assertIn("MAX_TRIES=18", text)
            self.assertIn("/FO CSV /NH", text)
            self.assertIn('if /i "%%~A"=="%OLDPID%"', text)
            self.assertIn("ping -n 2 127.0.0.1", text)
            self.assertIn('start /wait "" "%INST%" /SILENT /SUPPRESSMSGBOXES /NORESTART /CLOSEAPPLICATIONS /RESTARTAPPLICATIONS /LOG="%INNO_LOG%"', text)
            self.assertIn(f'set "LOG={expected_log}"', text)
            self.assertIn(f'set "INNO_LOG={expected_inno_log}"', text)
            self.assertIn('set "APP_EXE_NAME=BonsAI Beta.exe"', text)
            self.assertIn('start "" "%APP_EXE%"', text)
            self.assertIn('Installer exit code: %RC%', text)
            self.assertIn('del /f /q "%~f0"', text)

            # Verify exact CRLF line endings (no CR CR LF)
            raw = cmd_path.read_bytes()
            self.assertNotIn(b"\r\r\n", raw)
            self.assertIn(b"\r\n", raw)
            self.assertTrue(raw.endswith(b"\r\n"))

            # Verify no unescaped '(' or ')' inside echo lines within parenthesized if (...) blocks
            depth = 0
            for line in text.splitlines():
                stripped = line.strip()
                low = stripped.lower()
                if depth > 0 and low.startswith("echo "):
                    msg = stripped.split(">>", 1)[0]
                    # Strip ^-escaped parens before checking
                    unescaped = msg.replace("^(", "").replace("^)", "")
                    self.assertNotIn("(", unescaped, f"Unescaped '(' inside if block: {stripped}")
                    self.assertNotIn(")", unescaped, f"Unescaped ')' inside if block: {stripped}")
                if low.startswith(("if ", "for ", "else (")) and stripped.endswith("("):
                    depth += 1
                elif stripped.startswith(") else ("):
                    pass
                elif stripped == ")":
                    depth = max(0, depth - 1)

    def test_windows_update_cmd_syntax_with_cmd_exe(self) -> None:
        import subprocess
        import sys
        from bonsai.updater import UpdateManager

        if sys.platform != "win32":
            self.skipTest("Windows-only cmd.exe syntax check")

        mgr = UpdateManager()
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch(
                "bonsai.updater.load_app_identity",
                return_value={"channel": "beta", "is_beta": True, "app_name": "BonsAI Beta", "data_dir_name": "BonsAI-Beta"},
            ),
            patch(
                "bonsai.updater.get_update_log_path",
                return_value=Path(tmp) / "update.log",
            ),
            patch(
                "bonsai.updater.get_inno_update_log_path",
                return_value=Path(tmp) / "inno_update.log",
            ),
        ):
            inst = Path(tmp) / "BonsAI-Beta-Setup.exe"
            inst.write_bytes(b"fake-beta-installer")
            cmd_path = mgr._build_windows_update_cmd(
                inst,
                pid=999999,
                max_wait_seconds=15,
                channel="beta",
                install_dir=Path(tmp) / "missing_install_dir",
                script_dir=Path(tmp),
            )
            # Build a safe instant dry-run copy that executes the real if (...) blocks in cmd.exe
            # without spawning tasklist, ping, start, or del.
            lines = cmd_path.read_text(encoding="utf-8", newline="").splitlines()
            dry_lines: list[str] = []
            in_skipped_for = False
            for line in lines:
                s = line.strip().lower()
                if in_skipped_for:
                    if s == ")":
                        dry_lines.append("rem " + line)
                        in_skipped_for = False
                    elif s == 'if /i "%%~a"=="%oldpid%" set "pid_found=1"':
                        dry_lines.append('set "PID_FOUND=1"')
                    else:
                        dry_lines.append("rem " + line)
                    continue
                if s.startswith("for /f ") and "tasklist" in s:
                    dry_lines.append("rem " + line)
                    in_skipped_for = True
                elif (
                    s.startswith("start ")
                    or s.startswith("del /f /q")
                    or s.startswith("ping ")
                    or s.startswith("tasklist ")
                ):
                    dry_lines.append("rem " + line)
                else:
                    dry_lines.append(line)
            dry_path = Path(tmp) / "dry_run_syntax.cmd"
            dry_text = (
                "\r\n".join(dry_lines).replace("set /a TRIES=0", "set /a TRIES=15")
                + "\r\nexit /b 0\r\n"
            )
            dry_path.write_bytes(dry_text.encode("utf-8"))
            res = subprocess.run(
                ["cmd.exe", "/c", str(dry_path)],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            self.assertEqual(res.returncode, 0, f"cmd.exe failed: stdout={res.stdout!r} stderr={res.stderr!r}")
            self.assertNotIn("was unexpected at this time", res.stderr.lower())

    def test_spawn_detached_windows_passes_create_no_window_and_returns_pid(self) -> None:
        import subprocess
        from unittest.mock import MagicMock
        from bonsai.updater import UpdateManager

        mgr = UpdateManager()
        fake_proc = MagicMock()
        fake_proc.pid = 4242
        with tempfile.TemporaryDirectory() as tmp:
            with patch("bonsai.updater.subprocess.Popen", return_value=fake_proc) as popen_mock:
                with (
                    patch.object(subprocess, "CREATE_NO_WINDOW", 0x08000000, create=True),
                    patch.object(subprocess, "DETACHED_PROCESS", 0x00000008, create=True),
                    patch.object(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200, create=True),
                ):
                    proc = mgr._spawn_detached_windows(["cmd.exe", "/c", "echo"], cwd=Path(tmp))
                self.assertEqual(proc.pid, 4242)
                self.assertTrue(popen_mock.called)
                kwargs = popen_mock.call_args.kwargs
                self.assertTrue(kwargs["creationflags"] & 0x08000000)
                self.assertTrue(kwargs["creationflags"] & 0x00000008)
                self.assertTrue(kwargs["creationflags"] & 0x00000200)
                self.assertEqual(kwargs["stdin"], subprocess.DEVNULL)
                self.assertEqual(kwargs["stdout"], subprocess.DEVNULL)
                self.assertEqual(kwargs["stderr"], subprocess.DEVNULL)
                self.assertTrue(kwargs["close_fds"])

    def test_uninstall_endpoint_enabled_for_beta_and_stable(self) -> None:
        client = TestClient(app)
        with (
            patch(
                "bonsai.server.load_app_identity",
                return_value={"channel": "beta", "is_beta": True, "app_name": "BonsAI Beta"},
            ),
            patch("bonsai.server.sys.platform", "win32"),
            patch("bonsai.server._find_windows_uninstaller", return_value=None),
        ):
            resp = client.post("/api/system/uninstall")
            self.assertEqual(resp.status_code, 200)
            body = resp.json()
            self.assertTrue(body["ok"])
            self.assertTrue(body["manual_required"])
            self.assertIn("BonsAI Beta", body["message"])
            self.assertIn("BonsAI Stabile", body["message"])

        with (
            patch(
                "bonsai.server.load_app_identity",
                return_value={"channel": "stable", "is_beta": False, "app_name": "BonsAI"},
            ),
            patch("bonsai.server.sys.platform", "win32"),
            patch("bonsai.server._find_windows_uninstaller", return_value=None),
        ):
            resp = client.post("/api/system/uninstall")
            self.assertEqual(resp.status_code, 200)
            self.assertTrue(resp.json()["ok"])
            self.assertTrue(resp.json()["manual_required"])


if __name__ == "__main__":
    unittest.main()
