"""Pydantic request and response schemas for the IHPR Prediction API."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator


class PredictRequest(BaseModel):
    """Input payload for IHPR multi-horizon forecasting."""

    geography_code: str = Field(..., min_length=1, description="Kode resmi BPS kota cakupan BI (mis. '3273' untuk Bandung).")
    building_type: str = Field(..., min_length=1, description="Tipe bangunan: BESAR, KECIL, MENENGAH, atau TOTAL.")
    horizon: int = Field(..., description="Horizon prediksi dalam triwulan: 1, 2, atau 4.")

    @field_validator("geography_code", mode="before")
    @classmethod
    def _strip_geo_code(cls, v: Any) -> str:
        return str(v).strip()

    @field_validator("building_type", mode="before")
    @classmethod
    def _norm_btype(cls, v: Any) -> str:
        return str(v).strip().upper()


class PredictResponse(BaseModel):
    """Forecast response strictly representing IHPR index points (2018=100)."""

    geography_code: str
    geography_name: str
    area: str
    building_type: str
    horizon: int
    forecast_index: float
    index_base: str
    unit: str
    forecast_period: str
    source_period: str
    latest_dataset_period: str
    is_stale_origin: bool
    has_imputed_rolling_feature: bool
    vintage: str
    model_version: str
    model_name: str
    baseline_naive_index: float
    decision_status: str
    provenance: str
    disclaimer: str


class HealthResponse(BaseModel):
    """Health check payload verifying both feature dataset and all champion models."""

    status: str
    service: str
    models_loaded: dict[str, bool]
    features_available: bool
    valid_cities_count: int
    errors: list[str] = Field(default_factory=list)


class ModelHorizonInfo(BaseModel):
    """Metadata and evaluation summary for a single champion horizon model."""

    horizon: int
    algorithm: str
    config_id: str
    feature_experiment: str
    target_formulation: str
    params: dict[str, Any]
    selection_method: str
    cv_metrics: dict[str, Any]
    test_metrics: dict[str, Any]
    naive_baseline_comparison: dict[str, Any]
    train_period_range: list[str]
    test_period_range: list[str]
    vintage: str


class ModelInfoResponse(BaseModel):
    """Response schema for GET /forecast/model-info."""

    service: str
    target_vintage: str
    index_base: str
    selection_method: str
    decision_status: str
    models: dict[str, ModelHorizonInfo]
    evaluation_notes: list[str]


class MonitoringResponse(BaseModel):
    """Response schema for GET /forecast/monitoring with strict actual vs simulation separation."""

    service: str
    actual_observations: dict[str, Any]
    simulations_and_dry_runs: dict[str, Any]


class RetrainingCycleMetric(BaseModel):
    """Metric hasil evaluasi satu horizon dalam satu siklus walk-forward retraining."""

    horizon: int
    selected_config_id: str
    challenger_mae: float | None = None
    naive_mae: float | None = None
    beats_naive_baseline: bool | None = None
    n_eval: int | None = None


class RetrainingCycle(BaseModel):
    """Satu siklus walk-forward retraining beserta metrik per horizon."""

    cycle_origin: str
    n_horizons_evaluated: int
    metrics: list[RetrainingCycleMetric] = Field(default_factory=list)


class RetrainingHorizonAggregate(BaseModel):
    """Agregat lintas siklus untuk satu horizon (challenger vs naive)."""

    horizon: int
    n_cycles: int
    mean_challenger_mae: float | None = None
    mean_naive_mae: float | None = None
    n_cycles_beating_naive: int | None = None


class RetrainingCyclesResponse(BaseModel):
    """Response schema for GET /forecast/retraining-cycles (bukti walk-forward multi-siklus)."""

    available: bool
    generated_at_utc: str | None = None
    n_cycles: int = 0
    origins: list[str] = Field(default_factory=list)
    champion_untouched: bool | None = None
    auto_promoted: bool | None = None
    by_horizon: list[RetrainingHorizonAggregate] = Field(default_factory=list)
    cycles: list[RetrainingCycle] = Field(default_factory=list)
