"""Unit tests for local settings persistence and Setup -> App language handoff."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from bonsai.settings import DEFAULT_LANGUAGE, load_settings, save_settings


class SettingsTests(unittest.TestCase):
    def test_default_language_is_english(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            cfg = load_settings(path=path)
            self.assertEqual(cfg["language"], DEFAULT_LANGUAGE)
            self.assertEqual(cfg["language"], "en")

    def test_save_and_load_supported_language(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            save_settings("it", path=path)
            cfg = load_settings(path=path)
            self.assertEqual(cfg["language"], "it")

    def test_unsupported_language_falls_back_to_english(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            saved = save_settings("xx", path=path)
            self.assertEqual(saved["language"], "en")
            self.assertEqual(load_settings(path=path)["language"], "en")


if __name__ == "__main__":
    unittest.main()
