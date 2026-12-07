"""Business logic service for IHPR forecasting, model metadata, and monitoring."""

from __future__ import annotations

import json
import logging
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from prediction_api.config import (
    BI_PROVENANCE_TEMPLATE,
    CORE_REQUIRED_NUM_COLS,
    FORECAST_DISCLAIMER,
    FORECAST_UNIT,
    INDEX_BASE,
    MODEL_FEATURE_COLS,
    RETRAINING_CYCLES_ARTIFACT_REL_PATH,
    VALID_BUILDING_TYPES,
    VALID_HORIZONS,
    ApiSettings,
)
from prediction_api.model_loader import ChampionModelStore, ModelLoadError, ModelNotFoundError
from prediction_api.schemas import (
    HealthResponse,
    ModelHorizonInfo,
    ModelInfoResponse,
    MonitoringResponse,
    PredictRequest,
    PredictResponse,
    RetrainingCycle,
    RetrainingCycleMetric,
    RetrainingCyclesResponse,
    RetrainingHorizonAggregate,
)

logger = logging.getLogger("prediction_api.service")


class ValidationFailure(ValueError):
    """Raised when request input or latest feature row fails validation (HTTP 422)."""


class ArtifactUnavailableError(RuntimeError):
    """Raised when required ML data or monitoring artifacts cannot be loaded (HTTP 503)."""


def add_quarters(period: str, horizon: int) -> str:
    """Compute target quarter string by adding ``horizon`` quarters on the calendar."""
    if not isinstance(period, str) or "Q" not in period:
        raise ValidationFailure(f"Format periode sumber tidak valid: {period!r}")
    y_str, q_str = period.split("Q", maxsplit=1)
    year = int(y_str)
    quarter = int(q_str)
    if quarter not in (1, 2, 3, 4):
        raise ValidationFailure(f"Nomor kuartal tidak valid pada periode sumber: {period!r}")
    total_q = (year * 4 + (quarter - 1)) + int(horizon)
    out_year, out_q0 = divmod(total_q, 4)
    return f"{out_year}Q{out_q0 + 1}"


class ForecastService:
    """Read-only inference, metadata, and monitoring service."""

    def __init__(self, settings: ApiSettings) -> None:
        self.settings = settings
        self.model_store = ChampionModelStore(settings.models_dir)
        self._features_cache: tuple[str, int, pd.DataFrame] | None = None

    def _load_features_df(self) -> pd.DataFrame:
        fpath = self.settings.ml_data_dir / "features_lag_only.parquet"
        if not fpath.exists():
            raise ArtifactUnavailableError(f"Feature dataset tidak ditemukan: {fpath.as_posix()}")

        mtime_ns = fpath.stat().st_mtime_ns
        resolved = str(fpath.resolve())
        if (
            self._features_cache is not None
            and self._features_cache[0] == resolved
            and self._features_cache[1] == mtime_ns
        ):
            return self._features_cache[2]

        try:
            df = pd.read_parquet(fpath)
        except Exception as exc:
            raise ArtifactUnavailableError(f"Gagal membaca dataset fitur: {exc}") from exc

        self._features_cache = (resolved, mtime_ns, df)
        return df

    def _load_json_artifact(self, filename: str) -> dict[str, Any]:
        path = self.settings.ml_data_dir / filename
        if not path.exists():
            raise ArtifactUnavailableError(f"Artefak tidak ditemukan: {path.as_posix()}")
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise ArtifactUnavailableError(f"Gagal membaca artefak {filename}: {exc}") from exc

    def get_retraining_cycles(self) -> RetrainingCyclesResponse:
        """Serve the multi-cycle walk-forward retraining evidence (read-only, never raises).

        Mengembalikan ``available=False`` dengan koleksi kosong bila artefak
        ``retraining_cycles/cycles_summary.json`` tidak ada atau tidak terbaca, sehingga
        endpoint tidak pernah menghasilkan HTTP 500.
        """
        path = self.settings.ml_data_dir / RETRAINING_CYCLES_ARTIFACT_REL_PATH
        if not path.exists():
            logger.warning("Artefak siklus retraining tidak ditemukan: %s", path.as_posix())
            return RetrainingCyclesResponse(available=False)

        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            logger.warning("Gagal membaca artefak siklus retraining: %s", exc)
            return RetrainingCyclesResponse(available=False)

        by_horizon_raw = raw.get("by_horizon") or {}
        by_horizon: list[RetrainingHorizonAggregate] = []
        for h_key, h_val in by_horizon_raw.items():
            try:
                h_int = int(h_key)
            except (TypeError, ValueError):
                continue
            by_horizon.append(
                RetrainingHorizonAggregate(
                    horizon=h_int,
                    n_cycles=int(h_val.get("n_cycles", 0) or 0),
                    mean_challenger_mae=h_val.get("mean_challenger_mae"),
                    mean_naive_mae=h_val.get("mean_naive_mae"),
                    n_cycles_beating_naive=h_val.get("n_cycles_beating_naive"),
                )
            )
        by_horizon.sort(key=lambda a: a.horizon)

        # horizon_metrics adalah daftar datar (satu baris per origin x horizon)
        metrics_by_origin: dict[str, list[RetrainingCycleMetric]] = {}
        for row in raw.get("horizon_metrics") or []:
            origin = str(row.get("cycle_origin", ""))
            metric = RetrainingCycleMetric(
                horizon=int(row.get("horizon", 0) or 0),
                selected_config_id=str(row.get("selected_config_id", "")),
                challenger_mae=row.get("challenger_mae"),
                naive_mae=row.get("naive_mae"),
                beats_naive_baseline=row.get("beats_naive_baseline"),
                n_eval=row.get("n_eval"),
            )
            metrics_by_origin.setdefault(origin, []).append(metric)

        cycles: list[RetrainingCycle] = []
        for c in raw.get("cycles") or []:
            origin = str(c.get("cycle_origin", ""))
            metrics = metrics_by_origin.get(origin, [])
            metrics.sort(key=lambda m: m.horizon)
            cycles.append(
                RetrainingCycle(
                    cycle_origin=origin,
                    n_horizons_evaluated=int(c.get("n_horizons_evaluated", len(metrics)) or 0),
                    metrics=metrics,
                )
            )
        cycles.sort(key=lambda c: c.cycle_origin)

        origins = [str(o) for o in (raw.get("origins") or [])]
        if not origins:
            origins = [c.cycle_origin for c in cycles]

        return RetrainingCyclesResponse(
            available=True,
            generated_at_utc=raw.get("generated_at_utc"),
            n_cycles=int(raw.get("n_cycles", len(cycles)) or 0),
            origins=origins,
            champion_untouched=raw.get("champion_untouched"),
            auto_promoted=raw.get("auto_promoted"),
            by_horizon=by_horizon,
            cycles=cycles,
        )

    def get_health(self) -> tuple[int, HealthResponse]:
        """Verify all champion models load cleanly and feature dataset is readable."""
        models_loaded: dict[str, bool] = {}
        errors: list[str] = []

        for h in VALID_HORIZONS:
            try:
                self.model_store.load_model(h)
                models_loaded[f"h{h}"] = True
            except (ModelNotFoundError, ModelLoadError, Exception) as exc:
                models_loaded[f"h{h}"] = False
                errors.append(f"h{h}: {exc}")

        features_ok = False
        cities_count = 0
        try:
            df = self._load_features_df()
            cities_count = int(df["geography_code"].nunique())
            features_ok = len(df) > 0 and all(c in df.columns for c in MODEL_FEATURE_COLS)
            if not features_ok:
                errors.append("Kolom fitur wajib tidak lengkap pada features_lag_only.parquet")
        except Exception as exc:
            errors.append(str(exc))

        healthy = all(models_loaded.values()) and features_ok
        payload = HealthResponse(
            status="ok" if healthy else "degraded",
            service="ihpr-prediction-api",
            models_loaded=models_loaded,
            features_available=features_ok,
            valid_cities_count=cities_count,
            errors=errors,
        )
        return (200 if healthy else 503), payload

    def predict(self, req: PredictRequest) -> PredictResponse:
        """Validate inputs, select latest clean origin row for (city, btype), and run read-only inference."""
        if req.horizon not in VALID_HORIZONS:
            raise ValidationFailure(
                f"Horizon tidak valid: {req.horizon}. Hanya menerima {list(VALID_HORIZONS)}."
            )
        if req.building_type not in VALID_BUILDING_TYPES:
            raise ValidationFailure(
                f"building_type tidak valid: {req.building_type!r}. Pilihan valid: {list(VALID_BUILDING_TYPES)}."
            )

        df = self._load_features_df()
        valid_cities = sorted(df["geography_code"].dropna().astype(str).unique().tolist())
        if req.geography_code not in valid_cities:
            raise ValidationFailure(
                f"geography_code tidak dikenali dalam cakupan 17 kota BI: {req.geography_code!r}."
            )

        series_df = df[
            (df["geography_code"].astype(str) == req.geography_code)
            & (df["building_type"].astype(str) == req.building_type)
        ].sort_values("q_idx")

        if series_df.empty:
            raise ValidationFailure(
                f"Tidak ditemukan observasi bersih untuk kombinasi ({req.geography_code}, {req.building_type})."
            )

        # Latest valid clean observation for this (city, building_type) pair
        row = series_df.iloc[-1]

        # Validate core features are non-NULL & finite (never substitute arbitrary values)
        missing_core = []
        for col in CORE_REQUIRED_NUM_COLS:
            val = row[col]
            if pd.isna(val) or not np.isfinite(float(val)):
                missing_core.append(col)
        if missing_core:
            raise ValidationFailure(
                f"Fitur inti tidak tersedia atau tidak valid pada observasi terakhir "
                f"({req.geography_code}, {req.building_type}, {row['period']}): {missing_core}"
            )

        # Verify quarter_sin / quarter_cos consistency with training encoding
        q_num = float(row["quarter"])
        expected_sin = math.sin(2.0 * math.pi * q_num / 4.0)
        expected_cos = math.cos(2.0 * math.pi * q_num / 4.0)
        if not (
            np.isclose(float(row["quarter_sin"]), expected_sin, atol=1e-6)
            and np.isclose(float(row["quarter_cos"]), expected_cos, atol=1e-6)
        ):
            raise ArtifactUnavailableError(
                "Inkonsistensi encoding quarter_sin/quarter_cos pada dataset fitur terhadap definisi training."
            )

        # Construct 1-row DataFrame preserving exact training column names & order
        input_row = {col: row[col] for col in MODEL_FEATURE_COLS}
        input_row["geography_code"] = str(input_row["geography_code"])
        input_row["building_type"] = str(input_row["building_type"])
        input_df = pd.DataFrame([input_row], columns=MODEL_FEATURE_COLS)

        model, h_meta = self.model_store.load_model(req.horizon)
        pred_arr = model.predict(input_df)
        forecast_val = float(pred_arr[0])
        if not np.isfinite(forecast_val):
            raise ModelLoadError("Hasil prediksi model bernilai non-finite.")

        source_period = str(row["period"])
        latest_dataset_period = str(df["period"].max())
        forecast_period = add_quarters(source_period, req.horizon)
        is_stale = source_period < latest_dataset_period
        has_imputed_rolling = bool(pd.isna(row["rolling_mean_bi_qoq_4q"]))

        logger.info(
            "Predicted h=%s geo=%s btype=%s origin=%s target=%s index=%.4f stale=%s",
            req.horizon,
            req.geography_code,
            req.building_type,
            source_period,
            forecast_period,
            forecast_val,
            is_stale,
        )

        return PredictResponse(
            geography_code=str(row["geography_code"]),
            geography_name=str(row["geography_name"]),
            area=str(row["area"]),
            building_type=str(row["building_type"]),
            horizon=int(req.horizon),
            forecast_index=round(forecast_val, 4),
            index_base=INDEX_BASE,
            unit=FORECAST_UNIT,
            forecast_period=forecast_period,
            source_period=source_period,
            latest_dataset_period=latest_dataset_period,
            is_stale_origin=is_stale,
            has_imputed_rolling_feature=has_imputed_rolling,
            vintage=str(row["vintage"]),
            model_version=str(h_meta.get("model_key", h_meta.get("config_id"))),
            model_name=str(h_meta.get("config_id", h_meta.get("model_name"))),
            baseline_naive_index=round(float(row["index_value"]), 4),
            decision_status="approved_contract_D4",
            provenance=BI_PROVENANCE_TEMPLATE.format(
                vintage=str(row["vintage"]),
                source_period=source_period,
            ),
            disclaimer=FORECAST_DISCLAIMER,
        )

    def get_model_info(self) -> ModelInfoResponse:
        """Return champion model metadata, CV metrics, and final test evaluation."""
        registry = self.model_store.load_registry()
        metrics = self._load_json_artifact("model_metrics.json")

        splits = metrics.get("splits", {})
        naive_baselines = metrics.get("naive_baselines", {})
        cv_naive = metrics.get("cv_naive_baselines", {})

        models_out: dict[str, ModelHorizonInfo] = {}
        for h in VALID_HORIZONS:
            h_str = str(h)
            reg_m = registry["models"][h_str]
            sp = splits.get(h_str, {})
            nv_test = naive_baselines.get(h_str, {})
            nv_cv = cv_naive.get(h_str, {})

            models_out[h_str] = ModelHorizonInfo(
                horizon=h,
                algorithm=str(reg_m["model_name"]),
                config_id=str(reg_m["config_id"]),
                feature_experiment=str(reg_m["experiment"]),
                target_formulation=str(reg_m["target_mode"]),
                params=dict(reg_m.get("params", {})),
                selection_method=str(reg_m.get("selected_by", registry.get("selection_method"))),
                cv_metrics={
                    "n_folds": reg_m.get("cv_n_folds"),
                    "mean_mae": reg_m.get("cv_mean_mae"),
                    "mean_rmse": reg_m.get("cv_mean_rmse"),
                    "naive_mean_mae": nv_cv.get("mean_cv_mae"),
                    "naive_mean_rmse": nv_cv.get("mean_cv_rmse"),
                },
                test_metrics={
                    "n_eval": reg_m.get("n_eval"),
                    "mae": reg_m.get("mae"),
                    "rmse": reg_m.get("rmse"),
                    "mape_pct": reg_m.get("mape_pct"),
                },
                naive_baseline_comparison={
                    "naive_mae": nv_test.get("mae"),
                    "naive_rmse": nv_test.get("rmse"),
                    "naive_mape_pct": nv_test.get("mape_pct"),
                    "beats_naive_mae": bool(reg_m["mae"] < nv_test["mae"]) if nv_test else None,
                    "beats_naive_rmse": bool(reg_m["rmse"] < nv_test["rmse"]) if nv_test else None,
                },
                train_period_range=list(sp.get("train_target_range", [])),
                test_period_range=list(sp.get("test_target_range", [])),
                vintage=str(registry.get("target_vintage", "2026Q3")),
            )

        notes = [
            "Output model adalah indeks IHPR (basis 2018=100), bukan nominal harga rumah dalam Rupiah.",
            "Pada h=1 (Ridge_a1), model kalah tipis dari Naive Persistence pada MAE (0.4966 vs 0.4652) dan unggul tipis pada RMSE (0.7810 vs 0.7877).",
            "Pada h=2 dan h=4 (Ridge_a10), model mengungguli Naive Persistence pada MAE, RMSE, dan MAPE.",
            "Fitur bi_qoq_pct dan bi_yoy_pct berasal dari gold_price_growth yang berstatus approved_contract_D4; 16 baris anomali rebase Samarinda ditandai dan tidak dipakai sebagai input forecasting.",
        ]
        return ModelInfoResponse(
            service="ihpr-prediction-api",
            target_vintage=str(registry.get("target_vintage", "2026Q3")),
            index_base=INDEX_BASE,
            selection_method=str(registry.get("selection_method", "expanding_window_cv_train_only")),
            decision_status="approved_contract_D4",
            models=models_out,
            evaluation_notes=notes,
        )

    def get_monitoring(self) -> MonitoringResponse:
        """Serve latest monitoring reports while strictly separating actuals from simulations."""
        drift = self._load_json_artifact("drift_report.json")
        perf = self._load_json_artifact("performance_monitor_report.json")
        retrain = self._load_json_artifact("retraining_report.json")
        registry = self.model_store.load_registry()

        actual_perf_horizons = {
            h_str: {
                "model_key": h_val.get("model_key"),
                "status": h_val.get("status"),
                "latest_observed_period": h_val.get("latest_observed_period"),
                "latest_observed_metrics": h_val.get("latest_observed_metrics"),
                "comparison_vs_cv": h_val.get("comparison_vs_cv"),
                "comparison_vs_final_test": h_val.get("comparison_vs_final_test"),
            }
            for h_str, h_val in perf.get("horizons", {}).items()
        }

        actual_observations = {
            "feature_drift": {
                "generated_at_utc": drift.get("generated_at_utc"),
                "baseline_definition": drift.get("baseline_definition"),
                "current_window_definition": drift.get("current_window_definition"),
                "overall_status": drift.get("actual_feature_drift", {}).get("overall_status"),
                "features": drift.get("actual_feature_drift", {}).get("features"),
            },
            "performance_monitoring": {
                "generated_at_utc": perf.get("generated_at_utc"),
                "overall_status": perf.get("overall_status"),
                "post_test_actuals_note": perf.get("post_test_actuals_note"),
                "horizons": actual_perf_horizons,
            },
            "vintage_and_retraining": {
                "vintage_status": drift.get("gold_vintage_status"),
                "retraining_eligibility": drift.get("gold_vintage_status", {}).get("retraining_eligibility"),
                "governance_status": drift.get("gold_vintage_status", {}).get("governance_status"),
                "champion_status": {
                    "target_vintage": registry.get("target_vintage"),
                    "created_at_utc": registry.get("created_at_utc"),
                    "models": {h: m.get("config_id") for h, m in registry.get("models", {}).items()},
                    "champion_untouched": retrain.get("champion_untouched"),
                },
                "latest_retraining_recommendation": {
                    "recommendation": retrain.get("recommendation"),
                    "reason": retrain.get("recommendation_reason"),
                    "auto_promoted": retrain.get("auto_promoted"),
                    "promotion_requires_manual_approval": retrain.get("promotion_requires_manual_approval"),
                },
            },
        }

        simulations_and_dry_runs = {
            "warning": "Bagian ini berisi simulasi terkontrol dan verification dry-run, BUKAN observasi produksi aktual.",
            "controlled_drift_simulations": drift.get("controlled_simulations"),
            "retraining_dry_run": {
                "is_verification_dry_run": retrain.get("is_verification_dry_run"),
                "candidate_id": retrain.get("candidate_id"),
                "executed_challenger_training": retrain.get("executed_challenger_training"),
                "horizon_comparisons": retrain.get("horizon_comparisons"),
            }
            if retrain.get("is_verification_dry_run")
            else None,
        }

        return MonitoringResponse(
            service="ihpr-prediction-api",
            actual_observations=actual_observations,
            simulations_and_dry_runs=simulations_and_dry_runs,
        )
