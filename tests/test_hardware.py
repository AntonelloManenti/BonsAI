"""Test unitari leggeri per il layer hardware e monitor processi (Fase 2)."""

from __future__ import annotations

import unittest
from unittest.mock import patch

from bonsai.hardware import get_hardware_profile, get_status_snapshot
from bonsai.hardware import win32 as win32_hw
from bonsai.services.monitor import detect_services


class HardwareLayerTests(unittest.TestCase):
    def test_hardware_profile_structure(self) -> None:
        profile = get_hardware_profile()
        data = profile.to_dict()

        self.assertIn("os_platform", data)
        self.assertIn("cpu", data)
        self.assertIn("gpu", data)
        self.assertIn("memory", data)
        self.assertIn("disk", data)

        self.assertGreater(profile.cpu.logical_threads, 0)
        self.assertGreater(profile.cpu.physical_cores, 0)
        self.assertGreater(profile.memory.total_gb, 0)
        self.assertGreater(profile.disk.total_gb, 0)

    def test_status_snapshot_contains_expected_services(self) -> None:
        snapshot = get_status_snapshot()
        ids = {svc.id for svc in snapshot.services}
        self.assertEqual(ids, {"ollama", "lm-studio", "llama-cpp", "colibri"})

    def test_detect_services_is_safe_and_unique(self) -> None:
        services = detect_services()
        self.assertEqual(len(services), 4)
        for svc in services:
            self.assertEqual(len(svc.pids), len(set(svc.pids)))

    def test_win32_gpu_fallback_on_error(self) -> None:
        with patch.object(win32_hw, "_query_video_controllers", side_effect=OSError("boom")):
            gpu = win32_hw.detect_gpu()
        self.assertFalse(gpu.detected)
        self.assertFalse(gpu.dedicated)
        self.assertEqual(gpu.name, "Sola CPU")
        self.assertIn("fallback", gpu.note.lower())

    def test_win32_gpu_fallback_when_empty(self) -> None:
        with patch.object(win32_hw, "_query_video_controllers", return_value=[]):
            gpu = win32_hw.detect_gpu()
        self.assertFalse(gpu.detected)
        self.assertEqual(gpu.name, "Sola CPU")


if __name__ == "__main__":
    unittest.main()
