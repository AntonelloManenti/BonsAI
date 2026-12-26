"""Test unitari per catalogo open-source, cache SQLite e compatibilità (Fase 4)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from bonsai.catalog import compute_compatibility, query_catalog
from bonsai.hardware.models import CpuInfo, DiskInfo, GpuInfo, HardwareProfile, MemoryInfo


def _profile(total_ram: float, free_ram: float, free_disk: float = 50.0) -> HardwareProfile:
    return HardwareProfile(
        os_platform="win32",
        os_label="Windows 11 (win32)",
        cpu=CpuInfo("Test CPU", "AMD64", 4, 8, ["AVX2"], avx2=True, neon=False),
        gpu=GpuInfo(False, "Sola CPU", None, False, "Sola CPU"),
        memory=MemoryInfo(total_ram, total_ram - free_ram, free_ram, 50.0),
        disk=DiskInfo("C:\\", 256.0, 256.0 - free_disk, free_disk, 80.0),
    )


class CatalogTests(unittest.TestCase):
    def test_query_catalog_creates_sqlite_cache_and_ranks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "catalog.db"
            prof = _profile(total_ram=8.0, free_ram=3.5, free_disk=40.0)
            res = query_catalog(prof, installed_items=[], db_path=db)

            self.assertTrue(db.is_file())
            self.assertTrue(res["offline_ready"])
            self.assertGreaterEqual(res["count"], 10)
            # Il primo elemento deve essere consigliato
            self.assertEqual(res["items"][0]["compatibility"], "recommended")

    def test_70b_is_unsuitable_on_8gb(self) -> None:
        prof = _profile(total_ram=8.0, free_ram=3.5, free_disk=100.0)
        code, _ = compute_compatibility({"ram_gb": 44.0, "disk_gb": 40.0}, prof)
        self.assertEqual(code, "unsuitable")

    def test_filter_by_category_and_search(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "catalog.db"
            prof = _profile(total_ram=16.0, free_ram=8.0, free_disk=100.0)
            res = query_catalog(prof, installed_items=[], category="utility", q="pdf", db_path=db)
            self.assertEqual(res["count"], 1)
            self.assertEqual(res["items"][0]["id"], "nomic-embed-text")


if __name__ == "__main__":
    unittest.main()
