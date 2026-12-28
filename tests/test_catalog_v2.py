"""Unit tests for the offline-first Catalog V2 honest compatibility logic."""

from __future__ import annotations

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from bonsai.detection.catalog_manager import (
    CURATED_CATALOG,
    evaluate_compatibility,
    get_specialty_options,
    query_catalog_v2,
)
from bonsai.detection.specialty_router import SPECIALTY_REGISTRY, USE_CASE_REGISTRY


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

    def test_every_entry_has_valid_specialty_and_role_summary(self) -> None:
        valid_ids = set(SPECIALTY_REGISTRY.keys()) | {"general"}
        for entry in CURATED_CATALOG:
            self.assertIn(entry.get("specialty"), valid_ids, f"Invalid specialty on {entry['id']}")
            self.assertTrue(str(entry.get("role_summary") or "").strip(), f"Missing role_summary on {entry['id']}")

    def test_all_use_case_specialties_are_filterable_in_catalog(self) -> None:
        profile_dict = {
            "memory": {"total_gb": 16.0, "available_gb": 8.0},
            "disk": {"free_gb": 100.0},
            "gpu": {"detected": True, "name": "Intel Iris Xe", "vram_gb": 2.0},
        }
        fake_profile = SimpleNamespace(to_dict=lambda: profile_dict)
        fake_inv = {"managed_models": [], "other_models": [], "engines": []}

        with patch("bonsai.detection.catalog_manager.get_hardware_profile", return_value=fake_profile), \
             patch("bonsai.detection.catalog_manager.get_my_models_payload", return_value=fake_inv):
            option_ids = {o["id"] for o in get_specialty_options()}
            for uc_id, uc in USE_CASE_REGISTRY.items():
                pref = uc["preferred_specialty"]
                self.assertIn(pref, option_ids, f"Specialty '{pref}' missing from catalog options ({uc_id})")
                res = query_catalog_v2(specialty=pref, sort_by="compatibility")
                self.assertGreater(
                    res["count"],
                    0,
                    f"Catalog returned no specialists for use case '{uc_id}' (specialty='{pref}')",
                )
                for item in res["items"]:
                    self.assertEqual(
                        item["specialty"],
                        pref,
                        f"Non-matching specialty '{item['specialty']}' leaked into filter '{pref}'",
                    )

    def test_missing_task_filter_returns_only_specialists_sorted_by_free_ram(self) -> None:
        profile_dict = {
            "memory": {"total_gb": 16.0, "available_gb": 4.2},
            "disk": {"free_gb": 100.0},
            "gpu": {"detected": True, "name": "NVIDIA RTX 4060", "vram_gb": 8.0},
        }
        fake_profile = SimpleNamespace(to_dict=lambda: profile_dict)
        fake_inv = {"managed_models": [], "other_models": [], "engines": []}

        with patch("bonsai.detection.catalog_manager.get_hardware_profile", return_value=fake_profile), \
             patch("bonsai.detection.catalog_manager.get_my_models_payload", return_value=fake_inv):
            res = query_catalog_v2(specialty="coder", sort_by="compatibility")

        self.assertGreaterEqual(res["count"], 2)
        for item in res["items"]:
            self.assertEqual(item["specialty"], "coder")
            self.assertIn("Scrivi e debugga codice", item["missing_for_titles"])

        # Smaller coder model (2.5 GB RAM) fits in 4.2 GB free RAM and ranks first
        self.assertEqual(res["items"][0]["id"], "qwen-2.5-coder-1.5b")
        self.assertEqual(res["items"][0]["compat"], "recommended")
        self.assertTrue(res["items"][0]["is_recommended_missing"])
        # Larger coder model (8.0 GB RAM) exceeds live 4.2 GB free RAM and is demoted
        self.assertEqual(res["items"][1]["id"], "qwen-2.5-coder-7b")
        self.assertEqual(res["items"][1]["compat"], "borderline")


if __name__ == "__main__":
    unittest.main()
