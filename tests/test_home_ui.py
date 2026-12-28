"""Unit tests for the modular Home shell, channel separation, and activity sorting."""

from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path

from bonsai.identity import load_app_identity
from bonsai.settings import (
    get_home_activity_stats,
    load_settings,
    record_home_activity_click,
    save_settings,
)

ROOT = Path(__file__).resolve().parent.parent


class HomeAndChannelTests(unittest.TestCase):
    def test_identity_stable_has_no_beta_reference(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vfile = Path(tmp) / "version.json"
            vfile.write_text(
                json.dumps({"version": "0.2.12", "channel": "stable"}),
                encoding="utf-8",
            )
            ident = load_app_identity(path=vfile)
            self.assertFalse(ident["is_beta"])
            self.assertEqual(ident["channel"], "stable")
            self.assertEqual(ident["app_name"], "BonsAI")
            self.assertEqual(ident["window_title"], "BonsAI — v0.2.12")
            self.assertEqual(ident["icon_stem"], "bonsai-icon")
            self.assertNotIn("beta", ident["app_name"].lower())
            self.assertNotIn("beta", ident["window_title"].lower())
            self.assertNotIn("beta", ident["icon_stem"].lower())

    def test_identity_beta_marks_beta_channel(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vfile = Path(tmp) / "version.json"
            vfile.write_text(
                json.dumps({"version": "0.2.12-beta.2", "channel": "beta"}),
                encoding="utf-8",
            )
            ident = load_app_identity(path=vfile)
            self.assertTrue(ident["is_beta"])
            self.assertEqual(ident["channel"], "beta")
            self.assertEqual(ident["app_name"], "BonsAI Beta")
            self.assertEqual(ident["window_title"], "BonsAI Beta — v0.2.12-beta.2")
            self.assertEqual(ident["icon_stem"], "bonsai-icon-beta")

    def test_home_activity_stats_persist_and_preserve_settings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            save_settings("it", path=path, skipped_version="0.9.9", auto_check_updates=False)
            record_home_activity_click("summarize_pdf", timestamp=100.0, path=path)
            record_home_activity_click("summarize_pdf", timestamp=110.0, path=path)
            record_home_activity_click("translate_offline", timestamp=120.0, path=path)

            stats = get_home_activity_stats(path=path)
            self.assertEqual(stats["last_activity_id"], "translate_offline")
            self.assertEqual(stats["stats"]["summarize_pdf"]["use_count"], 2)
            self.assertEqual(stats["stats"]["translate_offline"]["use_count"], 1)

            cfg = load_settings(path=path)
            self.assertEqual(cfg["language"], "it")
            self.assertEqual(cfg["skipped_version"], "0.9.9")
            self.assertFalse(cfg["auto_check_updates"])

    def test_modular_sections_exist_with_required_copy(self) -> None:
        home_js = (ROOT / "ui" / "sections" / "home" / "home.js").read_text(encoding="utf-8")
        my_pc_js = (ROOT / "ui" / "sections" / "my_pc" / "my_pc.js").read_text(encoding="utf-8")
        my_models_js = (ROOT / "ui" / "sections" / "my_models" / "my_models.js").read_text(encoding="utf-8")
        catalog_js = (ROOT / "ui" / "sections" / "catalog" / "catalog.js").read_text(encoding="utf-8")
        shell_js = (ROOT / "ui" / "shell.js").read_text(encoding="utf-8")
        index_html = (ROOT / "index.html").read_text(encoding="utf-8")
        shell_css = (ROOT / "ui" / "shell.css").read_text(encoding="utf-8")

        # Stable default active section is "my_pc" (unlocked, no lock icon)
        self.assertIn("let activeSectionId = 'my_pc';", shell_js)
        self.assertIn("navigate('my_pc');", shell_js)
        self.assertIn('class="nav-item is-active" data-section="my_pc" aria-current="page"', index_html)
        self.assertNotIn("showNotice('Sezione in sviluppo'", shell_js)

        # Live AI monitor box exists in the sidebar
        self.assertIn('id="sidebar-live-monitor"', index_html)
        self.assertIn('/api/system/monitor', shell_js)

        # My PC is operational and unlocked
        self.assertIn("/api/system/report", my_pc_js)
        self.assertIn("Cosa può fare bene questo PC", my_pc_js)
        self.assertIn("Limiti e attenzioni", my_pc_js)

        # Home, My Models, and Catalog use blurred static preview + crisp overlay card (no modal popup)
        for mod_js in (home_js, my_models_js, catalog_js):
            self.assertIn("renderLockedPreview", mod_js)
            self.assertNotIn("lockedMessage:", mod_js)
        self.assertIn("Vai a Il mio PC", shell_js)
        self.assertIn("Scarica l\\'ultima versione Beta", shell_js)
        self.assertIn("https://github.com/AntonelloManenti/BonsAI/releases", shell_js)

        # Sidebar shows lock icons on locked items and zero legacy red active dots
        self.assertEqual(index_html.count('class="nav-item__lock"'), 3)
        self.assertNotIn('class="nav-item__dot"', index_html)
        self.assertNotIn("PC pronto", index_html)
        self.assertNotIn(">BETA<", index_html)
        # Ensure zero hardcoded hex colors in ui/shell.css
        self.assertEqual(re.findall(r"#[0-9A-Fa-f]{3,8}\b", shell_css), [])


if __name__ == "__main__":
    unittest.main()
