"""Unit tests for safe model ownership classification and uninstall blocking."""

from __future__ import annotations

import unittest

from bonsai.detection.models_manager import (
    _locked_message,
    _ollama_repo_url,
    classify_model_ownership,
)


class MyModelsSafetyTests(unittest.TestCase):
    def test_paddleocr_and_appdata_are_locked(self) -> None:
        owned, owner = classify_model_ownership("C:\\Users\\demo\\.paddleocr\\whl\\det.onnx", [])
        self.assertTrue(owned)
        self.assertEqual(owner, "PaddleOCR")

        owned2, owner2 = classify_model_ownership(
            "C:\\Users\\demo\\AppData\\Local\\RizzoApp\\models\\pii.onnx", []
        )
        self.assertTrue(owned2)
        self.assertEqual(owner2, "Rizzo PII")

        owned3, owner3 = classify_model_ownership(
            "/home/demo/.cache/huggingface/hub/models--foo/model.safetensors", []
        )
        self.assertTrue(owned3)
        self.assertIn("Hugging Face", owner3)

    def test_standalone_user_folders_are_unlocked(self) -> None:
        owned, owner = classify_model_ownership("C:\\Users\\demo\\Models\\qwen2.5-3b.gguf", [])
        self.assertFalse(owned)
        self.assertEqual(owner, "")

        owned_custom, _ = classify_model_ownership(
            "D:\\ModelliAI\\custom_model.gguf", ["D:\\ModelliAI"]
        )
        self.assertFalse(owned_custom)

    def test_locked_message_mentions_app_name(self) -> None:
        msg = _locked_message("PaddleOCR")
        self.assertIn("PaddleOCR", msg)
        self.assertIn("non può essere disinstallato da solo", msg)

    def test_ollama_repo_url_generation(self) -> None:
        self.assertEqual(_ollama_repo_url("gemma2:2b"), "https://ollama.com/library/gemma2")
        self.assertEqual(_ollama_repo_url("llama3.2:3b"), "https://ollama.com/library/llama3.2")


if __name__ == "__main__":
    unittest.main()
