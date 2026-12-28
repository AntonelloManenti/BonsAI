"""Unit tests for the declarative runtime/harness registry and strict detector."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from bonsai.adapters.base import BaseRuntimeAdapter, RuntimeAdapter
from bonsai.detection import (
    REGISTRY,
    STANDALONE_EXTENSIONS,
    get_entries_by_category,
    get_entry,
)
from bonsai.detection.detector import (
    _derive_model_display_name,
    _estimate_model_type,
    _scan_generic_model_dir,
    _scan_ollama_manifests,
    build_pc_summary,
)


class DetectionRegistryTests(unittest.TestCase):
    def test_runtime_adapter_alias_matches_base(self) -> None:
        self.assertIs(RuntimeAdapter, BaseRuntimeAdapter)

    def test_registry_has_full_coverage(self) -> None:
        runtimes = get_entries_by_category("runtime")
        harnesses = get_entries_by_category("harness")
        self.assertGreaterEqual(len(REGISTRY), 65)
        self.assertGreaterEqual(len(runtimes), 35)
        self.assertGreaterEqual(len(harnesses), 35)

        ids = [e.id for e in REGISTRY]
        self.assertEqual(len(ids), len(set(ids)), "Duplicate entry IDs in registry")

        for expected in (
            "colibri",
            "ds4",
            "ktransformers",
            "airllm",
            "powerinfer",
            "llama-cpp",
            "mlx",
            "exllamav2",
            "ollama",
            "lm-studio",
            "jan",
            "gpt4all",
            "anythingllm",
            "vllm",
            "sglang",
            "opencode",
            "claude-code",
            "codex-cli",
            "gemini-cli",
            "aider",
            "cline",
            "roo-code",
            "continue-dev",
            "openhands",
            "openclaw",
            "letta",
            "langgraph",
            "pydantic-ai",
            "smolagents",
            "crewai",
            "browser-use",
            "gpt-researcher",
            "livekit-pipecat",
        ):
            self.assertIsNotNone(get_entry(expected), f"Missing entry: {expected}")

    def test_standalone_extensions_cover_required_formats(self) -> None:
        for ext in (".gguf", ".onnx", ".pdmodel", ".safetensors", ".bin", ".pt", ".pth", ".mlmodel", ".exl2"):
            self.assertIn(ext, STANDALONE_EXTENSIONS)

    def test_estimate_model_type_labels(self) -> None:
        self.assertEqual(_estimate_model_type(Path("C:/models/paddleocr/det.onnx")), "OCR")
        self.assertEqual(_estimate_model_type(Path("C:/models/rizzo_pii/model.onnx")), "Privacy / PII")
        self.assertEqual(_estimate_model_type(Path("C:/models/qwen2.5-3b-instruct.gguf")), "Modello testo")

    def test_derive_model_display_name_for_generic_filenames(self) -> None:
        hf_path = Path(
            "C:/Users/demo/.cache/huggingface/hub/"
            "models--PaddlePaddle--PP-OCRv6_small_det_onnx/"
            "snapshots/0123456789abcdef0123456789abcdef/inference.onnx"
        )
        self.assertEqual(_derive_model_display_name(hf_path), "PP-OCRv6 small det")

        rizzo_path = Path("C:/Users/demo/AppData/Local/Rizzo_PII/model.onnx")
        self.assertEqual(_derive_model_display_name(rizzo_path), "Rizzo PII")

        named_path = Path("C:/Users/demo/Models/qwen2.5-3b-instruct.gguf")
        self.assertEqual(_derive_model_display_name(named_path), "qwen2.5-3b-instruct")

    def test_generic_scanner_finds_models_and_skips_junk(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Valid model (> 1 MB)
            valid = root / "paddleocr" / "det_model.onnx"
            valid.parent.mkdir(parents=True)
            valid.write_bytes(b"0" * (2 * 1024 * 1024))
            # Too small (< 1 MB)
            tiny = root / "tiny.onnx"
            tiny.write_bytes(b"0" * 1024)
            # Ignored folder
            ignored = root / "node_modules" / "pkg" / "big.bin"
            ignored.parent.mkdir(parents=True)
            ignored.write_bytes(b"0" * (2 * 1024 * 1024))

            # Ignored browser/system folder & generic .bin noise (including runneradmin-style paths)
            browser = root / "CCleaner Browser" / "User Data" / "OnDeviceHeadSuggestModel" / "suggest.bin"
            browser.parent.mkdir(parents=True)
            browser.write_bytes(b"0" * (2 * 1024 * 1024))
            generic_bin = root / "runneradmin" / "misc" / "firmware_dump.bin"
            generic_bin.parent.mkdir(parents=True)
            generic_bin.write_bytes(b"0" * (2 * 1024 * 1024))

            found = _scan_generic_model_dir(root, max_depth=4)
            self.assertEqual(len(found), 1)
            self.assertEqual(found[0]["estimated_type"], "OCR")
            self.assertEqual(found[0]["format"], "ONNX")

    def test_offline_ollama_manifest_discovery(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "manifests"
            manifest = root / "registry.ollama.ai" / "library" / "qwen2.5" / "3b"
            manifest.parent.mkdir(parents=True)
            manifest.write_text(
                json.dumps({"layers": [{"size": 1024 * 1024 * 100}]}),
                encoding="utf-8",
            )
            found = _scan_ollama_manifests([root])
            self.assertEqual(len(found), 1)
            self.assertEqual(found[0]["name"], "qwen2.5:3b")
            self.assertEqual(found[0]["runtime_id"], "ollama")

    def test_build_pc_summary_tiers_and_warnings(self) -> None:
        ultra_light = build_pc_summary(
            {
                "cpu": {"name": "Intel Core i3", "physical_cores": 4, "logical_threads": 8, "architecture": "x86_64", "instructions": ["AVX2"]},
                "memory": {"total_gb": 8.0, "available_gb": 2.2},
                "disk": {"free_gb": 7.5},
                "gpu": {"detected": False, "vram_gb": 0.0},
            }
        )
        self.assertEqual(ultra_light["tier"], "ultra-light")
        self.assertEqual(ultra_light["headline"], "Il tuo PC è adatto solo a modelli molto leggeri (1B–2B)")
        self.assertFalse(ultra_light["has_dedicated_gpu"])
        self.assertIn("Attenzione: ora hai solo 2.2 GB di RAM liberi", ultra_light["low_ram_warning"])
        self.assertTrue(any("Spazio libero su disco limitato" in s for s in ultra_light["cannot_do"]))

        light_16gb_integrated = build_pc_summary(
            {
                "cpu": {"name": "Intel Core i5-1250P", "physical_cores": 12, "logical_threads": 16, "architecture": "x86_64", "instructions": ["AVX2"]},
                "memory": {"total_gb": 15.7, "available_gb": 6.5},
                "disk": {"free_gb": 50.0},
                "gpu": {"detected": True, "name": "Intel(R) Iris(R) Xe Graphics", "vram_gb": 1.0},
            }
        )
        self.assertEqual(light_16gb_integrated["tier"], "light")
        self.assertEqual(light_16gb_integrated["headline"], "Il tuo PC gestisce bene i modelli leggeri (fino a ~4B)")
        self.assertFalse(light_16gb_integrated["has_dedicated_gpu"])
        self.assertEqual(light_16gb_integrated["gpu_status_label"], "No — nessuna GPU dedicata")
        self.assertTrue(light_16gb_integrated["has_avx2_or_neon"])
        self.assertEqual(light_16gb_integrated["low_ram_warning"], "")
        self.assertFalse(any("Esempi adatti" in s for s in light_16gb_integrated["can_do"]))
        self.assertIn("Gemma 2 2B", light_16gb_integrated["example_models"])
        self.assertEqual(len(light_16gb_integrated["specs_items"]), 4)
        self.assertTrue(any("7B–9B" in s for s in light_16gb_integrated["cannot_do"]))
        self.assertTrue(any("Da NON usare" in s for s in light_16gb_integrated["cannot_do"]))

        medium_dedicated = build_pc_summary(
            {
                "cpu": {"name": "AMD Ryzen 7", "physical_cores": 8, "logical_threads": 16, "architecture": "x86_64", "instructions": ["AVX2"]},
                "memory": {"total_gb": 16.0, "available_gb": 9.0},
                "disk": {"free_gb": 50.0},
                "gpu": {"detected": True, "name": "NVIDIA RTX 4060", "vram_gb": 8.0},
            }
        )
        self.assertEqual(medium_dedicated["tier"], "medium")
        self.assertEqual(medium_dedicated["headline"], "Il tuo PC gestisce bene modelli leggeri e medi")
        self.assertTrue(medium_dedicated["has_dedicated_gpu"])

        advanced = build_pc_summary(
            {
                "cpu": {"name": "Apple M3 Pro", "physical_cores": 12, "logical_threads": 12, "architecture": "ARM64", "instructions": ["NEON"]},
                "memory": {"total_gb": 36.0, "available_gb": 22.0},
                "disk": {"free_gb": 120.0},
                "gpu": {"detected": True, "name": "NVIDIA RTX 4080", "vram_gb": 16.0},
            }
        )
        self.assertEqual(advanced["tier"], "advanced")
        self.assertEqual(advanced["headline"], "Il tuo PC è pronto per modelli medi e avanzati")
        self.assertTrue(advanced["has_avx2_or_neon"])


if __name__ == "__main__":
    unittest.main()
