"""Unit tests for the offline-first Catalog V2 honest compatibility logic."""

from __future__ import annotations

import unittest

from bonsai.detection.catalog_manager import CURATED_CATALOG, evaluate_compatibility


class CatalogV2CompatibilityTests(unittest.TestCase):
    def test_curated_catalog_has_all_tiers_and_links(self) -> None:
        self.assertGreaterEqual(len(CURATED_CATALOG), 15)
        for entry in CURATED_CATALOG:
            self.assertTrue(entry["id"])
            self.assertTrue(entry["name"])
            self.assertTrue(entry["official_url"].startswith("https://"))

    def test_16gb_integrated_gpu_scores_honestly(self) -> None:
        profile = {
            "memory": {"total_gb": 15.7, "available_gb": 6.5},
            "disk": {"free_gb": 100.0},
            "gpu": {"detected": True, "name": "Intel(R) Iris(R) Xe Graphics", "vram_gb": 2.0},
        }
        light = {"params_b": 3.0, "ram_gb": 4.5, "disk_gb": 2.0}
        med = {"params_b": 8.0, "ram_gb": 9.0, "disk_gb": 4.9}
        large = {"params_b": 14.0, "ram_gb": 16.0, "disk_gb": 9.0}

        c1, l1, _ = evaluate_compatibility(light, profile)
        c2, l2, _ = evaluate_compatibility(med, profile)
        c3, l3, _ = evaluate_compatibility(large, profile)

        self.assertEqual((c1, l1), ("recommended", "Consigliato"))
        self.assertEqual((c2, l2), ("borderline", "Al limite"))
        self.assertEqual((c3, l3), ("unsuitable", "Non adatto"))

    def test_16gb_dedicated_gpu_recommends_7b(self) -> None:
        profile = {
            "memory": {"total_gb": 16.0, "available_gb": 9.0},
            "disk": {"free_gb": 100.0},
            "gpu": {"detected": True, "name": "NVIDIA RTX 4060", "vram_gb": 8.0},
        }
        med = {"params_b": 7.0, "ram_gb": 8.0, "disk_gb": 4.7}
        compat, label, _ = evaluate_compatibility(med, profile)
        self.assertEqual((compat, label), ("recommended", "Consigliato"))

    def test_low_disk_space_marks_unsuitable(self) -> None:
        profile = {
            "memory": {"total_gb": 16.0, "available_gb": 9.0},
            "disk": {"free_gb": 1.0},
            "gpu": {"detected": False, "vram_gb": 0.0},
        }
        light = {"params_b": 3.0, "ram_gb": 4.5, "disk_gb": 2.0}
        compat, label, reason = evaluate_compatibility(light, profile)
        self.assertEqual((compat, label), ("unsuitable", "Non adatto"))
        self.assertIn("disco", reason.lower())


if __name__ == "__main__":
    unittest.main()
