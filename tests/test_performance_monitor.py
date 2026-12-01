"""Unit and integration tests for ml.performance_monitor (Tahap 3)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from ml.performance_monitor import (
    PerformanceMonitorConfig,
    evaluate_actuals_window,
    run_performance_monitoring,
)


class TestPerformanceMonitor(unittest.TestCase):
    def test_refuses_monitoring_without_actual_targets(self) -> None:
        no_actuals = pd.DataFrame({
            "y_true": [np.nan, np.nan, None, np.nan],
            "y_pred": [110.0, 111.0, 112.0, 113.0],
        })
        res = evaluate_actuals_window(no_actuals)
        self.assertEqual(res["status"], "awaiting_actuals")
        self.assertEqual(res["n_eval"], 0)

        empty_df = pd.DataFrame(columns=["y_true", "y_pred"])
        self.assertEqual(evaluate_actuals_window(empty_df)["status"], "awaiting_actuals")

    def test_insufficient_actuals_status(self) -> None:
        small = pd.DataFrame({
            "y_true": [110.0, 111.0, 112.0],
            "y_pred": [110.1, 110.8, 112.2],
        })
        res = evaluate_actuals_window(small, config=PerformanceMonitorConfig(min_eval_samples=15))
        self.assertEqual(res["status"], "insufficient_actuals")
        self.assertEqual(res["n_eval"], 3)

    def test_metrics_and_residuals_computed_accurately(self) -> None:
        df = pd.DataFrame({
            "y_true": [100.0] * 10 + [102.0] * 10,
            "y_pred": [99.0] * 10 + [103.0] * 10,
            "naive_pred": [98.0] * 10 + [100.0] * 10,
        })
        res = evaluate_actuals_window(df, config=PerformanceMonitorConfig(min_eval_samples=15))
        self.assertEqual(res["status"], "evaluated")
        self.assertEqual(res["n_eval"], 20)
        self.assertAlmostEqual(res["mae"], 1.0, places=6)
        self.assertAlmostEqual(res["rmse"], 1.0, places=6)
        self.assertAlmostEqual(res["mean_residual"], 0.0, places=6)
        self.assertAlmostEqual(res["naive_mae"], 2.0, places=6)
        self.assertAlmostEqual(res["mae_vs_naive_ratio"], 0.5, places=4)

    def test_integration_and_degraded_incoming_actuals(self) -> None:
        pred_path = Path("data/ml/predictions_test.parquet")
        metrics_path = Path("data/ml/model_metrics.json")
        if not (pred_path.exists() and metrics_path.exists()):
            self.skipTest("Stage 2 prediction artifacts not present")

        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "perf_report.json"
            report = run_performance_monitoring(pred_path, metrics_path, out_path)
            self.assertTrue(out_path.exists())
            self.assertIn(report["overall_status"], ("normal", "warning", "performance_drift_detected"))
            for h in ("1", "2", "4"):
                self.assertEqual(report["horizons"][h]["latest_observed_period"], "2026Q3")
                self.assertEqual(report["horizons"][h]["latest_observed_metrics"]["status"], "evaluated")

            # Simulate incoming actuals with severe performance degradation
            degraded_rows = pd.DataFrame({
                "horizon": [1] * 20 + [2] * 20 + [4] * 20,
                "y_true": [120.0] * 60,
                "y_pred": [110.0] * 60,
                "naive_pred": [119.5] * 60,
            })
            out_deg = Path(tmp) / "perf_deg.json"
            rep_deg = run_performance_monitoring(
                pred_path, metrics_path, out_deg, incoming_actuals_df=degraded_rows
            )
            self.assertEqual(rep_deg["overall_status"], "performance_drift_detected")


if __name__ == "__main__":
    unittest.main()
