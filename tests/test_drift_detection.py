"""Unit and integration tests for ml.drift_detection (Tahap 3)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from ml.drift_detection import (
    DriftConfig,
    MONITORED_FEATURES,
    evaluate_feature_drift,
    inspect_gold_vintage_status,
    run_drift_monitoring,
)


class TestDriftDetection(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        rng = np.random.default_rng(42)
        n = 300
        cls.baseline_df = pd.DataFrame({
            "index_value": rng.normal(108.0, 2.5, size=n),
            "bi_qoq_pct": rng.normal(0.45, 0.35, size=n),
            "bi_yoy_pct": rng.normal(1.80, 0.90, size=n),
            "rolling_mean_bi_qoq_4q": rng.normal(0.42, 0.25, size=n),
        })

    def test_unchanged_distribution_returns_normal(self) -> None:
        # Exact identical distribution -> zero PSI and normal status
        res_exact = evaluate_feature_drift(self.baseline_df, self.baseline_df.copy())
        self.assertEqual(res_exact["overall_status"], "normal")
        for feat in MONITORED_FEATURES:
            self.assertEqual(res_exact["features"][feat]["status"], "normal")
            self.assertAlmostEqual(res_exact["features"][feat]["psi"], 0.0, places=5)

        # Sufficiently large i.i.d. draw from identical parameters -> normal status
        rng = np.random.default_rng(123)
        n = 600
        same_df = pd.DataFrame({
            "index_value": rng.normal(108.0, 2.5, size=n),
            "bi_qoq_pct": rng.normal(0.45, 0.35, size=n),
            "bi_yoy_pct": rng.normal(1.80, 0.90, size=n),
            "rolling_mean_bi_qoq_4q": rng.normal(0.42, 0.25, size=n),
        })
        res = evaluate_feature_drift(self.baseline_df, same_df)
        self.assertEqual(res["overall_status"], "normal")

    def test_shifted_distribution_detects_drift(self) -> None:
        shifted = self.baseline_df.copy()
        shifted["index_value"] = shifted["index_value"] + 8.0
        shifted["bi_qoq_pct"] = shifted["bi_qoq_pct"] + 2.0
        shifted["bi_yoy_pct"] = shifted["bi_yoy_pct"] + 4.0
        shifted["rolling_mean_bi_qoq_4q"] = shifted["rolling_mean_bi_qoq_4q"] + 1.5
        res = evaluate_feature_drift(self.baseline_df, shifted)
        self.assertEqual(res["overall_status"], "drift_detected")
        for feat in MONITORED_FEATURES:
            self.assertEqual(res["features"][feat]["status"], "drift_detected")
            self.assertGreaterEqual(res["features"][feat]["psi"], 0.25)

    def test_insufficient_sample_size_returns_insufficient_data(self) -> None:
        small = self.baseline_df.head(12).copy()
        res = evaluate_feature_drift(self.baseline_df, small, config=DriftConfig(min_samples=30))
        self.assertEqual(res["overall_status"], "insufficient_data")
        for feat in MONITORED_FEATURES:
            self.assertEqual(res["features"][feat]["status"], "insufficient_data")
            self.assertIsNone(res["features"][feat]["psi"])

    def test_nulls_infs_and_constant_values_handled_safely(self) -> None:
        dirty = self.baseline_df.head(80).copy()
        dirty.loc[0:9, "index_value"] = np.nan
        dirty.loc[10:14, "bi_qoq_pct"] = np.inf
        dirty.loc[15:17, "bi_yoy_pct"] = -np.inf
        res = evaluate_feature_drift(self.baseline_df, dirty, config=DriftConfig(min_samples=30))
        self.assertEqual(res["features"]["index_value"]["current_null_count"], 10)
        self.assertEqual(res["features"]["bi_qoq_pct"]["current_inf_count"], 5)
        self.assertIn(res["overall_status"], ("normal", "warning", "drift_detected"))

        # Constant baseline should not crash
        const_base = pd.DataFrame({f: np.ones(50) for f in MONITORED_FEATURES})
        const_curr = pd.DataFrame({f: np.ones(50) for f in MONITORED_FEATURES})
        res_const = evaluate_feature_drift(const_base, const_curr)
        self.assertEqual(res_const["overall_status"], "normal")

        # Mostly NaN leaving fewer than min_samples -> insufficient_data
        mostly_nan = pd.DataFrame({
            f: [np.nan] * 40 + [100.0] * 5 for f in MONITORED_FEATURES
        })
        res_nan = evaluate_feature_drift(self.baseline_df, mostly_nan, config=DriftConfig(min_samples=30))
        self.assertEqual(res_nan["overall_status"], "insufficient_data")

    def test_integration_real_gold_vintage_and_drift_report(self) -> None:
        feat_path = Path("data/ml/features_lag_only.parquet")
        gold_dir = Path("data/gold/parquet")
        fp_path = Path("data/audit/gold/gold_fingerprint.json")
        reg_path = Path("models/ihpr/registry.json")
        if not (feat_path.exists() and (gold_dir / "gold_price_index.parquet").exists() and reg_path.exists()):
            self.skipTest("Required ML or Gold artifacts not available")

        status = inspect_gold_vintage_status(gold_dir, fp_path, reg_path)
        self.assertEqual(status["previous_vintage"], "2026Q3")
        self.assertEqual(status["latest_vintage"], "2026Q3")
        self.assertTrue(status["fingerprint_available"])
        self.assertTrue(status["fingerprint_match"]["gold_price_index"])
        self.assertTrue(status["fingerprint_match"]["gold_price_growth"])

        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "drift_report.json"
            report = run_drift_monitoring(feat_path, gold_dir, fp_path, reg_path, out_path)
            self.assertTrue(out_path.exists())
            self.assertTrue(report["controlled_simulations"]["is_simulation"])
            self.assertEqual(report["controlled_simulations"]["scenario_normal"]["overall_status"], "normal")
            self.assertEqual(report["controlled_simulations"]["scenario_drift"]["overall_status"], "drift_detected")
            self.assertEqual(
                report["controlled_simulations"]["scenario_insufficient_data"]["overall_status"],
                "insufficient_data",
            )


if __name__ == "__main__":
    unittest.main()
