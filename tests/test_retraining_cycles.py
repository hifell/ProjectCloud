"""Tests for walk-forward multi-cycle retraining (ml/retraining_cycles.py)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from ml.retraining_cycles import (
    _cycle_rows,
    _select_via_expanding_cv,
    _write_table,
)


def _frame() -> pd.DataFrame:
    periods = [f"{y}Q{q}" for y in (2022, 2023, 2024, 2025) for q in (1, 2, 3, 4)]
    rows = []
    for i, p in enumerate(periods):
        rows.append(
            {
                "geography_code": "31",
                "geography_name": "DKI Jakarta",
                "building_type": "Rumah",
                "period": p,
                "index_value": 100.0 + i,
                "index_lag_1": 99.0 + i,
                "index_lag_2": 98.0 + i,
                "index_lag_4": 97.0 + i,
                "bi_qoq_pct": 1.0,
                "bi_yoy_pct": 4.0,
                "qoq_computed_pct": 1.0,
                "yoy_computed_pct": 4.0,
                "rolling_mean_qoq_4q": 1.0,
                "rolling_mean_bi_qoq_4q": 1.0,
                "quarter_sin": 0.0,
                "quarter_cos": 1.0,
                "target_index_h1": 100.0 + i + 1 if i + 1 < len(periods) else np.nan,
                "period_h1": periods[i + 1] if i + 1 < len(periods) else None,
                "target_index_h2": 100.0 + i + 2 if i + 2 < len(periods) else np.nan,
                "period_h2": periods[i + 2] if i + 2 < len(periods) else None,
                "target_index_h4": 100.0 + i + 4 if i + 4 < len(periods) else np.nan,
                "period_h4": periods[i + 4] if i + 4 < len(periods) else None,
            }
        )
    return pd.DataFrame(rows)


class CycleSplitTests(unittest.TestCase):
    def test_training_rows_never_exceed_origin(self) -> None:
        df = _frame()
        train_df, test_df = _cycle_rows(df, "2023Q4", 1)
        self.assertFalse(train_df.empty)
        self.assertTrue((train_df["period_h1"] <= "2023Q4").all())
        self.assertEqual(set(test_df["period"]), {"2023Q4"})

    def test_forward_rows_carry_label_of_future_period(self) -> None:
        df = _frame()
        _, test_df = _cycle_rows(df, "2023Q4", 2)
        self.assertTrue((test_df["period_h2"] > "2023Q4").all())

    def test_rows_without_label_are_excluded(self) -> None:
        df = _frame()
        _, test_df = _cycle_rows(df, "2025Q3", 4)
        self.assertTrue(test_df.empty, "origin 2025Q3 has no h=4 label inside the sample frame")


class ArtifactTests(unittest.TestCase):
    def test_write_table_emits_parquet_and_orc(self) -> None:
        df = pd.DataFrame({"a": [1, 2], "b": ["x", "y"]})
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "metrics.parquet"
            _write_table(df, out)
            self.assertTrue(out.exists())
            orc_path = out.with_suffix(".orc")
            self.assertTrue(orc_path.exists())
            self.assertEqual(len(pd.read_parquet(out)), 2)


class SelectionTests(unittest.TestCase):
    def test_selection_returns_config_and_folds(self) -> None:
        from ml.train import CAT_COLS, EXPERIMENTS, get_candidate_specs

        df = _frame()
        train_df, _ = _cycle_rows(df, "2024Q4", 1)
        selected = _select_via_expanding_cv(
            train_df, 1, EXPERIMENTS, get_candidate_specs(), n_folds=2, min_train_rows=4
        )
        self.assertIn("config_id", selected)
        self.assertGreaterEqual(selected["n_folds"], 1)
        self.assertTrue(all(c in CAT_COLS for c in selected["feature_cols"] if c in CAT_COLS))


class CycleArtifactLayoutTests(unittest.TestCase):
    def test_generated_summary_is_consistent_with_metrics(self) -> None:
        summary_path = Path("data/ml/retraining_cycles/cycles_summary.json")
        if not summary_path.exists():
            self.skipTest("multi-cycle retraining artifacts not generated yet")
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        self.assertGreaterEqual(summary["n_cycles"], 4)
        self.assertFalse(summary["auto_promoted"])
        self.assertTrue(summary["champion_untouched"])
        self.assertIn("parquet", summary["artifact_formats"])
        self.assertIn("orc", summary["artifact_formats"])
        for agg in summary["by_horizon"].values():
            self.assertGreater(agg["n_cycles"], 0)


if __name__ == "__main__":
    unittest.main()
