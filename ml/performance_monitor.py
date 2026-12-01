"""Post-actuals model performance and residual monitoring (Tahap 3).

Strictly separated from pre-target feature drift: performance monitoring refuses
to claim performance drift when actual target values are unavailable or below the
minimum required evaluation sample size.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from ml.evaluate import compute_metrics


@dataclass(frozen=True)
class PerformanceMonitorConfig:
    """Configurable thresholds for post-actuals model performance degradation checks."""

    min_eval_samples: int = 15
    warning_ratio: float = 1.15
    drift_ratio: float = 1.35


def evaluate_actuals_window(
    df_actuals: pd.DataFrame,
    naive_pred_col: str = "naive_pred",
    config: PerformanceMonitorConfig | None = None,
) -> dict[str, Any]:
    """Compute MAE, RMSE, MAPE, residuals, and naive comparison on realized target rows."""
    config = config or PerformanceMonitorConfig()

    if df_actuals.empty or "y_true" not in df_actuals.columns or "y_pred" not in df_actuals.columns:
        return {
            "status": "awaiting_actuals",
            "n_eval": 0,
            "reason": "Target actuals not available.",
        }

    valid = df_actuals[
        df_actuals["y_true"].notna()
        & df_actuals["y_pred"].notna()
        & np.isfinite(pd.to_numeric(df_actuals["y_true"], errors="coerce"))
        & np.isfinite(pd.to_numeric(df_actuals["y_pred"], errors="coerce"))
    ].copy()

    if len(valid) == 0:
        return {
            "status": "awaiting_actuals",
            "n_eval": 0,
            "reason": "All target actuals are NULL or non-finite.",
        }

    if len(valid) < config.min_eval_samples:
        return {
            "status": "insufficient_actuals",
            "n_eval": int(len(valid)),
            "reason": f"Available actuals ({len(valid)}) < min_eval_samples ({config.min_eval_samples}).",
        }

    y_true = valid["y_true"].to_numpy(dtype=float)
    y_pred = valid["y_pred"].to_numpy(dtype=float)
    residuals = y_true - y_pred

    metrics = compute_metrics(y_true, y_pred)
    metrics.update({
        "status": "evaluated",
        "mean_residual": round(float(np.mean(residuals)), 6),
        "std_residual": round(float(np.std(residuals)), 6),
        "max_abs_residual": round(float(np.max(np.abs(residuals))), 6),
    })

    if naive_pred_col in valid.columns and valid[naive_pred_col].notna().all():
        nv_metrics = compute_metrics(y_true, valid[naive_pred_col].to_numpy(dtype=float))
        metrics["naive_mae"] = nv_metrics["mae"]
        metrics["naive_rmse"] = nv_metrics["rmse"]
        metrics["naive_mape_pct"] = nv_metrics["mape_pct"]
        metrics["mae_vs_naive_ratio"] = round(metrics["mae"] / nv_metrics["mae"], 4) if nv_metrics["mae"] else None
        metrics["rmse_vs_naive_ratio"] = round(metrics["rmse"] / nv_metrics["rmse"], 4) if nv_metrics["rmse"] else None

    return metrics


def _classify_degradation(
    latest_metrics: dict[str, Any],
    ref_mae: float | None,
    ref_rmse: float | None,
    config: PerformanceMonitorConfig,
) -> dict[str, Any]:
    """Compare realized performance against training CV / final test baseline."""
    if latest_metrics.get("status") != "evaluated":
        return {
            "drift_status": latest_metrics.get("status", "awaiting_actuals"),
            "mae_ratio_vs_ref": None,
            "rmse_ratio_vs_ref": None,
        }

    mae_ratio = (latest_metrics["mae"] / ref_mae) if ref_mae and ref_mae > 0 else None
    rmse_ratio = (latest_metrics["rmse"] / ref_rmse) if ref_rmse and ref_rmse > 0 else None

    ratios = [r for r in (mae_ratio, rmse_ratio) if r is not None]
    max_ratio = max(ratios) if ratios else 1.0

    if max_ratio >= config.drift_ratio:
        status = "performance_drift_detected"
    elif max_ratio >= config.warning_ratio:
        status = "warning"
    else:
        status = "normal"

    return {
        "drift_status": status,
        "mae_ratio_vs_ref": round(mae_ratio, 4) if mae_ratio is not None else None,
        "rmse_ratio_vs_ref": round(rmse_ratio, 4) if rmse_ratio is not None else None,
    }


def run_performance_monitoring(
    predictions_path: Path,
    metrics_path: Path,
    output_path: Path,
    config: PerformanceMonitorConfig | None = None,
    incoming_actuals_df: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """Monitor champion performance across CV baseline, final test, and latest realized period."""
    config = config or PerformanceMonitorConfig()
    pred_df = pd.read_parquet(predictions_path)
    metrics_json = json.loads(Path(metrics_path).read_text(encoding="utf-8"))

    # Pair CV-selected champion predictions with NaivePersistence on identical rows
    join_keys = ["horizon", "geography_code", "building_type", "origin_period", "target_period"]
    champ = pred_df[pred_df["is_cv_selected"]].copy()
    naive = pred_df[pred_df["model_name"] == "NaivePersistence"][join_keys + ["y_pred"]].rename(
        columns={"y_pred": "naive_pred"}
    )
    paired = champ.merge(naive, on=join_keys, how="left", validate="one_to_one")

    horizons_report: dict[str, Any] = {}
    overall_statuses: list[str] = []

    for h in (1, 2, 4):
        h_str = str(h)
        sel_info = metrics_json["selected_models_by_horizon"][h_str]
        cv_ref = {
            "cv_mean_mae": sel_info["cv_mean_mae"],
            "cv_mean_rmse": sel_info["cv_mean_rmse"],
            "cv_n_folds": sel_info["cv_n_folds"],
        }
        test_ref = {
            "test_mae": sel_info["mae"],
            "test_rmse": sel_info["rmse"],
            "test_mape_pct": sel_info["mape_pct"],
            "n_eval": sel_info["n_eval"],
            "naive_mae": metrics_json["naive_baselines"][h_str]["mae"],
            "naive_rmse": metrics_json["naive_baselines"][h_str]["rmse"],
        }

        h_df = paired[paired["horizon"] == h].copy()
        if incoming_actuals_df is not None:
            inc_h = incoming_actuals_df[incoming_actuals_df["horizon"] == h].copy()
            latest_window_df = inc_h
            latest_label = "incoming_actuals"
        else:
            latest_period = str(h_df["target_period"].max()) if not h_df.empty else None
            latest_window_df = h_df[h_df["target_period"] == latest_period].copy() if latest_period else h_df
            latest_label = latest_period or "none"

        # Per-quarter history inside test window
        quarterly_history: list[dict[str, Any]] = []
        for tp, q_grp in h_df.groupby("target_period", sort=True):
            qm = evaluate_actuals_window(q_grp, config=config)
            quarterly_history.append({"target_period": str(tp), **qm})

        latest_eval = evaluate_actuals_window(latest_window_df, config=config)
        vs_cv = _classify_degradation(latest_eval, cv_ref["cv_mean_mae"], cv_ref["cv_mean_rmse"], config)
        vs_test = _classify_degradation(latest_eval, test_ref["test_mae"], test_ref["test_rmse"], config)

        # Combine status conservatively: awaiting_actuals stays awaiting_actuals
        if latest_eval.get("status") != "evaluated":
            h_status = latest_eval.get("status", "awaiting_actuals")
        elif "performance_drift_detected" in (vs_cv["drift_status"], vs_test["drift_status"]):
            h_status = "performance_drift_detected"
        elif "warning" in (vs_cv["drift_status"], vs_test["drift_status"]):
            h_status = "warning"
        else:
            h_status = "normal"

        overall_statuses.append(h_status)
        horizons_report[h_str] = {
            "model_key": sel_info["model_key"],
            "status": h_status,
            "baseline_cv": cv_ref,
            "baseline_final_test": test_ref,
            "latest_observed_period": latest_label,
            "latest_observed_metrics": latest_eval,
            "comparison_vs_cv": vs_cv,
            "comparison_vs_final_test": vs_test,
            "quarterly_history": quarterly_history,
        }

    if all(s == "awaiting_actuals" for s in overall_statuses):
        overall = "awaiting_actuals"
    elif "performance_drift_detected" in overall_statuses:
        overall = "performance_drift_detected"
    elif "warning" in overall_statuses:
        overall = "warning"
    elif "insufficient_actuals" in overall_statuses or "awaiting_actuals" in overall_statuses:
        overall = "insufficient_actuals"
    else:
        overall = "normal"

    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "monitoring_type": "post_actuals_performance_monitoring",
        "overall_status": overall,
        "config": asdict(config),
        "post_test_actuals_note": (
            "No post-2026Q3 actuals are present in Gold yet; latest_observed_period reflects "
            "the most recent realized quarter (2026Q3) unless incoming actuals are supplied."
        ),
        "horizons": horizons_report,
    }

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run post-actuals IHPR model performance monitoring (Tahap 3)."
    )
    parser.add_argument("--predictions-path", type=Path, default=Path("data/ml/predictions_test.parquet"))
    parser.add_argument("--metrics-path", type=Path, default=Path("data/ml/model_metrics.json"))
    parser.add_argument("--output-path", type=Path, default=Path("data/ml/performance_monitor_report.json"))
    args = parser.parse_args(argv)

    report = run_performance_monitoring(args.predictions_path, args.metrics_path, args.output_path)
    print(f"[PERF] overall_status={report['overall_status']}")
    for h_str, hr in report["horizons"].items():
        lm = hr["latest_observed_metrics"]
        print(
            f"  [h={h_str}] status={hr['status']} latest={hr['latest_observed_period']} "
            f"MAE={lm.get('mae')} RMSE={lm.get('rmse')} NaiveMAE={lm.get('naive_mae')}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
