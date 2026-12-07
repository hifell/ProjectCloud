"""Safe Champion–Challenger retraining orchestrator for IHPR forecasting (Tahap 3).

Guarantees:
1. Never automatically overwrites or promotes ``models/ihpr/model_h*.joblib`` or
   ``models/ihpr/registry.json`` (Champion).
2. Rebuilds and validates ML features via ``ml.dataset_builder.run_build`` into
   an isolated candidate staging workspace.
3. Selects Challenger configuration strictly via ``select_best_config_via_cv`` on
   training folds (never touching held-out test metrics during selection/tuning).
4. Saves Challenger artifacts under ``models/ihpr/candidates/<candidate_id>/``
   and produces explicit manual-approval promotion recommendations.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from ml.dataset_builder import run_build
from ml.drift_detection import inspect_gold_vintage_status
from ml.evaluate import compute_metrics, temporal_split_by_target
from ml.train import (
    CAT_COLS,
    EXPERIMENTS,
    HORIZONS,
    CandidateSpec,
    fit_candidate_pipeline,
    get_candidate_specs,
    select_best_config_via_cv,
)


def _load_champion_bundle(registry_path: Path) -> tuple[dict[str, Any], dict[int, Any]]:
    """Load existing Champion registry and model artifacts strictly in read-only mode."""
    reg = json.loads(Path(registry_path).read_text(encoding="utf-8"))
    models: dict[int, Any] = {}
    for h in HORIZONS:
        info = reg["models"][str(h)]
        models[h] = joblib.load(Path(info["artifact_path"]))
    return reg, models


def _evaluate_promotion_eligibility(
    horizon_comparisons: dict[str, Any],
    gold_status: dict[str, Any],
    new_data_detected: bool,
) -> tuple[str, str]:
    """Determine manual-approval recommendation without ever auto-promoting Champion."""
    decision_statuses = gold_status.get("governance_status", {}).get("decision_statuses", {})
    growth_statuses = decision_statuses.get("gold_price_growth", [])
    # Guard generik: selama ada keputusan kontrak Gold yang belum
    # ditandatangani manusia, promosi Champion tetap ditahan.
    pending_governance = sorted(
        s for s in growth_statuses if str(s).startswith("provisional_pending")
    )

    if not new_data_detected:
        return (
            "keep_champion_no_new_vintage",
            "No new Gold vintage or post-2026Q3 periods detected; challenger run is a verification dry-run. Keep current Champion.",
        )

    wins = 0
    regressions = 0
    for h in HORIZONS:
        hc = horizon_comparisons[str(h)]
        ch_rmse = hc["challenger"]["test_rmse"]
        cp_rmse = hc["champion"]["test_rmse"]
        ch_mae = hc["challenger"]["test_mae"]
        cp_mae = hc["champion"]["test_mae"]
        if ch_rmse < cp_rmse and ch_mae <= cp_mae:
            wins += 1
        elif ch_rmse > cp_rmse * 1.02 or ch_mae > cp_mae * 1.02:
            regressions += 1

    if regressions > 0 or wins == 0:
        return (
            "keep_champion_challenger_not_better",
            "Challenger did not show consistent out-of-sample improvement over Champion across horizons. Keep Champion.",
        )

    if pending_governance:
        return (
            "candidate_ready_hold_for_manual_and_governance_review",
            "Challenger improves upon Champion, but gold_price_growth still carries "
            f"unapproved governance status {pending_governance}; manual approval required "
            "before promotion.",
        )

    return (
        "recommend_manual_promotion",
        "Challenger consistently outperforms Champion without regression; ready for manual promotion approval.",
    )


def render_retraining_summary_md(report: dict[str, Any]) -> str:
    """Render human-readable Markdown report for Champion–Challenger retraining."""
    gs = report["gold_vintage_status"]
    lines = [
        "# Laporan Retraining & Champion–Challenger — Tahap 3",
        "",
        f"- **Waktu eksekusi (UTC):** {report['generated_at_utc']}",
        f"- **Candidate ID:** `{report['candidate_id']}`",
        f"- **Vintage sebelumnya (Champion):** `{gs['previous_vintage']}` | **Vintage terbaru (Gold):** `{gs['latest_vintage']}`",
        f"- **Kelayakan retraining:** `{gs['retraining_eligibility']}`",
        f"- **Dry-run / Simulasi verifikasi mekanisme:** `{report['is_verification_dry_run']}`",
        f"- **Auto-promoted:** `{report['auto_promoted']}` *(Promosi wajib persetujuan manual)*",
        f"- **Rekomendasi:** **`{report['recommendation']}`**",
        f"  > {report['recommendation_reason']}",
        "",
        "## 1. Perbandingan Champion vs Challenger vs Naive Persistence",
        "",
        "| Horizon | Model Champion (Test MAE / RMSE) | Model Challenger (CV-Selected & Test MAE / RMSE) | Naive Persistence (MAE / RMSE) | Status Challenger vs Champion |",
        "|---|---|---|---|---|",
    ]
    for h in HORIZONS:
        hc = report["horizon_comparisons"][str(h)]
        cp = hc["champion"]
        ch = hc["challenger"]
        nv = hc["naive_persistence"]
        lines.append(
            f"| h={h} | `{cp['config_id']}` ({cp['test_mae']:.4f} / {cp['test_rmse']:.4f}) | "
            f"`{ch['config_id']}` ({ch['test_mae']:.4f} / {ch['test_rmse']:.4f}) | "
            f"{nv['test_mae']:.4f} / {nv['test_rmse']:.4f} | `{hc['challenger_vs_champion_status']}` |"
        )

    lines.extend([
        "",
        "## 2. Proteksi Artefak & Tata Kelola",
        "",
        f"- Champion tetap utuh di `models/ihpr/registry.json` (`champion_untouched={report['champion_untouched']}`).",
        f"- Artefak Challenger disimpan terpisah di `{report['candidate_dir']}`.",
        f"- Status governance Gold (`gold_price_growth`): `{gs['governance_status']['decision_statuses'].get('gold_price_growth')}`.",
        "",
    ])
    return "\n".join(lines)


def run_retraining(
    gold_dir: Path,
    fingerprint_path: Path,
    registry_path: Path,
    output_dir: Path,
    candidates_root: Path,
    force_challenger_check: bool = False,
    candidate_specs: list[CandidateSpec] | None = None,
    candidate_id: str | None = None,
) -> dict[str, Any]:
    """Run the Champion–Challenger retraining workflow safely without modifying Champion."""
    gold_dir = Path(gold_dir)
    fingerprint_path = Path(fingerprint_path)
    registry_path = Path(registry_path)
    output_dir = Path(output_dir)
    candidates_root = Path(candidates_root)

    output_dir.mkdir(parents=True, exist_ok=True)
    candidates_root.mkdir(parents=True, exist_ok=True)

    # 1. Detect vintage, period, fingerprint, and quality status
    gold_status = inspect_gold_vintage_status(gold_dir, fingerprint_path, registry_path)
    new_data_detected = gold_status["retraining_eligibility"] == "eligible"

    # Load existing Champion read-only
    champ_reg, champ_models = _load_champion_bundle(registry_path)

    run_stamp = candidate_id or datetime.now(timezone.utc).strftime("cand_%Y%m%dT%H%M%SZ")
    cand_dir = candidates_root / run_stamp

    if not new_data_detected and not force_challenger_check:
        report = {
            "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "candidate_id": run_stamp,
            "candidate_dir": None,
            "is_verification_dry_run": False,
            "executed_challenger_training": False,
            "auto_promoted": False,
            "promotion_requires_manual_approval": True,
            "champion_untouched": True,
            "gold_vintage_status": gold_status,
            "horizon_comparisons": {},
            "recommendation": "keep_champion_no_new_vintage",
            "recommendation_reason": (
                "No new Gold vintage or period beyond 2026Q3 detected. Skipped challenger retraining; "
                "use --force-challenger-check to run an isolated Champion-Challenger verification build."
            ),
        }
        (output_dir / "retraining_report.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        return report

    # 2 & 3. Rebuild & validate dataset strictly into isolated candidate staging dir
    staging_data_dir = cand_dir / "dataset"
    staging_data_dir.mkdir(parents=True, exist_ok=True)
    target_vintage = gold_status["latest_vintage"] or "2026Q3"
    dataset_report = run_build(gold_dir, staging_data_dir, target_vintage=target_vintage)
    if not dataset_report["all_checks_passed"]:
        raise RuntimeError("Dataset validation failed during retraining; aborting challenger build.")

    df = pd.read_parquet(staging_data_dir / "features_lag_only.parquet")
    candidate_specs = candidate_specs or get_candidate_specs()
    spec_by_id = {s.config_id: s for s in candidate_specs}

    # 4, 5, 6. Train Challenger purely via training CV and evaluate Champion vs Challenger vs Naive
    horizon_comparisons: dict[str, Any] = {}
    challenger_registry_models: dict[str, Any] = {}

    for h in HORIZONS:
        target_col = f"target_index_h{h}"
        train_df, test_df = temporal_split_by_target(df, horizon=h)

        # Pure CV selection inside training set (test_df never accessed)
        selected_cv, _, _ = select_best_config_via_cv(
            train_df, horizon=h, experiments=EXPERIMENTS, candidate_specs=candidate_specs
        )
        sel_spec = spec_by_id[selected_cv["config_id"]]
        sel_exp = selected_cv["experiment"]
        sel_mode = selected_cv["target_mode"]
        sel_num = EXPERIMENTS[sel_exp]
        sel_feat = sel_num + CAT_COLS

        challenger_est = fit_candidate_pipeline(
            train_df, sel_feat, sel_num, target_col, sel_spec.factory, sel_mode
        )

        # Save Challenger artifact strictly in isolated candidate directory
        cand_model_path = cand_dir / f"model_h{h}.joblib"
        joblib.dump(challenger_est, cand_model_path)

        # Evaluate Champion, Challenger, and Naive on exact held-out test_df
        y_true = test_df[target_col].to_numpy(dtype=float)

        ch_pred = challenger_est.predict(test_df[sel_feat])
        ch_m = compute_metrics(y_true, ch_pred)

        champ_info = champ_reg["models"][str(h)]
        champ_feat = champ_info["feature_cols"]
        cp_pred = champ_models[h].predict(test_df[champ_feat])
        cp_m = compute_metrics(y_true, cp_pred)

        nv_pred = test_df["index_value"].to_numpy(dtype=float)
        nv_m = compute_metrics(y_true, nv_pred)

        if ch_m["rmse"] < cp_m["rmse"] and ch_m["mae"] <= cp_m["mae"]:
            vs_status = "challenger_better"
        elif np.isclose(ch_m["rmse"], cp_m["rmse"], atol=1e-6) and np.isclose(ch_m["mae"], cp_m["mae"], atol=1e-6):
            vs_status = "equivalent"
        else:
            vs_status = "champion_better_or_tied"

        challenger_registry_models[str(h)] = {
            "horizon": h,
            "experiment": sel_exp,
            "target_mode": sel_mode,
            "model_name": sel_spec.model_name,
            "config_id": sel_spec.config_id,
            "params": dict(sel_spec.params),
            "selected_by": "expanding_window_cv_train_only",
            "cv_mean_mae": selected_cv["mean_cv_mae"],
            "cv_mean_rmse": selected_cv["mean_cv_rmse"],
            "test_mae": ch_m["mae"],
            "test_rmse": ch_m["rmse"],
            "test_mape_pct": ch_m["mape_pct"],
            "n_eval": ch_m["n_eval"],
            "artifact_path": str(cand_model_path.as_posix()),
            "feature_cols": sel_feat,
        }

        horizon_comparisons[str(h)] = {
            "n_train": int(len(train_df)),
            "n_test": int(len(test_df)),
            "champion": {
                "config_id": champ_info["config_id"],
                "experiment": champ_info["experiment"],
                "target_mode": champ_info["target_mode"],
                "test_mae": cp_m["mae"],
                "test_rmse": cp_m["rmse"],
                "test_mape_pct": cp_m["mape_pct"],
            },
            "challenger": {
                "config_id": sel_spec.config_id,
                "experiment": sel_exp,
                "target_mode": sel_mode,
                "cv_mean_mae": selected_cv["mean_cv_mae"],
                "cv_mean_rmse": selected_cv["mean_cv_rmse"],
                "test_mae": ch_m["mae"],
                "test_rmse": ch_m["rmse"],
                "test_mape_pct": ch_m["mape_pct"],
            },
            "naive_persistence": {
                "test_mae": nv_m["mae"],
                "test_rmse": nv_m["rmse"],
                "test_mape_pct": nv_m["mape_pct"],
            },
            "challenger_vs_champion_status": vs_status,
        }

    # Write isolated candidate registry (Champion registry untouched)
    candidate_registry = {
        "candidate_id": run_stamp,
        "created_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "target_vintage": target_vintage,
        "selection_method": "expanding_window_cv_train_only",
        "auto_promoted": False,
        "models": challenger_registry_models,
    }
    (cand_dir / "candidate_registry.json").write_text(
        json.dumps(candidate_registry, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    rec_code, rec_reason = _evaluate_promotion_eligibility(
        horizon_comparisons, gold_status, new_data_detected
    )

    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "candidate_id": run_stamp,
        "candidate_dir": str(cand_dir.as_posix()),
        "is_verification_dry_run": not new_data_detected,
        "executed_challenger_training": True,
        "dataset_validation_passed": bool(dataset_report["all_checks_passed"]),
        "auto_promoted": False,
        "promotion_requires_manual_approval": True,
        "champion_untouched": True,
        "gold_vintage_status": gold_status,
        "horizon_comparisons": horizon_comparisons,
        "recommendation": rec_code,
        "recommendation_reason": rec_reason,
    }

    (output_dir / "retraining_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (output_dir / "retraining_summary.md").write_text(
        render_retraining_summary_md(report), encoding="utf-8"
    )
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Safe Champion-Challenger retraining workflow for IHPR forecasting (Tahap 3)."
    )
    parser.add_argument("--gold-dir", type=Path, default=Path("data/gold/parquet"))
    parser.add_argument("--fingerprint-path", type=Path, default=Path("data/audit/gold/gold_fingerprint.json"))
    parser.add_argument("--registry-path", type=Path, default=Path("models/ihpr/registry.json"))
    parser.add_argument("--output-dir", type=Path, default=Path("data/ml"))
    parser.add_argument("--candidates-root", type=Path, default=Path("models/ihpr/candidates"))
    parser.add_argument(
        "--force-challenger-check",
        action="store_true",
        help="Run isolated challenger verification even when no new Gold vintage is detected.",
    )
    args = parser.parse_args(argv)

    report = run_retraining(
        gold_dir=args.gold_dir,
        fingerprint_path=args.fingerprint_path,
        registry_path=args.registry_path,
        output_dir=args.output_dir,
        candidates_root=args.candidates_root,
        force_challenger_check=args.force_challenger_check,
    )
    print(
        f"[RETRAIN] executed={report['executed_challenger_training']} | "
        f"auto_promoted={report['auto_promoted']} | "
        f"recommendation={report['recommendation']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
