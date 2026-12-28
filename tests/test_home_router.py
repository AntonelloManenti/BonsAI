"""Unit tests for automatic best-model selection in Home router."""

from __future__ import annotations

import unittest

from bonsai.detection.home_router import select_best_model_for_task


class HomeRouterTests(unittest.TestCase):
    def test_returns_none_when_no_runnable_models(self) -> None:
        self.assertIsNone(select_best_model_for_task("summarize_pdf", managed_models=[], profile_dict={}))

    def test_prefers_coder_model_for_code_task(self) -> None:
        models = [
            {"name": "gemma2:2b", "runtime_id": "ollama", "disk_gb": 1.6, "loaded_in_ram": False},
            {"name": "qwen2.5-coder:1.5b", "runtime_id": "ollama", "disk_gb": 1.0, "loaded_in_ram": False},
        ]
        profile = {"memory": {"total_gb": 16.0}}
        picked = select_best_model_for_task("write_debug_code", managed_models=models, profile_dict=profile)
        self.assertIsNotNone(picked)
        self.assertEqual(picked["name"], "qwen2.5-coder:1.5b")

    def test_prefers_loaded_in_ram_model_for_general_chat(self) -> None:
        models = [
            {"name": "llama3.2:3b", "runtime_id": "ollama", "disk_gb": 2.0, "loaded_in_ram": True},
            {"name": "gemma2:2b", "runtime_id": "ollama", "disk_gb": 1.6, "loaded_in_ram": False},
        ]
        profile = {"memory": {"total_gb": 16.0}}
        picked = select_best_model_for_task(None, managed_models=models, profile_dict=profile)
        self.assertIsNotNone(picked)
        self.assertEqual(picked["name"], "llama3.2:3b")

    def test_avoids_large_model_on_16gb_ram(self) -> None:
        models = [
            {"name": "qwen2.5:14b", "runtime_id": "ollama", "disk_gb": 9.0, "loaded_in_ram": False},
            {"name": "gemma2:2b", "runtime_id": "ollama", "disk_gb": 1.6, "loaded_in_ram": False},
        ]
        profile = {"memory": {"total_gb": 15.7}}
        picked = select_best_model_for_task("summarize_pdf", managed_models=models, profile_dict=profile)
        self.assertIsNotNone(picked)
        self.assertEqual(picked["name"], "gemma2:2b")


if __name__ == "__main__":
    unittest.main()
