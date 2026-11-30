"""Unit and integration tests for Tahap 2 IHPR model training, CV selection, and evaluation."""

from __future__ import annotations

import inspect
import json
import tempfile
import unittest
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from ml.evaluate import (
    compute_metrics,
    expanding_window_splits,
    temporal_split_by_target,
)
from ml.train import (
    CAT_COLS,
    EXP2_COMPACT_BROAD_NUM,
    EXPERIMENTS,
    HORIZONS,
    fit_candidate_pipeline,
    get_candidate_specs,
    run_training,
    select_best_config_via_cv,
)


class TestModelTraining(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data_path = Path("data/ml/features_lag_only.parquet")
        if not cls.data_path.exists():
            raise unittest.SkipTest("data/ml/features_lag_only.parquet not found")
        cls.df = pd.read_parquet(cls.data_path)

    def test_temporal_split_by_target_period_no_leakage(self) -> None:
        for h in HORIZONS:
            pcol = f"period_h{h}"
            tcol = f"target_index_h{h}"
            train_df, test_df = temporal_split_by_target(self.df, horizon=h)

            self.assertFalse(train_df.empty)
            self.assertFalse(test_df.empty)
            self.assertEqual(int(train_df[tcol].isna().sum()), 0)
            self.assertEqual(int(test_df[tcol].isna().sum()), 0)
            self.assertLessEqual(str(train_df[pcol].max()), "2025Q4")
            self.assertGreaterEqual(str(test_df[pcol].min()), "2026Q1")
            self.assertLessEqual(str(test_df[pcol].max()), "2026Q3")
            if h == 1:
                self.assertEqual(int((train_df["period"] >= "2025Q4").sum()), 0)
                self.assertGreater(int((test_df["period"] == "2025Q4").sum()), 0)

    def test_expanding_window_splits_stay_inside_training_universe(self) -> None:
        for h in HORIZONS:
            pcol = f"period_h{h}"
            train_df, _ = temporal_split_by_target(self.df, horizon=h)
            folds = expanding_window_splits(train_df, horizon=h)
            self.assertGreaterEqual(len(folds), 3)
            for val_p, tr_f, va_f in folds:
                self.assertLess(str(tr_f[pcol].max()), val_p)
                self.assertEqual(set(va_f[pcol]), {val_p})
                self.assertLessEqual(val_p, "2025Q4")

        # Verify guard rejects data containing targets beyond 2025Q4
        with self.assertRaises(RuntimeError):
            expanding_window_splits(self.df[self.df["target_index_h1"].notna()], horizon=1)

    def test_selection_does_not_read_test_metrics(self) -> None:
        # Structural check: select_best_config_via_cv cannot accept test_df
        sig = inspect.signature(select_best_config_via_cv)
        self.assertNotIn("test_df", sig.parameters)

        # Functional check: altering test targets dramatically cannot change CV selection
        fast_specs = [s for s in get_candidate_specs() if s.config_id in ("Ridge_a1", "Ridge_a10", "RF_d5")]
        sub_exps = {"exp2_compact_broad": EXP2_COMPACT_BROAD_NUM}
        train_df, _ = temporal_split_by_target(self.df, horizon=1)
        sel_a, _, _ = select_best_config_via_cv(train_df, horizon=1, experiments=sub_exps, candidate_specs=fast_specs)

        # Perturb test targets in full dataframe and run full training in temp dir
        df_pert = self.df.copy()
        test_mask = df_pert["period_h1"] >= "2026Q1"
        df_pert.loc[test_mask, "target_index_h1"] = 500.0
        df_pert.loc[df_pert["period_h2"] >= "2026Q1", "target_index_h2"] = 500.0
        df_pert.loc[df_pert["period_h4"] >= "2026Q1", "target_index_h4"] = 500.0

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            pert_parquet = tmp_path / "pert.parquet"
            df_pert.to_parquet(pert_parquet, index=False)

            payload_clean = run_training(
                self.data_path, tmp_path / "out_clean", tmp_path / "mod_clean", candidate_specs=fast_specs
            )
            payload_pert = run_training(
                pert_parquet, tmp_path / "out_pert", tmp_path / "mod_pert", candidate_specs=fast_specs
            )

            for h in HORIZONS:
                c_sel = payload_clean["selected_models_by_horizon"][str(h)]
                p_sel = payload_pert["selected_models_by_horizon"][str(h)]
                self.assertEqual(c_sel["model_key"], p_sel["model_key"])
                self.assertEqual(c_sel["config_id"], p_sel["config_id"])
                self.assertEqual(c_sel["experiment"], p_sel["experiment"])
                self.assertEqual(c_sel["target_mode"], p_sel["target_mode"])
                self.assertEqual(c_sel["cv_mean_mae"], p_sel["cv_mean_mae"])
                self.assertEqual(c_sel["cv_mean_rmse"], p_sel["cv_mean_rmse"])
        self.assertTrue(sel_a["is_cv_selected"])

    def test_preprocessor_fitted_strictly_on_train(self) -> None:
        train_df, test_df = temporal_split_by_target(self.df, horizon=1)
        feature_cols = EXP2_COMPACT_BROAD_NUM + CAT_COLS
        factory = next(s.factory for s in get_candidate_specs() if s.config_id == "Ridge_a10")

        pipe = fit_candidate_pipeline(
            train_df, feature_cols, EXP2_COMPACT_BROAD_NUM, "target_index_h1", factory, "direct_level"
        )
        scaler_mean = pipe.named_steps["pre"].named_transformers_["num"].named_steps["scaler"].mean_
        self.assertEqual(len(scaler_mean), len(EXP2_COMPACT_BROAD_NUM))
        self.assertAlmostEqual(float(scaler_mean[0]), float(train_df["index_value"].mean()), places=6)
        self.assertNotAlmostEqual(float(scaler_mean[0]), float(test_df["index_value"].mean()), places=1)

    def test_metrics_validity_and_reproducibility(self) -> None:
        m = compute_metrics(np.array([100.0, 102.0, 104.0]), np.array([100.5, 101.0, 104.0]))
        self.assertEqual(m["n_eval"], 3)
        self.assertGreaterEqual(m["mae"], 0.0)
        self.assertGreaterEqual(m["rmse"], m["mae"])
        self.assertTrue(np.isfinite(m["mape_pct"]))

        fast_specs = [
            s for s in get_candidate_specs()
            if s.config_id in ("Ridge_a1", "Ridge_a10", "ElasticNet_a0.05", "HGBR_d3", "RF_d5")
        ]
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            p1 = run_training(self.data_path, tmp_path / "out1", tmp_path / "mod1", candidate_specs=fast_specs)
            p2 = run_training(self.data_path, tmp_path / "out2", tmp_path / "mod2", candidate_specs=fast_specs)
            for h in HORIZONS:
                self.assertEqual(
                    p1["selected_models_by_horizon"][str(h)]["mae"],
                    p2["selected_models_by_horizon"][str(h)]["mae"],
                )
                self.assertEqual(
                    p1["selected_models_by_horizon"][str(h)]["model_key"],
                    p2["selected_models_by_horizon"][str(h)]["model_key"],
                )

    def test_end_to_end_training_and_model_reload(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            out_dir = tmp_path / "ml_out"
            models_dir = tmp_path / "models"
            payload = run_training(self.data_path, out_dir, models_dir)

            comp_df = pd.read_csv(out_dir / "model_comparison.csv")
            pred_df = pd.read_parquet(out_dir / "predictions_test.parquet")
            registry = json.loads((models_dir / "registry.json").read_text(encoding="utf-8"))
            self.assertEqual(registry["selection_method"], "expanding_window_cv_train_only")

            for h in HORIZONS:
                _, test_df = temporal_split_by_target(self.df, horizon=h)
                sel_info = payload["selected_models_by_horizon"][str(h)]
                self.assertEqual(sel_info["selected_by"], "expanding_window_cv_train_only")

                # Exactly one CV-selected model per horizon in comparison table
                sel_rows = comp_df[(comp_df["horizon"] == h) & (comp_df["is_cv_selected"])]
                self.assertEqual(len(sel_rows), 1)
                self.assertEqual(sel_rows.iloc[0]["model_key"], sel_info["model_key"])

                pred_sub = pred_df[(pred_df["horizon"] == h) & (pred_df["model_key"] == sel_info["model_key"])]
                self.assertEqual(len(pred_sub), len(test_df))
                self.assertTrue(np.all(np.isfinite(pred_sub["y_pred"].to_numpy())))

                model_path = models_dir / f"model_h{h}.joblib"
                loaded_model = joblib.load(model_path)
                fcols = registry["models"][str(h)]["feature_cols"]
                reloaded_preds = loaded_model.predict(test_df[fcols])
                np.testing.assert_allclose(reloaded_preds, pred_sub["y_pred"].to_numpy(), rtol=1e-7, atol=1e-7)


if __name__ == "__main__":
    unittest.main()
