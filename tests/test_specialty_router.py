"""Unit tests for the Specialist-First auto-extensible router.

Runs purely offline without starting Ollama or touching user data.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from bonsai.detection.home_router import build_system_prompt, run_home_request
from bonsai.detection.specialty_router import (
    DEFAULT_REPEAT_PENALTY,
    SPECIALTY_REGISTRY,
    USE_CASE_REGISTRY,
    classify_model,
    collect_local_system_context,
    resolve_use_case_spec,
    select_specialist_model,
)

ROOT = Path(__file__).resolve().parent.parent


def _extract_home_activity_ids() -> list[str]:
    home_js = (ROOT / "ui" / "sections" / "home" / "home.js").read_text(encoding="utf-8")
    match = re.search(r"const DEFAULT_ACTIVITIES = \[(.*?)\];", home_js, re.S)
    if not match:
        raise AssertionError("Could not locate DEFAULT_ACTIVITIES in ui/sections/home/home.js")
    return re.findall(r"id:\s*'([^']+)'", match.group(1))


class SpecialtyRouterTests(unittest.TestCase):
    def test_all_real_home_activities_are_registered(self) -> None:
        real_ids = _extract_home_activity_ids()
        self.assertEqual(len(real_ids), 14)
        for act_id in real_ids:
            self.assertIn(act_id, USE_CASE_REGISTRY, f"Missing use case in USE_CASE_REGISTRY: {act_id}")
            pref = USE_CASE_REGISTRY[act_id]["preferred_specialty"]
            self.assertIn(pref, SPECIALTY_REGISTRY, f"Invalid specialty '{pref}' for {act_id}")

    def test_optimize_pc_excludes_coder_even_if_only_model(self) -> None:
        models = [
            {"name": "qwen2.5-coder:1.5b", "runtime_id": "ollama", "disk_gb": 1.0, "loaded_in_ram": True},
        ]
        profile = {"memory": {"total_gb": 16.0, "available_gb": 8.0}, "gpu": {"name": "Intel UHD"}}
        spec = resolve_use_case_spec("optimize_pc")
        self.assertTrue(spec["needs_local_context"])
        decision = select_specialist_model(spec, managed_models=models, profile_dict=profile)
        self.assertIsNone(decision["selected"])
        self.assertTrue(decision["specialist_missing"])
        self.assertEqual(decision["specialty"], "system_helper")

    def test_optimize_pc_injects_real_local_context_and_forbids_disk_actions(self) -> None:
        profile = {
            "memory": {"total_gb": 16.0, "used_gb": 9.0, "available_gb": 7.0},
            "disk": {"free_gb": 120.5},
            "cpu": {"model": "Test CPU"},
            "gpu": {"name": "Intel Iris Xe"},
        }
        status_snap = {
            "services": [{"id": "ollama", "label": "Ollama", "running": True}],
            "loaded_models": [{"name": "gemma2:2b"}],
        }
        ctx = collect_local_system_context(profile, status_snap, top_n=3)
        self.assertIn("DATI REALI DEL PC", ctx["prompt_block"])
        self.assertIn("NON promettere azioni dirette sul disco", ctx["prompt_block"])
        self.assertEqual(ctx["running_engines"], ["Ollama"])
        self.assertEqual(ctx["loaded_models"], ["gemma2:2b"])
        spec = resolve_use_case_spec("optimize_pc")
        prompt = build_system_prompt(spec, system_context=ctx)
        self.assertIn("gemma2:2b", prompt)
        self.assertIn("NON promettere", prompt)

    def test_code_tasks_select_coder_specialist(self) -> None:
        models = [
            {"name": "gemma2:2b", "runtime_id": "ollama", "disk_gb": 1.6, "loaded_in_ram": False},
            {"name": "qwen2.5-coder:1.5b", "runtime_id": "ollama", "disk_gb": 1.0, "loaded_in_ram": False},
        ]
        profile = {"memory": {"total_gb": 16.0, "available_gb": 8.0}, "gpu": {"name": "CPU"}}
        for act_id in ("write_debug_code", "generate_queries"):
            spec = resolve_use_case_spec(act_id)
            decision = select_specialist_model(spec, managed_models=models, profile_dict=profile)
            self.assertIsNotNone(decision["selected"])
            self.assertEqual(decision["selected"]["name"], "qwen2.5-coder:1.5b")
            self.assertEqual(decision["selected"]["specialty"], "coder")

    def test_ocr_vision_and_asr_require_dedicated_specialists(self) -> None:
        models = [
            {"name": "gemma2:2b", "runtime_id": "ollama", "disk_gb": 1.6, "loaded_in_ram": False},
            {"name": "qwen2.5-coder:1.5b", "runtime_id": "ollama", "disk_gb": 1.0, "loaded_in_ram": False},
        ]
        profile = {"memory": {"total_gb": 16.0, "available_gb": 8.0}}

        for act_id, expected_spec in (
            ("ocr_photo_text", "ocr"),
            ("describe_images", "vision"),
            ("transcribe_meetings", "asr"),
            ("create_minutes", "asr"),
        ):
            spec = resolve_use_case_spec(act_id)
            self.assertEqual(spec["preferred_specialty"], expected_spec)
            decision = select_specialist_model(spec, managed_models=models, profile_dict=profile)
            self.assertIsNone(decision["selected"], f"{act_id} must not accept unrelated models")
            self.assertTrue(decision["specialist_missing"])
            self.assertEqual(decision["catalog_filter"]["specialty"], expected_spec)

        self.assertEqual(USE_CASE_REGISTRY["create_minutes"]["secondary_specialty"], "summarize")

        # Standalone PaddleOCR model is recognized as OCR specialist
        ocr_cls = classify_model(
            {"name": "ch_PP-OCRv4_det_infer.pdmodel", "path": "C:/PaddleOCR/det.pdmodel", "runtime_id": "standalone"}
        )
        self.assertEqual(ocr_cls["specialty"], "ocr")
        self.assertTrue(ocr_cls["is_specialist"])
        self.assertFalse(ocr_cls["runnable_in_chat"])

    def test_future_use_case_declared_specialty_auto_resolves(self) -> None:
        models = [
            {"name": "gemma2:2b", "runtime_id": "ollama", "disk_gb": 1.6, "loaded_in_ram": False},
            {"name": "qwen2.5-coder:1.5b", "runtime_id": "ollama", "disk_gb": 1.0, "loaded_in_ram": False},
        ]
        profile = {"memory": {"total_gb": 16.0, "available_gb": 8.0}}
        spec = resolve_use_case_spec(
            "future_sql_wizard",
            title="Assistente SQL",
            description="Crea query complesse",
            preferred_specialty="coder",
        )
        self.assertTrue(spec["auto_resolved"])
        self.assertFalse(spec["fallback_classification"])
        decision = select_specialist_model(spec, managed_models=models, profile_dict=profile)
        self.assertEqual(decision["selected"]["name"], "qwen2.5-coder:1.5b")

    def test_future_use_case_without_specialty_uses_keyword_classifier(self) -> None:
        spec = resolve_use_case_spec(
            "new_privacy_card",
            title="Anonimizza contratti GDPR",
            description="Oscura nomi e dati personali prima di condividere",
        )
        self.assertTrue(spec["auto_resolved"])
        self.assertTrue(spec["fallback_classification"])
        self.assertEqual(spec["preferred_specialty"], "pii")

    def test_low_free_ram_under_1_5_gb_flags_critical(self) -> None:
        models = [
            {"name": "gemma2:2b", "runtime_id": "ollama", "disk_gb": 1.6, "loaded_in_ram": False},
        ]
        profile = {"memory": {"total_gb": 8.0, "available_gb": 1.1}, "gpu": {"name": "Intel UHD"}}
        spec = resolve_use_case_spec("summarize_pdf")
        decision = select_specialist_model(spec, managed_models=models, profile_dict=profile)
        self.assertTrue(decision["low_ram_critical"])
        self.assertEqual(decision["usable_ram_gb"], 0.0)

    def test_run_home_request_sets_repeat_penalty(self) -> None:
        captured: dict = {}

        class DummyResp:
            status_code = 200

            def json(self):
                return {"message": {"content": "Risposta pulita."}}

        class DummyClient:
            def __init__(self, *args, **kwargs):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def post(self, url, json=None):
                captured["url"] = url
                captured["json"] = json
                return DummyResp()

        mock_status = {
            "ready": True,
            "needs_catalog": False,
            "specialty": "writing",
            "specialty_label": "Scrittura",
            "model": {
                "name": "gemma2:2b",
                "runtime_id": "ollama",
                "reason": "Specialista per Scrittura",
            },
            "low_ram_hint": "",
        }
        with patch("bonsai.detection.home_router.get_home_status", return_value=mock_status), \
             patch("bonsai.detection.home_router._ensure_ollama_running", return_value=True), \
             patch("bonsai.detection.home_router.httpx.Client", DummyClient):
            res = run_home_request("Scrivi una email breve", activity_id="rewrite_improve")

        self.assertTrue(res["ok"])
        self.assertEqual(captured["json"]["options"]["repeat_penalty"], DEFAULT_REPEAT_PENALTY)
        self.assertEqual(res["reply"], "Risposta pulita.")


if __name__ == "__main__":
    unittest.main()
