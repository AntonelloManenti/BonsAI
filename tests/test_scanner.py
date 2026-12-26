"""Unit tests for LM Studio guard, Ollama disk manifests, and 5-category scanner."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from bonsai.adapters.ollama import OllamaAdapter
from bonsai.scanner import detect_cloud_api_keys, scan_specialized_models
from bonsai.server import app
from bonsai.services.monitor import _matches_process


class ScannerAndDetectorTests(unittest.TestCase):
    def test_lmstudio_rejects_generic_lms_process(self) -> None:
        self.assertFalse(
            _matches_process("LMS.exe", r"C:\Program Files (x86)\Intel\LMS.exe", "lm-studio", ("lm studio", "lmstudio"))
        )
        self.assertFalse(
            _matches_process("LM Studio.exe", r"C:\OtherApp\LM Studio.exe", "lm-studio", ("lm studio", "lmstudio"))
        )
        self.assertTrue(
            _matches_process("LM Studio.exe", r"C:\Users\u\AppData\Local\LM-Studio\LM Studio.exe", "lm-studio", ("lm studio", "lmstudio"))
        )

    def test_ollama_scans_disk_manifests_offline(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = root / "manifests" / "registry.ollama.ai" / "library" / "qwen2.5" / "3b"
            manifest.parent.mkdir(parents=True, exist_ok=True)
            manifest.write_text(
                json.dumps(
                    {
                        "config": {"size": 1024},
                        "layers": [{"size": 1024 * 1024 * 1024}],
                    }
                ),
                encoding="utf-8",
            )
            adapter = OllamaAdapter()
            with patch.object(adapter, "_models_dir", return_value=root):
                items = adapter._scan_disk_manifests()
            self.assertEqual(len(items), 1)
            self.assertEqual(items[0].name, "qwen2.5:3b")
            self.assertGreaterEqual(items[0].disk_gb, 0.9)

    def test_specialized_scanner_classifies_ocr_and_pii(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ocr_file = root / "paddleocr" / "det_model.onnx"
            pii_file = root / "rizzo_pii" / "detector.onnx"
            tiny_file = root / "tiny.onnx"
            ocr_file.parent.mkdir(parents=True, exist_ok=True)
            pii_file.parent.mkdir(parents=True, exist_ok=True)
            payload = b"0" * (2 * 1024 * 1024)  # 2 MB
            ocr_file.write_bytes(payload)
            pii_file.write_bytes(payload)
            tiny_file.write_bytes(b"small")

            found = scan_specialized_models(custom_dirs=[str(root)])
            cats = {item["category"] for item in found}
            self.assertIn("OCR", cats)
            self.assertIn("Anonimizzazione PII", cats)
            names = {item["filename"] for item in found}
            self.assertNotIn("tiny.onnx", names)

    def test_cloud_keys_never_expose_secret_value(self) -> None:
        secret = "sk-super-secret-value-123456"
        with patch.dict(os.environ, {"OPENAI_API_KEY": secret}, clear=False):
            keys = detect_cloud_api_keys()
        openai_entries = [k for k in keys if k["service"] == "OpenAI"]
        self.assertTrue(len(openai_entries) >= 1)
        serialized = json.dumps(keys)
        self.assertNotIn(secret, serialized)

    def test_inventory_api_returns_five_categories(self) -> None:
        client = TestClient(app)
        resp = client.get("/api/inventory")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        for key in ("text_models", "specialized_models", "runtimes", "ai_apps", "cloud_keys"):
            self.assertIn(key, data)
            self.assertIsInstance(data[key], list)


if __name__ == "__main__":
    unittest.main()
