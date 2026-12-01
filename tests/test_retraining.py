"""Unit and integration tests for ml.retraining Champion-Challenger workflow (Tahap 3)."""

from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import joblib
import pandas as pd

from ml.retraining import run_retraining
from ml.train import get_candidate_specs


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class TestRetraining(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.gold_dir = Path("data/gold/parquet")
        cls.fp_path = Path("data/audit/gold/gold_fingerprint.json")
        cls.reg_path = Path("models/ihpr/registry.json")
        if not (cls.reg_path.exists() and (cls.gold_dir / "gold_price_index.parquet").exists()):
            raise unittest.SkipTest("Required Gold or Champion model artifacts not present")

    def test_skip_when_no_new_vintage_leaves_champion_untouched(self) -> None:
        champ_files = [self.reg_path] + [Path(f"models/ihpr/model_h{h}.joblib") for h in (1, 2, 4)]
        before_hashes = {p: _sha256(p) for p in champ_files}

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            report = run_retraining(
                gold_dir=self.gold_dir,
                fingerprint_path=self.fp_path,
                registry_path=self.reg_path,
                output_dir=tmp_path / "out",
                candidates_root=tmp_path / "candidates",
                force_challenger_check=False,
            )
            self.assertFalse(report["executed_challenger_training"])
            self.assertFalse(report["auto_promoted"])
            self.assertTrue(report["promotion_requires_manual_approval"])
            self.assertTrue(report["champion_untouched"])
            self.assertEqual(report["recommendation"], "keep_champion_no_new_vintage")

        after_hashes = {p: _sha256(p) for p in champ_files}
        self.assertEqual(before_hashes, after_hashes)

    def test_challenger_dry_run_preserves_champion_and_reloads_cleanly(self) -> None:
        champ_files = [self.reg_path] + [Path(f"models/ihpr/model_h{h}.joblib") for h in (1, 2, 4)]
        before_hashes = {p: _sha256(p) for p in champ_files}
        fast_specs = [
            s for s in get_candidate_specs()
            if s.config_id in ("Ridge_a1", "Ridge_a10", "ElasticNet_a0.05")
        ]

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            out_dir = tmp_path / "out"
            cand_root = tmp_path / "candidates"
            report = run_retraining(
                gold_dir=self.gold_dir,
                fingerprint_path=self.fp_path,
                registry_path=self.reg_path,
                output_dir=out_dir,
                candidates_root=cand_root,
                force_challenger_check=True,
                candidate_specs=fast_specs,
                candidate_id="test_cand_001",
            )

            self.assertTrue(report["executed_challenger_training"])
            self.assertTrue(report["dataset_validation_passed"])
            self.assertFalse(report["auto_promoted"])
            self.assertTrue(report["promotion_requires_manual_approval"])
            self.assertTrue(report["champion_untouched"])
            self.assertTrue((out_dir / "retraining_report.json").exists())
            self.assertTrue((out_dir / "retraining_summary.md").exists())

            cand_dir = cand_root / "test_cand_001"
            cand_reg = json.loads((cand_dir / "candidate_registry.json").read_text(encoding="utf-8"))
            self.assertEqual(cand_reg["selection_method"], "expanding_window_cv_train_only")
            self.assertFalse(cand_reg["auto_promoted"])

            # Verify saved challenger models reload cleanly and predict without error
            staging_df = pd.read_parquet(cand_dir / "dataset" / "features_lag_only.parquet")
            for h in (1, 2, 4):
                m_info = cand_reg["models"][str(h)]
                self.assertEqual(m_info["selected_by"], "expanding_window_cv_train_only")
                loaded = joblib.load(Path(m_info["artifact_path"]))
                preds = loaded.predict(staging_df.head(5)[m_info["feature_cols"]])
                self.assertEqual(len(preds), 5)

        after_hashes = {p: _sha256(p) for p in champ_files}
        self.assertEqual(before_hashes, after_hashes)


if __name__ == "__main__":
    unittest.main()
