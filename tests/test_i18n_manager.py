"""Unit tests for optional / on-demand language packs (bonsai.i18n_manager)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from bonsai.i18n_manager import is_language_installed, list_languages, load_language_dict
from bonsai.server import app


class I18nManagerTests(unittest.TestCase):
    def test_english_only_by_default_and_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bundled = root / "bundled"
            user = root / "user"
            bundled.mkdir()
            user.mkdir()
            (bundled / "en.json").write_text(json.dumps({"langName": "English", "tab.explore": "Explore"}), encoding="utf-8")

            self.assertTrue(is_language_installed("en", user_dir=user, bundled_dir=bundled))
            self.assertFalse(is_language_installed("it", user_dir=user, bundled_dir=bundled))

            items = list_languages(user_dir=user, bundled_dir=bundled)
            self.assertEqual(len(items), 11)
            en_item = next(x for x in items if x["code"] == "en")
            it_item = next(x for x in items if x["code"] == "it")
            self.assertTrue(en_item["installed"])
            self.assertFalse(it_item["installed"])

            resolved, data, found = load_language_dict("it", user_dir=user, bundled_dir=bundled)
            self.assertEqual(resolved, "en")
            self.assertFalse(found)
            self.assertEqual(data["langName"], "English")

    def test_user_installed_language_overrides_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bundled = root / "bundled"
            user = root / "user"
            bundled.mkdir()
            user.mkdir()
            (bundled / "en.json").write_text(json.dumps({"langName": "English"}), encoding="utf-8")
            (user / "it.json").write_text(json.dumps({"langName": "Italiano"}), encoding="utf-8")

            resolved, data, found = load_language_dict("it", user_dir=user, bundled_dir=bundled)
            self.assertEqual(resolved, "it")
            self.assertTrue(found)
            self.assertEqual(data["langName"], "Italiano")

    def test_api_i18n_endpoints(self) -> None:
        client = TestClient(app)
        resp = client.get("/api/i18n/languages")
        self.assertEqual(resp.status_code, 200)
        langs = resp.json().get("languages", [])
        self.assertEqual(len(langs), 11)

        dict_resp = client.get("/api/i18n/en.json")
        self.assertEqual(dict_resp.status_code, 200)
        self.assertEqual(dict_resp.json().get("langName"), "English")


if __name__ == "__main__":
    unittest.main()
