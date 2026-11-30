"""Training pipeline for IHPR regional multi-horizon forecasting (Tahap 2).

Methodological guarantee (no test-set selection leakage):
1. Temporal split by target period: Train <= 2025Q4, Final Test = 2026Q1..2026Q3.
2. All feature sets, target formulations, algorithms, and hyperparameters are
   evaluated and ranked STRICTLY inside ``select_best_config_via_cv(train_df, h)``
   using expanding-window cross-validation within ``target <= 2025Q4``.
   ``test_df`` is NEVER passed into selection or tuning.
3. Once the winning configuration per horizon is locked from CV, it is refitted
   on the full training set and evaluated once on the held-out test set alongside
   Naive Persistence and Seasonal Naive baselines (plus diagnostic benchmark models).
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import ElasticNet, Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml.evaluate import (
    DeltaForecastRegressor,
    compute_metrics,
    evaluate_predictions_breakdown,
    expanding_window_splits,
    generate_visualizations,
    render_model_summary_md,
    temporal_split_by_target,
)

HORIZONS = (1, 2, 4)
CAT_COLS = ["geography_code", "building_type"]

# Experiment 1: full lag, growth, rolling, calendar, and city/building categories
EXP1_LAG_FULL_NUM = [
    "index_value",
    "index_lag_1",
    "index_lag_2",
    "index_lag_4",
    "bi_qoq_pct",
    "bi_yoy_pct",
    "qoq_computed_pct",
    "yoy_computed_pct",
    "rolling_mean_qoq_4q",
    "rolling_mean_bi_qoq_4q",
    "quarter_sin",
    "quarter_cos",
]

# Experiment 2: non-redundant, broadest-coverage subset (removes 1.000-collinear computed columns
# and sparse index_lag_* columns that require heavy median imputation)
EXP2_COMPACT_BROAD_NUM = [
    "index_value",
    "bi_qoq_pct",
    "bi_yoy_pct",
    "rolling_mean_bi_qoq_4q",
    "quarter_sin",
    "quarter_cos",
]

EXPERIMENTS: dict[str, list[str]] = {
    "exp1_lag_full": EXP1_LAG_FULL_NUM,
    "exp2_compact_broad": EXP2_COMPACT_BROAD_NUM,
}


@dataclass(frozen=True)
class CandidateSpec:
    """Immutable specification of a model algorithm and hyperparameter set."""

    config_id: str
    model_name: str
    params: dict[str, Any]
    factory: Callable[[], Any]


def get_candidate_specs() -> list[CandidateSpec]:
    """Return candidate algorithm + hyperparameter grid for CV selection."""
    return [
        CandidateSpec(
            config_id="Ridge_a1",
            model_name="Ridge",
            params={"alpha": 1.0},
            factory=lambda: Ridge(alpha=1.0),
        ),
        CandidateSpec(
            config_id="Ridge_a10",
            model_name="Ridge",
            params={"alpha": 10.0},
            factory=lambda: Ridge(alpha=10.0),
        ),
        CandidateSpec(
            config_id="Ridge_a50",
            model_name="Ridge",
            params={"alpha": 50.0},
            factory=lambda: Ridge(alpha=50.0),
        ),
        CandidateSpec(
            config_id="ElasticNet_a0.01",
            model_name="ElasticNet",
            params={"alpha": 0.01, "l1_ratio": 0.5, "max_iter": 5000},
            factory=lambda: ElasticNet(alpha=0.01, l1_ratio=0.5, max_iter=5000, random_state=42),
        ),
        CandidateSpec(
            config_id="ElasticNet_a0.05",
            model_name="ElasticNet",
            params={"alpha": 0.05, "l1_ratio": 0.5, "max_iter": 5000},
            factory=lambda: ElasticNet(alpha=0.05, l1_ratio=0.5, max_iter=5000, random_state=42),
        ),
        CandidateSpec(
            config_id="ElasticNet_a0.2",
            model_name="ElasticNet",
            params={"alpha": 0.2, "l1_ratio": 0.5, "max_iter": 5000},
            factory=lambda: ElasticNet(alpha=0.2, l1_ratio=0.5, max_iter=5000, random_state=42),
        ),
        CandidateSpec(
            config_id="HGBR_d3",
            model_name="HistGradientBoosting",
            params={"max_depth": 3, "max_iter": 100, "learning_rate": 0.05, "min_samples_leaf": 15, "l2_regularization": 1.0},
            factory=lambda: HistGradientBoostingRegressor(
                max_depth=3,
                max_iter=100,
                learning_rate=0.05,
                min_samples_leaf=15,
                l2_regularization=1.0,
                random_state=42,
            ),
        ),
        CandidateSpec(
            config_id="HGBR_d4",
            model_name="HistGradientBoosting",
            params={"max_depth": 4, "max_iter": 100, "learning_rate": 0.05, "min_samples_leaf": 20, "l2_regularization": 2.0},
            factory=lambda: HistGradientBoostingRegressor(
                max_depth=4,
                max_iter=100,
                learning_rate=0.05,
                min_samples_leaf=20,
                l2_regularization=2.0,
                random_state=42,
            ),
        ),
        CandidateSpec(
            config_id="RF_d5",
            model_name="RandomForest",
            params={"n_estimators": 100, "max_depth": 5, "min_samples_leaf": 5},
            factory=lambda: RandomForestRegressor(
                n_estimators=100,
                max_depth=5,
                min_samples_leaf=5,
                random_state=42,
                n_jobs=1,
            ),
        ),
        CandidateSpec(
            config_id="RF_d6",
            model_name="RandomForest",
            params={"n_estimators": 100, "max_depth": 6, "min_samples_leaf": 8},
            factory=lambda: RandomForestRegressor(
                n_estimators=100,
                max_depth=6,
                min_samples_leaf=8,
                random_state=42,
                n_jobs=1,
            ),
        ),
    ]


def build_preprocessor(num_cols: list[str], cat_cols: list[str] = CAT_COLS) -> ColumnTransformer:
    """Create a scikit-learn ColumnTransformer that fits strictly on training data."""
    return ColumnTransformer(
        transformers=[
            (
                "num",
                Pipeline([
                    ("imputer", SimpleImputer(strategy="median")),
                    ("scaler", StandardScaler()),
                ]),
                list(num_cols),
            ),
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                list(cat_cols),
            ),
        ],
        remainder="drop",
    )


def _build_seasonal_lookup(df: pd.DataFrame) -> dict[tuple[str, str, int], float]:
    return {
        (str(r.geography_code), str(r.building_type), int(r.q_idx)): float(r.index_value)
        for r in df.itertuples(index=False)
    }


def _predict_seasonal_naive(
    eval_df: pd.DataFrame,
    horizon: int,
    lookup: dict[tuple[str, str, int], float],
) -> pd.Series:
    """Lookup y(t + horizon - 4), i.e., exact calendar quarter 1 year before the target."""
    preds = [
        lookup.get((str(r.geography_code), str(r.building_type), int(r.q_idx) + horizon - 4), np.nan)
        for r in eval_df.itertuples(index=False)
    ]
    return pd.Series(preds, index=eval_df.index, dtype="float64")


def fit_candidate_pipeline(
    train_df: pd.DataFrame,
    feature_cols: list[str],
    num_cols: list[str],
    target_col: str,
    estimator_factory: Callable[[], Any],
    target_mode: str,
) -> Any:
    """Fit a single candidate pipeline strictly on ``train_df``."""
    base_pipe = Pipeline([
        ("pre", build_preprocessor(num_cols, CAT_COLS)),
        ("reg", estimator_factory()),
    ])
    X_tr = train_df[feature_cols]
    y_tr = train_df[target_col].to_numpy(dtype=float)

    if target_mode == "residual_delta":
        model: Any = DeltaForecastRegressor(base_pipe, anchor_col="index_value")
        model.fit(X_tr, y_tr)
        return model
    if target_mode == "direct_level":
        base_pipe.fit(X_tr, y_tr)
        return base_pipe
    raise ValueError(f"Unknown target_mode: {target_mode}")


def select_best_config_via_cv(
    train_df: pd.DataFrame,
    horizon: int,
    experiments: dict[str, list[str]] | None = None,
    candidate_specs: list[CandidateSpec] | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any]]:
    """Select the winning (experiment, target_mode, model, hyperparameters) strictly on train CV.

    Notice: ``test_df`` is intentionally NOT an argument to this function, ensuring
    model selection and hyperparameter tuning cannot access any held-out test information.
    """
    experiments = experiments or EXPERIMENTS
    candidate_specs = candidate_specs or get_candidate_specs()
    target_col = f"target_index_h{horizon}"
    folds = expanding_window_splits(train_df, horizon=horizon)
    if not folds:
        raise RuntimeError(f"No expanding-window CV folds available inside training data for h={horizon}.")

    nv_maes: list[float] = []
    nv_rmses: list[float] = []
    for _, _, va_f in folds:
        nv_m = compute_metrics(va_f[target_col].to_numpy(dtype=float), va_f["index_value"].to_numpy(dtype=float))
        nv_maes.append(float(nv_m["mae"]))
        nv_rmses.append(float(nv_m["rmse"]))
    cv_naive_info = {
        "n_folds": len(folds),
        "val_periods": [f[0] for f in folds],
        "mean_cv_mae": round(float(np.mean(nv_maes)), 6),
        "mean_cv_rmse": round(float(np.mean(nv_rmses)), 6),
    }

    cv_records: list[dict[str, Any]] = []
    selected: dict[str, Any] | None = None
    best_score: tuple[float, float] | None = None

    for exp_name, num_cols in experiments.items():
        feature_cols = num_cols + CAT_COLS
        for target_mode in ("direct_level", "residual_delta"):
            for spec in candidate_specs:
                fold_maes: list[float] = []
                fold_rmses: list[float] = []
                fold_mapes: list[float] = []
                fold_details: list[dict[str, Any]] = []

                for val_p, tr_f, va_f in folds:
                    fitted = fit_candidate_pipeline(
                        tr_f, feature_cols, num_cols, target_col, spec.factory, target_mode
                    )
                    va_pred = fitted.predict(va_f[feature_cols])
                    va_true = va_f[target_col].to_numpy(dtype=float)
                    va_m = compute_metrics(va_true, va_pred)
                    fold_maes.append(float(va_m["mae"]))
                    fold_rmses.append(float(va_m["rmse"]))
                    if va_m["mape_pct"] is not None:
                        fold_mapes.append(float(va_m["mape_pct"]))
                    fold_details.append({
                        "val_target_period": val_p,
                        "n_train": int(len(tr_f)),
                        "n_val": int(len(va_f)),
                        "mae": va_m["mae"],
                        "rmse": va_m["rmse"],
                    })

                mean_mae = round(float(np.mean(fold_maes)), 6)
                mean_rmse = round(float(np.mean(fold_rmses)), 6)
                mean_mape = round(float(np.mean(fold_mapes)), 6) if fold_mapes else None
                model_key = f"h{horizon}__{exp_name}__{target_mode}__{spec.config_id}"

                record = {
                    "horizon": int(horizon),
                    "experiment": exp_name,
                    "target_mode": target_mode,
                    "model_name": spec.model_name,
                    "config_id": spec.config_id,
                    "params": dict(spec.params),
                    "model_key": model_key,
                    "n_folds": len(folds),
                    "mean_cv_mae": mean_mae,
                    "mean_cv_rmse": mean_rmse,
                    "mean_cv_mape_pct": mean_mape,
                    "is_cv_selected": False,
                    "fold_details": fold_details,
                    "feature_cols": feature_cols,
                    "num_cols": list(num_cols),
                }
                cv_records.append(record)

                score = (mean_rmse, mean_mae)
                if best_score is None or score < best_score:
                    best_score = score
                    selected = record

    assert selected is not None
    selected["is_cv_selected"] = True
    return selected, cv_records, cv_naive_info


def _record_prediction_rows(
    test_df: pd.DataFrame,
    horizon: int,
    experiment: str,
    target_mode: str,
    model_name: str,
    config_id: str,
    model_key: str,
    is_cv_selected: bool,
    y_true: np.ndarray,
    y_pred: np.ndarray,
) -> list[dict[str, Any]]:
    target_period_col = f"period_h{horizon}"
    rows: list[dict[str, Any]] = []
    for row, yt, yp in zip(test_df.itertuples(index=False), y_true, y_pred):
        rows.append({
            "horizon": int(horizon),
            "experiment": experiment,
            "target_mode": target_mode,
            "model_name": model_name,
            "config_id": config_id,
            "model_key": model_key,
            "is_cv_selected": bool(is_cv_selected),
            "geography_code": str(row.geography_code),
            "area": str(row.area),
            "building_type": str(row.building_type),
            "origin_period": str(row.period),
            "target_period": str(getattr(row, target_period_col)),
            "y_true": float(yt),
            "y_pred": float(yp),
            "abs_error": float(abs(yt - yp)),
        })
    return rows


def run_training(
    input_path: Path,
    output_dir: Path,
    models_dir: Path,
    candidate_specs: list[CandidateSpec] | None = None,
) -> dict[str, Any]:
    """Execute CV-first model selection, full-train refit, and one-shot held-out test evaluation."""
    input_path = Path(input_path)
    output_dir = Path(output_dir)
    models_dir = Path(models_dir)
    figures_dir = output_dir / "figures"

    output_dir.mkdir(parents=True, exist_ok=True)
    models_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_parquet(input_path)
    seasonal_lookup = _build_seasonal_lookup(df)
    candidate_specs = candidate_specs or get_candidate_specs()
    spec_by_id = {s.config_id: s for s in candidate_specs}

    cv_all_rows: list[dict[str, Any]] = []
    cv_naive_baselines: dict[str, Any] = {}
    comparison_rows: list[dict[str, Any]] = []
    prediction_rows: list[dict[str, Any]] = []
    splits_summary: dict[str, Any] = {}
    selected_models_by_horizon: dict[int, dict[str, Any]] = {}
    naive_baselines: dict[str, Any] = {}

    trained_selected_estimators: dict[int, Any] = {}
    trained_selected_features: dict[int, list[str]] = {}

    for h in HORIZONS:
        target_col = f"target_index_h{h}"
        period_col = f"period_h{h}"
        train_df, test_df = temporal_split_by_target(df, horizon=h)

        splits_summary[str(h)] = {
            "train_rows": int(len(train_df)),
            "test_rows": int(len(test_df)),
            "train_cities": int(train_df["geography_code"].nunique()),
            "test_cities": int(test_df["geography_code"].nunique()),
            "train_building_types": int(train_df["building_type"].nunique()),
            "test_building_types": int(test_df["building_type"].nunique()),
            "train_target_range": [str(train_df[period_col].min()), str(train_df[period_col].max())],
            "test_target_range": [str(test_df[period_col].min()), str(test_df[period_col].max())],
        }

        # STEP 1 (Pure Training CV Selection — test_df NOT accessed)
        selected_cv, cv_records, cv_nv = select_best_config_via_cv(
            train_df, horizon=h, experiments=EXPERIMENTS, candidate_specs=candidate_specs
        )
        cv_naive_baselines[str(h)] = cv_nv
        for rec in cv_records:
            cv_row = {
                k: v for k, v in rec.items()
                if k not in ("fold_details", "feature_cols", "num_cols", "params")
            }
            cv_row["params_json"] = json.dumps(rec["params"], sort_keys=True)
            cv_all_rows.append(cv_row)

        # STEP 2 (Refit selected configuration on full training set)
        sel_spec = spec_by_id[selected_cv["config_id"]]
        sel_exp = selected_cv["experiment"]
        sel_mode = selected_cv["target_mode"]
        sel_num = EXPERIMENTS[sel_exp]
        sel_feat = sel_num + CAT_COLS

        final_estimator = fit_candidate_pipeline(
            train_df, sel_feat, sel_num, target_col, sel_spec.factory, sel_mode
        )
        trained_selected_estimators[h] = final_estimator
        trained_selected_features[h] = sel_feat

        # STEP 3 (One-shot final evaluation on held-out test set 2026Q1-2026Q3)
        y_test_true = test_df[target_col].to_numpy(dtype=float)

        sel_pred = final_estimator.predict(test_df[sel_feat])
        sel_test_m = compute_metrics(y_test_true, sel_pred)
        selected_models_by_horizon[h] = {
            "horizon": h,
            "experiment": sel_exp,
            "target_mode": sel_mode,
            "model_name": sel_spec.model_name,
            "config_id": sel_spec.config_id,
            "params": dict(sel_spec.params),
            "model_key": selected_cv["model_key"],
            "selected_by": "expanding_window_cv_train_only",
            "cv_mean_mae": selected_cv["mean_cv_mae"],
            "cv_mean_rmse": selected_cv["mean_cv_rmse"],
            "cv_n_folds": selected_cv["n_folds"],
            "cv_fold_details": selected_cv["fold_details"],
            "feature_cols": sel_feat,
            "num_cols": sel_num,
            **sel_test_m,
        }

        naive_pred = test_df["index_value"].to_numpy(dtype=float)
        naive_m = compute_metrics(y_test_true, naive_pred)
        naive_baselines[str(h)] = naive_m
        comparison_rows.append({
            "horizon": h,
            "experiment": "baseline",
            "target_mode": "persistence",
            "model_name": "NaivePersistence",
            "config_id": "NaivePersistence",
            "model_key": f"h{h}__baseline__NaivePersistence",
            "eval_scope": "full_test",
            "is_cv_selected": False,
            **naive_m,
            "n_cities": int(test_df["geography_code"].nunique()),
            "n_building_types": int(test_df["building_type"].nunique()),
        })
        prediction_rows.extend(
            _record_prediction_rows(
                test_df, h, "baseline", "persistence", "NaivePersistence",
                "NaivePersistence", f"h{h}__baseline__NaivePersistence", False,
                y_test_true, naive_pred,
            )
        )

        s_series = _predict_seasonal_naive(test_df, h, seasonal_lookup)
        s_avail_mask = s_series.notna().to_numpy()
        if np.any(s_avail_mask):
            s_avail_m = compute_metrics(y_test_true[s_avail_mask], s_series[s_avail_mask].to_numpy())
            comparison_rows.append({
                "horizon": h,
                "experiment": "baseline",
                "target_mode": "seasonal_lag4",
                "model_name": "SeasonalNaive_ExactOnly",
                "config_id": "SeasonalNaive_ExactOnly",
                "model_key": f"h{h}__baseline__SeasonalNaive_ExactOnly",
                "eval_scope": "seasonal_available_subset",
                "is_cv_selected": False,
                **s_avail_m,
                "n_cities": int(test_df.loc[s_avail_mask, "geography_code"].nunique()),
                "n_building_types": int(test_df.loc[s_avail_mask, "building_type"].nunique()),
            })
        s_fallback_pred = s_series.fillna(test_df["index_value"]).to_numpy(dtype=float)
        s_fb_m = compute_metrics(y_test_true, s_fallback_pred)
        comparison_rows.append({
            "horizon": h,
            "experiment": "baseline",
            "target_mode": "seasonal_lag4_or_naive",
            "model_name": "SeasonalNaive_Fallback",
            "config_id": "SeasonalNaive_Fallback",
            "model_key": f"h{h}__baseline__SeasonalNaive_Fallback",
            "eval_scope": "full_test",
            "is_cv_selected": False,
            **s_fb_m,
            "n_cities": int(test_df["geography_code"].nunique()),
            "n_building_types": int(test_df["building_type"].nunique()),
        })

        # Diagnostic comparison across model families (strictly AFTER CV selection)
        best_cv_per_family: dict[tuple[str, str, str], dict[str, Any]] = {}
        for rec in cv_records:
            fkey = (rec["experiment"], rec["target_mode"], rec["model_name"])
            cur = best_cv_per_family.get(fkey)
            if cur is None or (rec["mean_cv_rmse"], rec["mean_cv_mae"]) < (cur["mean_cv_rmse"], cur["mean_cv_mae"]):
                best_cv_per_family[fkey] = rec

        for rec in best_cv_per_family.values():
            r_exp = rec["experiment"]
            r_mode = rec["target_mode"]
            r_spec = spec_by_id[rec["config_id"]]
            r_num = EXPERIMENTS[r_exp]
            r_feat = r_num + CAT_COLS
            is_sel = rec["model_key"] == selected_cv["model_key"]

            if is_sel:
                y_pred = sel_pred
                m = sel_test_m
            else:
                diag_est = fit_candidate_pipeline(
                    train_df, r_feat, r_num, target_col, r_spec.factory, r_mode
                )
                y_pred = diag_est.predict(test_df[r_feat])
                m = compute_metrics(y_test_true, y_pred)

            comparison_rows.append({
                "horizon": h,
                "experiment": r_exp,
                "target_mode": r_mode,
                "model_name": r_spec.model_name,
                "config_id": r_spec.config_id,
                "model_key": rec["model_key"],
                "eval_scope": "full_test",
                "is_cv_selected": bool(is_sel),
                **m,
                "n_cities": int(test_df["geography_code"].nunique()),
                "n_building_types": int(test_df["building_type"].nunique()),
            })
            prediction_rows.extend(
                _record_prediction_rows(
                    test_df, h, r_exp, r_mode, r_spec.model_name, r_spec.config_id,
                    rec["model_key"], bool(is_sel), y_test_true, y_pred,
                )
            )

    cv_df = pd.DataFrame(cv_all_rows)
    comparison_df = pd.DataFrame(comparison_rows)
    predictions_df = pd.DataFrame(prediction_rows)

    bt_rows: list[pd.DataFrame] = []
    for h in HORIZONS:
        bk = selected_models_by_horizon[h]["model_key"]
        sub_ml = predictions_df[(predictions_df["horizon"] == h) & (predictions_df["model_key"] == bk)]
        sub_nv = predictions_df[(predictions_df["horizon"] == h) & (predictions_df["model_name"] == "NaivePersistence")]
        b_ml = evaluate_predictions_breakdown(sub_ml, ["building_type"]).rename(
            columns={"mae": "ml_mae", "rmse": "ml_rmse"}
        )
        b_nv = evaluate_predictions_breakdown(sub_nv, ["building_type"]).rename(
            columns={"mae": "naive_mae", "rmse": "naive_rmse"}
        )
        merged_bt = b_ml[["building_type", "n_eval", "ml_mae", "ml_rmse"]].merge(
            b_nv[["building_type", "naive_mae", "naive_rmse"]], on="building_type"
        )
        merged_bt.insert(0, "horizon", h)
        bt_rows.append(merged_bt)
    btype_breakdown = pd.concat(bt_rows, ignore_index=True)

    def _city_cmp(h: int) -> pd.DataFrame:
        bk = selected_models_by_horizon[h]["model_key"]
        sub_ml = predictions_df[(predictions_df["horizon"] == h) & (predictions_df["model_key"] == bk)]
        sub_nv = predictions_df[(predictions_df["horizon"] == h) & (predictions_df["model_name"] == "NaivePersistence")]
        c_ml = evaluate_predictions_breakdown(sub_ml, ["geography_code", "area"]).rename(
            columns={"mae": "ml_mae", "rmse": "ml_rmse"}
        )
        c_nv = evaluate_predictions_breakdown(sub_nv, ["geography_code", "area"]).rename(
            columns={"mae": "naive_mae", "rmse": "naive_rmse"}
        )
        return c_ml[["geography_code", "area", "n_eval", "ml_mae", "ml_rmse"]].merge(
            c_nv[["geography_code", "naive_mae", "naive_rmse"]], on="geography_code"
        )

    city_h1 = _city_cmp(1)
    city_h4 = _city_cmp(4)

    model_artifacts: dict[str, str] = {}
    for h in HORIZONS:
        artifact_path = models_dir / f"model_h{h}.joblib"
        joblib.dump(trained_selected_estimators[h], artifact_path)
        model_artifacts[str(h)] = str(artifact_path.as_posix())

    registry = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "target_vintage": "2026Q3",
        "selection_method": "expanding_window_cv_train_only",
        "models": {
            str(h): {
                **selected_models_by_horizon[h],
                "artifact_path": model_artifacts[str(h)],
                "feature_cols": trained_selected_features[h],
            }
            for h in HORIZONS
        },
    }
    (models_dir / "registry.json").write_text(
        json.dumps(registry, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    created_figs = generate_visualizations(
        comparison_df, predictions_df, selected_models_by_horizon, figures_dir
    )

    metrics_payload: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "input_dataset": str(input_path.as_posix()),
        "selection_protocol": (
            "All feature sets, target formulations, algorithms, and hyperparameters are selected "
            "exclusively via expanding-window CV on train target <= 2025Q4 before evaluating final test 2026Q1-2026Q3."
        ),
        "splits": splits_summary,
        "cv_naive_baselines": cv_naive_baselines,
        "cv_candidate_results": cv_all_rows,
        "naive_baselines": naive_baselines,
        "selected_models_by_horizon": {str(h): v for h, v in selected_models_by_horizon.items()},
        "building_type_breakdown": btype_breakdown.to_dict(orient="records"),
        "city_breakdown_h1": city_h1.to_dict(orient="records"),
        "city_breakdown_h4": city_h4.to_dict(orient="records"),
        "figures": created_figs,
        "model_artifacts": model_artifacts,
    }

    comparison_df.to_csv(output_dir / "model_comparison.csv", index=False)
    predictions_df.to_parquet(output_dir / "predictions_test.parquet", index=False)
    (output_dir / "model_metrics.json").write_text(
        json.dumps(metrics_payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    summary_md = render_model_summary_md(
        metrics_payload, cv_df, comparison_df, city_h1, city_h4, btype_breakdown
    )
    (output_dir / "model_summary.md").write_text(summary_md, encoding="utf-8")

    return metrics_payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Train and evaluate IHPR multi-horizon forecasting models (pure CV selection)."
    )
    parser.add_argument(
        "--input-path",
        type=Path,
        default=Path("data/ml/features_lag_only.parquet"),
        help="Path to main lag-only features Parquet",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("data/ml"),
        help="Directory for metrics, predictions, summary, and figures",
    )
    parser.add_argument(
        "--models-dir",
        type=Path,
        default=Path("models/ihpr"),
        help="Directory for persisted .joblib models and registry",
    )
    args = parser.parse_args(argv)

    payload = run_training(args.input_path, args.output_dir, args.models_dir)
    for h in HORIZONS:
        b = payload["selected_models_by_horizon"][str(h)]
        nv = payload["naive_baselines"][str(h)]
        print(
            f"[h={h}] cv_selected={b['config_id']}({b['experiment']},{b['target_mode']}) "
            f"CV_MAE={b['cv_mean_mae']:.4f} | Test_MAE={b['mae']:.4f} Test_RMSE={b['rmse']:.4f} "
            f"| Naive Test_MAE={nv['mae']:.4f} Test_RMSE={nv['rmse']:.4f}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
