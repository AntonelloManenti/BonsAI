"""Unit tests for runtime adapters, cascade alerts, and deterministic advisor (Phase 3)."""

from __future__ import annotations

import unittest

from bonsai.adapters import compute_uninstall_impact, get_adapter, get_adapters
from bonsai.adapters.base import InstalledItem
from bonsai.advisor import recommend_for_task
from bonsai.hardware.models import CpuInfo, DiskInfo, GpuInfo, HardwareProfile, MemoryInfo


def _make_profile(available_gb: float = 3.0, total_gb: float = 8.0) -> HardwareProfile:
    return HardwareProfile(
        os_platform="win32",
        os_label="Windows 11 (win32)",
        cpu=CpuInfo("Test CPU", "AMD64", 4, 8, ["AVX2"], avx2=True, neon=False),
        gpu=GpuInfo(False, "CPU only", None, False, "CPU only"),
        memory=MemoryInfo(total_gb, total_gb - available_gb, available_gb, 62.5),
        disk=DiskInfo("C:\\", 256.0, 200.0, 56.0, 78.1),
    )


class AdapterAndAdvisorTests(unittest.TestCase):
    def test_adapters_registry_contains_four_engines(self) -> None:
        ids = [a.service_id for a in get_adapters()]
        self.assertEqual(ids, ["ollama", "lm-studio", "llama-cpp", "colibri"])
        self.assertIsNotNone(get_adapter("ollama"))
        self.assertIsNone(get_adapter("unknown-engine"))

    def test_cascade_impact_for_shared_runtime(self) -> None:
        rt = InstalledItem(
            id="runtime:ollama",
            name="Ollama • Runtime locale",
            runtime="ollama",
            runtime_label="Ollama",
            kind="runtime",
            disk_gb=0.4,
        )
        m1 = InstalledItem(
            id="ollama:phi3:mini",
            name="phi3:mini",
            runtime="ollama",
            runtime_label="Ollama",
            kind="model",
            disk_gb=2.2,
        )
        impact = compute_uninstall_impact(rt, all_items=[rt, m1])
        self.assertTrue(impact.shared_runtime)
        self.assertEqual(impact.dependents, ["phi3:mini"])
        self.assertTrue(any("prevent" in w for w in impact.warnings))

    def test_advisor_selects_coder_for_python(self) -> None:
        profile = _make_profile(available_gb=3.2, total_gb=8.0)
        items = [
            InstalledItem("ollama:phi3", "phi3:mini", "ollama", "Ollama", "model", 2.2, "Q4_K_M", tags=["chat"]),
            InstalledItem("llama-cpp:qwen", "Qwen2.5-Coder-1.5B", "llama-cpp", "llama.cpp", "model", 1.0, "Q4_K_M", standalone=True, tags=["coder"]),
        ]
        rec = recommend_for_task("python", profile, items)
        self.assertIsNotNone(rec.recommended_item)
        self.assertEqual(rec.recommended_item["id"], "llama-cpp:qwen")

    def test_advisor_handles_empty_models(self) -> None:
        profile = _make_profile(available_gb=2.8, total_gb=8.0)
        rec = recommend_for_task("email", profile, [])
        self.assertIsNone(rec.recommended_item)
        self.assertIn("Esplora", rec.reason)


if __name__ == "__main__":
    unittest.main()
