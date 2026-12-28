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

    def test_windows_update_cmd_uses_exact_pid_and_bounded_wait(self) -> None:
        from bonsai.updater import UpdateManager

        mgr = UpdateManager()
        with tempfile.TemporaryDirectory() as tmp:
            inst = Path(tmp) / "BonsAI-Setup.exe"
            inst.write_bytes(b"fake")
            cmd_path = mgr._build_windows_update_cmd(inst, pid=32084, max_wait_seconds=12)
            text = cmd_path.read_text(encoding="utf-8")
            self.assertNotIn("find /I", text)
            self.assertNotIn("timeout /t", text)
            self.assertIn("MAX_TRIES=12", text)
            self.assertIn("/FO CSV /NH", text)
            self.assertIn('if /i "%%~A"=="%OLDPID%"', text)
            self.assertIn("ping -n 2 127.0.0.1", text)
            self.assertIn("/SILENT /SUPPRESSMSGBOXES /NORESTART /CLOSEAPPLICATIONS /RESTARTAPPLICATIONS /launch=1", text)
            self.assertIn('del /f /q "%~f0"', text)
            self.assertIn("update.log", text)

    def test_spawn_detached_windows_passes_create_no_window(self) -> None:
        import subprocess
        from bonsai.updater import UpdateManager

        mgr = UpdateManager()
        with tempfile.TemporaryDirectory() as tmp:
            with patch("bonsai.updater.subprocess.Popen") as popen_mock:
                with patch.object(subprocess, "CREATE_NO_WINDOW", 0x08000000, create=True):
                    mgr._spawn_detached_windows(["cmd.exe", "/c", "echo"], cwd=Path(tmp))
                self.assertTrue(popen_mock.called)
                kwargs = popen_mock.call_args.kwargs
                self.assertTrue(kwargs["creationflags"] & 0x08000000)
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
