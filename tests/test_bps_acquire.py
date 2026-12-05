"""Regression tests untuk scripts/_bps_acquire.py.

Bug yang dicek: commit e63c9c4 menambahkan fallback urllib, tapi `urllib` dan
`shutil` hanya di-import di dalam fungsi. Modul gagal di-import karena
`class _CookieSaver(urllib.request.HTTPCookieProcessor)` dievaluasi saat
import modul - yang membuat `scripts/download_datasets.py` ikut mati total
(Bronze ingestion tidak bisa jalan sama sekali).
"""

from __future__ import annotations

import importlib
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))


class TestBpsAcquireImportable(unittest.TestCase):
    def test_module_imports(self) -> None:
        module = importlib.import_module("_bps_acquire")
        self.assertTrue(hasattr(module, "download_publication_pdf"))
        self.assertTrue(hasattr(module, "download_table_json"))

    def test_urllib_and_shutil_available_at_module_level(self) -> None:
        module = importlib.import_module("_bps_acquire")
        # Base class dievaluasi saat import, jadi `urllib` harus ada di
        # namespace modul - bukan cuma di dalam fungsi.
        self.assertTrue(hasattr(module, "urllib"))
        self.assertTrue(hasattr(module, "shutil"))

    def test_download_datasets_importable(self) -> None:
        # Bronze ingestion bergantung pada import ini.
        module = importlib.import_module("download_datasets")
        self.assertTrue(hasattr(module, "do_download"))

    def test_curl_detection_uses_shutil(self) -> None:
        module = importlib.import_module("_bps_acquire")
        # `_curl_bytes` memanggil shutil.which; kalau shutil hilang dari modul
        # saja, fungsi ini akan gagal saat runtime.
        self.assertIsNotNone(module.shutil.which("curl"))


if __name__ == "__main__":
    unittest.main()
