"""Walk-forward multi-cycle retraining for IHPR forecasting.

Each cycle replays a scheduled retraining at a historical origin quarter:

- training set  = rows whose target label was already observed at the origin
  (``period_h{h} <= origin``), so no future label leaks into training;
- forward test  = rows whose feature period equals the origin and whose target
  exists, i.e. exactly what the model could have predicted at that origin;
- selection     = expanding-window cross-validation strictly inside the cycle's
  training rows.

Champion artifacts (``models/ihpr/model_h*.joblib`` and ``registry.json``) are never
written by this module. Every cycle writes an isolated challenger plus parquet/ORC
artifacts under the cycle output directory.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.orc as pa_orc

from ml.dataset_builder import run_build
from ml.evaluate import compute_metrics
from ml.experiment_tracking import log_cycle_run, log_cycles_summary
from ml.train import (
    CAT_COLS,
    EXPERIMENTS,
    HORIZONS,
    CandidateSpec,
    fit_candidate_pipeline,
    get_candidate_specs,
)

LOGGER = logging.getLogger(__name__)

DEFAULT_ORIGINS = ("2024Q3", "2024Q4", "2025Q1", "2025Q2", "2025Q3")


def _write_table(df: pd.DataFrame, path: Path) -> None:
    """Write a dataframe as parquet and, when possible, as ORC next to it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path, index=False)
    orc_path = path.with_suffix(".orc")
    pa_orc.write_table(pa.Table.from_pandas(df, preserve_index=False), orc_path)


def _select_via_expanding_cv(
    train_df: pd.DataFrame,
    horizon: int,
    experiments: dict[str, list[str]],
    candidate_specs: list[CandidateSpec],
    n_folds: int = 3,
    min_train_rows: int = 60,
) -> dict[str, Any]:
    """Select a configuration by expanding-window CV inside the cycle training rows."""
    target_col = f"target_index_h{horizon}"
    period_col = f"period_h{horizon}"

    val_periods = sorted(train_df[period_col].dropna().unique().tolist())
    folds: list[tuple[str, pd.DataFrame, pd.DataFrame]] = []
    for val_p in val_periods:
        tr = train_df[train_df[period_col] < val_p]
        va = train_df[train_df[period_col] == val_p]
        if len(tr) >= min_train_rows and len(va) > 0:
            folds.append((val_p, tr.reset_index(drop=True), va.reset_index(drop=True)))
    if len(folds) > n_folds:
        folds = folds[-n_folds:]
    if not folds:
        raise RuntimeError(f"No expanding-window CV fold available for h={horizon} inside cycle training rows.")

    best: dict[str, Any] | None = None
    best_score: tuple[float, float] | None = None
    for exp_name, num_cols in experiments.items():
        feature_cols = num_cols + CAT_COLS
        for target_mode in ("direct_level", "residual_delta"):
            for spec in candidate_specs:
                maes: list[float] = []
                rmses: list[float] = []
                for _, tr_f, va_f in folds:
                    fitted = fit_candidate_pipeline(
                        tr_f, feature_cols, num_cols, target_col, spec.factory, target_mode
                    )
                    m = compute_metrics(
                        va_f[target_col].to_numpy(dtype=float),
                        fitted.predict(va_f[feature_cols]),
                    )
                    maes.append(float(m["mae"]))
                    rmses.append(float(m["rmse"]))
                score = (round(float(np.mean(rmses)), 6), round(float(np.mean(maes)), 6))
                if best_score is None or score < best_score:
                    best_score = score
                    best = {
                        "horizon": int(horizon),
                        "experiment": exp_name,
                        "target_mode": target_mode,
                        "model_name": spec.model_name,
                        "config_id": spec.config_id,
                        "params": dict(spec.params),
                        "feature_cols": feature_cols,
                        "num_cols": list(num_cols),
                        "n_folds": len(folds),
                        "val_periods": [f[0] for f in folds],
                        "mean_cv_mae": score[1],
                        "mean_cv_rmse": score[0],
                    }
    assert best is not None
    return best


def _cycle_rows(df: pd.DataFrame, origin: str, horizon: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split rows into (training rows known at origin, forward rows predicted at origin)."""
    target_col = f"target_index_h{horizon}"
    period_col = f"period_h{horizon}"
    labeled = df[df[target_col].notna() & df[period_col].notna()].copy()
    train_df = labeled[labeled[period_col] <= origin].reset_index(drop=True)
    test_df = labeled[labeled["period"] == origin].reset_index(drop=True)
    return train_df, test_df


def run_cycle(
    df: pd.DataFrame,
    origin: str,
    cycle_dir: Path,
    champion_models: dict[int, Any],
    champion_registry: dict[str, Any],
    experiments: dict[str, list[str]],
    candidate_specs: list[CandidateSpec],
    tracking_uri: str | None = None,
) -> dict[str, Any]:
    """Run one retraining cycle at ``origin`` and write its isolated artifacts."""
    cycle_dir.mkdir(parents=True, exist_ok=True)
    horizon_rows: list[dict[str, Any]] = []
    prediction_frames: list[pd.DataFrame] = []

    for h in HORIZONS:
        target_col = f"target_index_h{h}"
        period_col = f"period_h{h}"
        train_df, test_df = _cycle_rows(df, origin, h)
        if train_df.empty or test_df.empty:
            continue

        selected = _select_via_expanding_cv(train_df, h, experiments, candidate_specs)
        feature_cols = selected["feature_cols"]
        fitted = fit_candidate_pipeline(
            train_df,
            feature_cols,
            selected["num_cols"],
            target_col,
            next(s.factory for s in candidate_specs if s.config_id == selected["config_id"]),
            selected["target_mode"],
        )
        joblib.dump(fitted, cycle_dir / f"model_h{h}.joblib")

        y_true = test_df[target_col].to_numpy(dtype=float)
        ch_pred = fitted.predict(test_df[feature_cols])
        ch_m = compute_metrics(y_true, ch_pred)

        nv_pred = test_df["index_value"].to_numpy(dtype=float)
        nv_m = compute_metrics(y_true, nv_pred)

        champ_info = champion_registry["models"][str(h)]
        champ_pred = champion_models[h].predict(test_df[champ_info["feature_cols"]])
        cp_m = compute_metrics(y_true, champ_pred)
        champion_in_sample = str(train_df[period_col].max()) >= "2026Q1"

        pred_df = pd.DataFrame({
            "cycle_origin": origin,
            "horizon": h,
            "geography_code": test_df["geography_code"].to_numpy(),
            "geography_name": test_df["geography_name"].to_numpy(),
            "building_type": test_df["building_type"].to_numpy(),
            "feature_period": test_df["period"].to_numpy(),
            "target_period": test_df[period_col].to_numpy(),
            "y_true": y_true,
            "y_pred_challenger": ch_pred,
            "y_pred_naive": nv_pred,
            "y_pred_champion_reference": champ_pred,
        })
        pred_df["abs_err_challenger"] = (pred_df["y_true"] - pred_df["y_pred_challenger"]).abs()
        pred_df["abs_err_naive"] = (pred_df["y_true"] - pred_df["y_pred_naive"]).abs()
        pred_df["beats_naive"] = pred_df["abs_err_challenger"] <= pred_df["abs_err_naive"]
        _write_table(pred_df, cycle_dir / f"predictions_h{h}.parquet")
        prediction_frames.append(pred_df)

        horizon_rows.append({
            "cycle_origin": origin,
            "horizon": h,
            "n_train": int(len(train_df)),
            "n_eval": int(len(test_df)),
            "train_target_max_period": str(train_df[period_col].max()),
            "test_target_period": str(test_df[period_col].min()) if len(test_df) else None,
            "selected_config_id": selected["config_id"],
            "selected_experiment": selected["experiment"],
            "selected_target_mode": selected["target_mode"],
            "cv_mean_mae": selected["mean_cv_mae"],
            "cv_mean_rmse": selected["mean_cv_rmse"],
            "challenger_mae": ch_m["mae"],
            "challenger_rmse": ch_m["rmse"],
            "challenger_mape_pct": ch_m["mape_pct"],
            "naive_mae": nv_m["mae"],
            "naive_rmse": nv_m["rmse"],
            "champion_reference_mae": cp_m["mae"],
            "champion_reference_rmse": cp_m["rmse"],
            "champion_reference_is_in_sample": champion_in_sample,
            "beats_naive_baseline": bool(ch_m["mae"] <= nv_m["mae"]),
        })

        # Experiment tracking: satu MLflow run per (origin, horizon).
        # Gagal tracking tidak boleh menggagalkan siklus retraining.
        try:
            log_cycle_run(
                origin=origin,
                horizon=h,
                metrics={
                    "challenger_mae": ch_m["mae"],
                    "challenger_rmse": ch_m["rmse"],
                    "challenger_mape_pct": ch_m["mape_pct"],
                    "naive_mae": nv_m["mae"],
                    "champion_reference_mae": cp_m["mae"],
                    "cv_mean_mae": selected["mean_cv_mae"],
                    "n_train": len(train_df),
                    "n_eval": len(test_df),
                },
                params={
                    "cycle_origin": origin,
                    "horizon": h,
                    "selected_config_id": selected["config_id"],
                    "selected_experiment": selected["experiment"],
                    "selected_target_mode": selected["target_mode"],
                    "n_features": len(feature_cols),
                },
                tracking=tracking_uri,
            )
        except Exception as exc:  # noqa: BLE001 - tracking opsional
            LOGGER.warning("MLflow tracking gagal untuk %s h%s: %s", origin, h, exc)

    metrics_df = pd.DataFrame(horizon_rows)
    _write_table(metrics_df, cycle_dir / "cycle_metrics.parquet")
    if prediction_frames:
        _write_table(pd.concat(prediction_frames, ignore_index=True), cycle_dir / "cycle_predictions.parquet")

    report = {
        "cycle_origin": origin,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "cycle_dir": str(cycle_dir.as_posix()),
        "auto_promoted": False,
        "champion_untouched": True,
        "n_horizons_evaluated": int(len(horizon_rows)),
        "horizon_metrics": horizon_rows,
    }
    (cycle_dir / "cycle_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return report


def render_cycles_summary_md(summary: dict[str, Any]) -> str:
    """Render the multi-cycle retraining summary as Markdown."""
    lines = [
        "# Laporan Retraining Walk-Forward Multi-Siklus",
        "",
        f"- **Waktu eksekusi (UTC):** {summary['generated_at_utc']}",
        f"- **Jumlah siklus:** {summary['n_cycles']}",
        f"- **Origin quarter:** {', '.join(summary['origins'])}",
        f"- **Champion disentuh:** `{summary['champion_untouched']}` | **Auto-promoted:** `{summary['auto_promoted']}`",
        "",
        "Setiap siklus dilatih ulang hanya dengan label yang sudah teramati pada origin quarter tersebut, "
        "lalu dievaluasi ke depan (forward test) pada periode berikutnya.",
        "",
        "## 1. Metrik per Siklus",
        "",
        "| Origin | h | n_train | n_eval | Config | MAE Challenger | MAE Naive | Menang vs Naive | MAE Champion(ref) |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for row in summary["horizon_metrics"]:
        lines.append(
            f"| {row['cycle_origin']} | {row['horizon']} | {row['n_train']} | {row['n_eval']} | "
            f"`{row['selected_config_id']}` | {row['challenger_mae']:.4f} | {row['naive_mae']:.4f} | "
            f"`{row['beats_naive_baseline']}` | {row['champion_reference_mae']:.4f} |"
        )

    lines.extend([
        "",
        "## 2. Ringkasan per Horizon",
        "",
        "| Horizon | Siklus | Rata-rata MAE Challenger | Rata-rata MAE Naive | Siklus menang atas Naive |",
        "|---|---|---|---|---|",
    ])
    for h, agg in summary["by_horizon"].items():
        lines.append(
            f"| h={h} | {agg['n_cycles']} | {agg['mean_challenger_mae']:.4f} | {agg['mean_naive_mae']:.4f} | "
            f"{agg['n_cycles_beating_naive']}/{agg['n_cycles']} |"
        )

    lines.extend([
        "",
        "## 3. Catatan Governance",
        "",
        "- Tidak ada satu pun siklus yang menulis ke `models/ihpr/model_h*.joblib` atau `registry.json` (Champion utuh).",
        "- Promosi model tetap manual; artefak tiap siklus terpisah di `data/ml/retraining_cycles/cycle_<origin>/`.",
        "- Kolom `champion_reference_*` memakai model Champion tetap. Untuk origin sebelum `2026Q1` model itu masih "
        "in-sample, jadi nilainya optimistic dan hanya dipakai sebagai pembanding kasar.",
        "- Statistik Champion pada tabel per siklus bukan hasil backtest walk-forward Champion.",
        "",
    ])
    return "\n".join(lines)


def run_cycles(
    gold_dir: Path,
    registry_path: Path,
    output_dir: Path,
    origins: tuple[str, ...] = DEFAULT_ORIGINS,
    build_dataset: bool = True,
    tracking_uri: str | None = None,
) -> dict[str, Any]:
    """Run every walk-forward retraining cycle and write parquet/ORC artifacts."""
    gold_dir = Path(gold_dir)
    registry_path = Path(registry_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    staging = output_dir / "dataset"
    if build_dataset or not (staging / "features_lag_only.parquet").exists():
        staging.mkdir(parents=True, exist_ok=True)
        ds_report = run_build(gold_dir, staging)
        if not ds_report["all_checks_passed"]:
            raise RuntimeError("Dataset validation failed; aborting multi-cycle retraining.")
    df = pd.read_parquet(staging / "features_lag_only.parquet")

    champion_registry = json.loads(registry_path.read_text(encoding="utf-8"))
    champion_models = {h: joblib.load(Path(champion_registry["models"][str(h)]["artifact_path"])) for h in HORIZONS}

    experiments = EXPERIMENTS
    specs = get_candidate_specs()

    cycle_reports: list[dict[str, Any]] = []
    metric_frames: list[pd.DataFrame] = []
    for origin in origins:
        cycle_dir = output_dir / f"cycle_{origin}"
        rep = run_cycle(df, origin, cycle_dir, champion_models, champion_registry, experiments, specs, tracking_uri=tracking_uri)
        cycle_reports.append(rep)
        cycle_metrics = pd.read_parquet(cycle_dir / "cycle_metrics.parquet")
        metric_frames.append(cycle_metrics)

    metrics_all = pd.concat(metric_frames, ignore_index=True)
    _write_table(metrics_all, output_dir / "cycles_metrics.parquet")

    pred_frames = []
    for origin in origins:
        p = output_dir / f"cycle_{origin}" / "cycle_predictions.parquet"
        if p.exists():
            pred_frames.append(pd.read_parquet(p))
    if pred_frames:
        _write_table(pd.concat(pred_frames, ignore_index=True), output_dir / "cycles_predictions.parquet")

    by_horizon: dict[str, Any] = {}
    for h, grp in metrics_all.groupby("horizon"):
        by_horizon[str(int(h))] = {
            "n_cycles": int(len(grp)),
            "mean_challenger_mae": round(float(grp["challenger_mae"].mean()), 6),
            "mean_naive_mae": round(float(grp["naive_mae"].mean()), 6),
            "n_cycles_beating_naive": int(grp["beats_naive_baseline"].sum()),
        }

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "n_cycles": len(cycle_reports),
        "origins": list(origins),
        "auto_promoted": False,
        "champion_untouched": True,
        "artifact_formats": ["parquet", "orc"],
        "by_horizon": by_horizon,
        "horizon_metrics": metrics_all.to_dict(orient="records"),
        "cycles": [
            {
                "cycle_origin": r["cycle_origin"],
                "cycle_dir": r["cycle_dir"],
                "n_horizons_evaluated": r["n_horizons_evaluated"],
            }
            for r in cycle_reports
        ],
    }
    (output_dir / "cycles_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (output_dir / "cycles_summary.md").write_text(render_cycles_summary_md(summary), encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Walk-forward multi-cycle retraining for IHPR forecasting."
    )
    parser.add_argument("--gold-dir", type=Path, default=Path("data/gold/parquet"))
    parser.add_argument("--registry-path", type=Path, default=Path("models/ihpr/registry.json"))
    parser.add_argument("--output-dir", type=Path, default=Path("data/ml/retraining_cycles"))
    parser.add_argument(
        "--origins",
        nargs="*",
        default=list(DEFAULT_ORIGINS),
        help="Origin quarters (feature period) to replay as retraining cycles.",
    )
    parser.add_argument(
        "--tracking-uri",
        default=None,
        help=(
            "MLflow tracking URI. Kosong = pakai env MLFLOW_TRACKING_URI, "
            "kalau tidak ada pakai file store lokal data/ml/mlruns."
        ),
    )
    args = parser.parse_args(argv)

    summary = run_cycles(
        gold_dir=args.gold_dir,
        registry_path=args.registry_path,
        output_dir=args.output_dir,
        origins=tuple(args.origins),
        tracking_uri=args.tracking_uri,
    )
    try:
        log_cycles_summary(summary, tracking=args.tracking_uri)
    except Exception as exc:  # noqa: BLE001 - tracking opsional
        LOGGER.warning("MLflow summary tracking gagal: %s", exc)
    print(
        f"[RETRAIN-CYCLES] cycles={summary['n_cycles']} | origins={','.join(summary['origins'])} | "
        f"auto_promoted={summary['auto_promoted']}"
    )
    for h, agg in summary["by_horizon"].items():
        print(
            f"  h={h} cycles={agg['n_cycles']} mean_mae_challenger={agg['mean_challenger_mae']} "
            f"mean_mae_naive={agg['mean_naive_mae']} beats_naive={agg['n_cycles_beating_naive']}/{agg['n_cycles']}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
