"""Feature drift detection (PSI + KS test) and Gold vintage/fingerprint monitoring (Tahap 3).

Feature drift is strictly pre-target (monitors input distribution shifts relative
to the training baseline without requiring future actual target values).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

from ml.evaluate import temporal_split_by_target

MONITORED_FEATURES = [
    "index_value",
    "bi_qoq_pct",
    "bi_yoy_pct",
    "rolling_mean_bi_qoq_4q",
]


@dataclass(frozen=True)
class DriftConfig:
    """Configurable thresholds for combined PSI + KS-test feature drift checks."""

    n_bins: int = 10
    min_samples: int = 30
    psi_warning: float = 0.10
    psi_drift: float = 0.25
    ks_alpha_warning: float = 0.05
    ks_alpha_drift: float = 0.01
    ks_min_stat_for_drift: float = 0.15


def _clean_finite_array(values: pd.Series | np.ndarray) -> tuple[np.ndarray, int, int]:
    """Filter out NaN and +/-Inf values, returning (finite_arr, null_count, inf_count)."""
    arr = pd.to_numeric(pd.Series(values), errors="coerce").to_numpy(dtype=float)
    null_count = int(np.isnan(arr).sum())
    inf_count = int(np.isinf(arr).sum())
    finite = arr[np.isfinite(arr)]
    return finite, null_count, inf_count


def compute_psi(
    baseline: np.ndarray,
    current: np.ndarray,
    n_bins: int = 10,
    eps: float = 1e-6,
) -> float:
    """Compute Population Stability Index using quantile bin edges derived strictly from baseline."""
    if len(baseline) == 0 or len(current) == 0:
        raise ValueError("Baseline and current arrays must be non-empty.")

    quantiles = np.linspace(0.0, 1.0, n_bins + 1)
    edges = np.quantile(baseline, quantiles)
    edges = np.unique(edges)
    if len(edges) < 2:
        # Constant baseline: split around the constant value
        val = float(baseline[0])
        edges = np.array([-np.inf, val - 1e-9, val + 1e-9, np.inf], dtype=float)
    else:
        edges[0] = -np.inf
        edges[-1] = np.inf

    base_counts, _ = np.histogram(baseline, bins=edges)
    curr_counts, _ = np.histogram(current, bins=edges)

    base_pct = np.clip(base_counts / float(len(baseline)), eps, None)
    curr_pct = np.clip(curr_counts / float(len(current)), eps, None)
    # Re-normalize after clipping so distributions sum to 1.0
    base_pct = base_pct / base_pct.sum()
    curr_pct = curr_pct / curr_pct.sum()

    psi = float(np.sum((curr_pct - base_pct) * np.log(curr_pct / base_pct)))
    return round(psi, 6)


def evaluate_feature_drift(
    baseline_df: pd.DataFrame,
    current_df: pd.DataFrame,
    features: list[str] | None = None,
    config: DriftConfig | None = None,
) -> dict[str, Any]:
    """Compare incoming feature distributions against the training baseline using PSI and KS test."""
    features = features or list(MONITORED_FEATURES)
    config = config or DriftConfig()

    per_feature: dict[str, Any] = {}
    statuses: list[str] = []

    for feat in features:
        if feat not in baseline_df.columns or feat not in current_df.columns:
            per_feature[feat] = {
                "status": "insufficient_data",
                "reason": "missing_feature_column",
                "n_baseline": int(len(baseline_df)) if feat in baseline_df.columns else 0,
                "n_current": int(len(current_df)) if feat in current_df.columns else 0,
                "psi": None,
                "ks_statistic": None,
                "ks_pvalue": None,
            }
            statuses.append("insufficient_data")
            continue

        base_arr, base_nulls, base_infs = _clean_finite_array(baseline_df[feat])
        curr_arr, curr_nulls, curr_infs = _clean_finite_array(current_df[feat])

        if len(base_arr) < config.min_samples or len(curr_arr) < config.min_samples:
            per_feature[feat] = {
                "status": "insufficient_data",
                "reason": (
                    f"Sample size below min_samples={config.min_samples} "
                    f"(baseline={len(base_arr)}, current={len(curr_arr)})"
                ),
                "n_baseline": int(len(base_arr)),
                "n_current": int(len(curr_arr)),
                "current_null_count": curr_nulls,
                "current_inf_count": curr_infs,
                "baseline_null_count": base_nulls,
                "baseline_inf_count": base_infs,
                "psi": None,
                "ks_statistic": None,
                "ks_pvalue": None,
            }
            statuses.append("insufficient_data")
            continue

        psi = compute_psi(base_arr, curr_arr, n_bins=config.n_bins)
        ks_res = ks_2samp(base_arr, curr_arr, alternative="two-sided", method="auto")
        ks_stat = round(float(ks_res.statistic), 6)
        ks_pval = round(float(ks_res.pvalue), 6)

        # Combined statistical significance + effect size rule (never rely on a single statistic alone)
        if psi >= config.psi_drift or (
            ks_pval < config.ks_alpha_drift
            and ks_stat >= config.ks_min_stat_for_drift
            and psi >= config.psi_warning
        ):
            status = "drift_detected"
        elif psi >= config.psi_warning or (
            ks_pval < config.ks_alpha_warning
            and ks_stat >= config.ks_min_stat_for_drift
        ):
            status = "warning"
        else:
            status = "normal"

        statuses.append(status)
        per_feature[feat] = {
            "status": status,
            "n_baseline": int(len(base_arr)),
            "n_current": int(len(curr_arr)),
            "baseline_mean": round(float(np.mean(base_arr)), 4),
            "baseline_std": round(float(np.std(base_arr)), 4),
            "current_mean": round(float(np.mean(curr_arr)), 4),
            "current_std": round(float(np.std(curr_arr)), 4),
            "current_null_count": curr_nulls,
            "current_inf_count": curr_infs,
            "psi": psi,
            "ks_statistic": ks_stat,
            "ks_pvalue": ks_pval,
        }

    if not statuses or "insufficient_data" in statuses and all(s == "insufficient_data" for s in statuses):
        overall = "insufficient_data"
    elif "drift_detected" in statuses:
        overall = "drift_detected"
    elif "warning" in statuses:
        overall = "warning"
    elif "insufficient_data" in statuses:
        overall = "insufficient_data"
    else:
        overall = "normal"

    return {
        "overall_status": overall,
        "config": asdict(config),
        "features": per_feature,
    }


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def inspect_gold_vintage_status(
    gold_dir: Path,
    fingerprint_path: Path,
    registry_path: Path,
) -> dict[str, Any]:
    """Inspect Gold price Parquet tables, fingerprint, vintage, period, and data quality."""
    gold_dir = Path(gold_dir)
    fingerprint_path = Path(fingerprint_path)
    registry_path = Path(registry_path)

    idx_path = gold_dir / "gold_price_index.parquet"
    gro_path = gold_dir / "gold_price_growth.parquet"
    pi = pd.read_parquet(idx_path)
    pg = pd.read_parquet(gro_path)

    # Registry baseline vintage
    prev_vintage = None
    prev_trained_at = None
    if registry_path.exists():
        reg = json.loads(registry_path.read_text(encoding="utf-8"))
        prev_vintage = reg.get("target_vintage")
        prev_trained_at = reg.get("created_at_utc")

    # Fingerprint verification
    fingerprint_available = fingerprint_path.exists()
    fp_tables: dict[str, Any] = {}
    if fingerprint_available:
        fp_data = json.loads(fingerprint_path.read_text(encoding="utf-8"))
        fp_tables = fp_data.get("tables", {})

    actual_idx_sha = _file_sha256(idx_path)
    actual_gro_sha = _file_sha256(gro_path)

    fp_idx = fp_tables.get("gold_price_index", {})
    fp_gro = fp_tables.get("gold_price_growth", {})

    idx_fp_match = (fp_idx.get("sha256") == actual_idx_sha) if fp_idx else None
    gro_fp_match = (fp_gro.get("sha256") == actual_gro_sha) if fp_gro else None

    available_vintages = sorted(pi["vintage"].dropna().unique().tolist())
    latest_vintage = max(available_vintages) if available_vintages else None
    new_vintages = [v for v in available_vintages if prev_vintage and v > prev_vintage]

    pi_latest_city = pi[(pi["vintage"] == latest_vintage) & (pi["series_type"] == "city")] if latest_vintage else pi.iloc[0:0]
    pi_prev_city = pi[(pi["vintage"] == prev_vintage) & (pi["series_type"] == "city")] if prev_vintage else pi.iloc[0:0]

    latest_period = str(pi_latest_city["period"].max()) if not pi_latest_city.empty else None
    prev_period_max = str(pi_prev_city["period"].max()) if not pi_prev_city.empty else None

    new_periods: list[str] = []
    if prev_period_max and not pi_latest_city.empty:
        new_periods = sorted(
            p for p in pi_latest_city["period"].unique().tolist() if str(p) > prev_period_max
        )

    new_observations = int(len(pi_latest_city) - len(pi_prev_city)) if new_vintages else int(
        (pi_latest_city["period"] > prev_period_max).sum() if prev_period_max else 0
    )

    qc_counts_latest = {
        str(k): int(v) for k, v in pi_latest_city["qc_flag"].value_counts(dropna=False).items()
    }
    pg_latest = pg[pg["vintage"] == latest_vintage] if latest_vintage else pg.iloc[0:0]
    anomaly_count_latest = int((pg_latest["anomaly_flag"] != "none").sum()) if not pg_latest.empty else 0

    decision_statuses = {
        "gold_price_index": sorted(pi["decision_status"].dropna().unique().tolist()),
        "gold_price_growth": sorted(pg["decision_status"].dropna().unique().tolist()),
    }

    has_new_vintage = len(new_vintages) > 0
    has_new_periods = len(new_periods) > 0
    fp_changed = (idx_fp_match is False) or (gro_fp_match is False)
    eligible_for_retraining = bool(has_new_vintage or has_new_periods)

    return {
        "fingerprint_available": fingerprint_available,
        "fingerprint_match": {
            "gold_price_index": idx_fp_match,
            "gold_price_growth": gro_fp_match,
            "any_changed": fp_changed,
        },
        "previous_vintage": prev_vintage,
        "previous_registry_created_at_utc": prev_trained_at,
        "latest_vintage": latest_vintage,
        "available_vintages": available_vintages,
        "new_vintages_detected": new_vintages,
        "previous_period_max": prev_period_max,
        "latest_period": latest_period,
        "new_periods_detected": new_periods,
        "new_city_observations": new_observations,
        "row_counts": {
            "gold_price_index_actual": int(len(pi)),
            "gold_price_index_fingerprint": fp_idx.get("rows"),
            "gold_price_index_delta": int(len(pi) - fp_idx["rows"]) if "rows" in fp_idx else None,
            "gold_price_growth_actual": int(len(pg)),
            "gold_price_growth_fingerprint": fp_gro.get("rows"),
            "gold_price_growth_delta": int(len(pg) - fp_gro["rows"]) if "rows" in fp_gro else None,
        },
        "data_quality_latest_vintage_city": {
            "qc_flag_counts": qc_counts_latest,
            "growth_anomaly_rows": anomaly_count_latest,
        },
        "governance_status": {
            "decision_statuses": decision_statuses,
            "provisional_impact_note": (
                "gold_price_growth carries decision status "
                f"{', '.join(decision_statuses['gold_price_growth']) or 'unknown'} "
                "(Samarinda rebase anomaly flag). "
                "Automatic champion replacement remains disabled; manual promotion approval is required."
            ),
        },
        "retraining_eligibility": "eligible" if eligible_for_retraining else "not_required_no_new_vintage_or_period",
    }


def _run_controlled_simulations(
    baseline_df: pd.DataFrame,
    config: DriftConfig,
) -> dict[str, Any]:
    """Run controlled drift simulations because no post-2026Q3 vintage exists in Gold yet."""
    # 1. Unchanged distribution sample (random draw across full baseline panel) -> Normal
    unchanged_sample = baseline_df.sample(n=min(120, len(baseline_df)), random_state=42).copy()
    sim_normal = evaluate_feature_drift(baseline_df, unchanged_sample, MONITORED_FEATURES, config)

    # 2. Controlled shift -> Drift Detected (+6.0 index points, +1.5 pp QoQ, +3.0 pp YoY)
    shifted_sample = unchanged_sample.copy()
    shifted_sample["index_value"] = shifted_sample["index_value"] + 6.0
    shifted_sample["bi_qoq_pct"] = shifted_sample["bi_qoq_pct"] + 1.5
    shifted_sample["bi_yoy_pct"] = shifted_sample["bi_yoy_pct"] + 3.0
    shifted_sample["rolling_mean_bi_qoq_4q"] = shifted_sample["rolling_mean_bi_qoq_4q"] + 1.2
    sim_drift = evaluate_feature_drift(baseline_df, shifted_sample, MONITORED_FEATURES, config)

    # 3. Small sample -> Insufficient Data
    small_sample = unchanged_sample.head(10).copy()
    sim_insufficient = evaluate_feature_drift(baseline_df, small_sample, MONITORED_FEATURES, config)

    return {
        "is_simulation": True,
        "simulation_reason": (
            "No Gold vintage newer than 2026Q3 exists yet; simulations verify detector "
            "behavior under controlled normal, shifted, and small-sample conditions."
        ),
        "scenario_normal": sim_normal,
        "scenario_drift": sim_drift,
        "scenario_insufficient_data": sim_insufficient,
    }


def run_drift_monitoring(
    features_path: Path,
    gold_dir: Path,
    fingerprint_path: Path,
    registry_path: Path,
    output_path: Path,
    config: DriftConfig | None = None,
) -> dict[str, Any]:
    """Execute pre-target feature drift detection and Gold vintage/fingerprint inspection."""
    config = config or DriftConfig()
    df = pd.read_parquet(features_path)

    # Training baseline: strictly rows eligible for h=1 training (target_period <= 2025Q4, i.e., origin <= 2025Q3)
    train_baseline_df, _ = temporal_split_by_target(df, horizon=1)
    # Post-training observed inference rows (origin >= 2025Q4)
    recent_inference_df = df[df["period"] >= "2025Q4"].copy()

    actual_feature_drift = evaluate_feature_drift(
        train_baseline_df, recent_inference_df, MONITORED_FEATURES, config
    )
    vintage_status = inspect_gold_vintage_status(gold_dir, fingerprint_path, registry_path)
    simulations = _run_controlled_simulations(train_baseline_df, config)

    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "monitoring_type": "pre_target_feature_drift_and_gold_vintage",
        "baseline_definition": {
            "source": str(Path(features_path).as_posix()),
            "rule": "h=1 training split (period_h1 <= 2025Q4; origin <= 2025Q3)",
            "rows": int(len(train_baseline_df)),
        },
        "current_window_definition": {
            "rule": "post-training origin quarters (period >= 2025Q4)",
            "periods": sorted(recent_inference_df["period"].unique().tolist()),
            "rows": int(len(recent_inference_df)),
        },
        "actual_feature_drift": actual_feature_drift,
        "gold_vintage_status": vintage_status,
        "controlled_simulations": simulations,
    }

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run pre-target feature drift detection and Gold vintage monitoring (Tahap 3)."
    )
    parser.add_argument("--features-path", type=Path, default=Path("data/ml/features_lag_only.parquet"))
    parser.add_argument("--gold-dir", type=Path, default=Path("data/gold/parquet"))
    parser.add_argument("--fingerprint-path", type=Path, default=Path("data/audit/gold/gold_fingerprint.json"))
    parser.add_argument("--registry-path", type=Path, default=Path("models/ihpr/registry.json"))
    parser.add_argument("--output-path", type=Path, default=Path("data/ml/drift_report.json"))
    args = parser.parse_args(argv)

    report = run_drift_monitoring(
        args.features_path,
        args.gold_dir,
        args.fingerprint_path,
        args.registry_path,
        args.output_path,
    )
    print(
        f"[DRIFT] actual_status={report['actual_feature_drift']['overall_status']} | "
        f"retraining_eligibility={report['gold_vintage_status']['retraining_eligibility']} | "
        f"sim_drift={report['controlled_simulations']['scenario_drift']['overall_status']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
