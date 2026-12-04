"""Configuration and feature contracts for the IHPR Prediction API."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

VALID_HORIZONS: tuple[int, ...] = (1, 2, 4)
VALID_BUILDING_TYPES: tuple[str, ...] = ("BESAR", "KECIL", "MENENGAH", "TOTAL")

# Exact 8 feature columns and order required by the saved champion pipelines
MODEL_FEATURE_COLS: list[str] = [
    "index_value",
    "bi_qoq_pct",
    "bi_yoy_pct",
    "rolling_mean_bi_qoq_4q",
    "quarter_sin",
    "quarter_cos",
    "geography_code",
    "building_type",
]

# Core non-rolling features that must be non-NULL and finite on the selected origin row
CORE_REQUIRED_NUM_COLS: tuple[str, ...] = (
    "index_value",
    "bi_qoq_pct",
    "bi_yoy_pct",
    "quarter_sin",
    "quarter_cos",
)

INDEX_BASE = "2018=100"
FORECAST_UNIT = "IHPR index points (base 2018=100, not IDR)"
# Ringkasan bukti walk-forward retraining multi-siklus, relatif terhadap ``ml_data_dir``.
# Lokal: data/ml/retraining_cycles/cycles_summary.json
# Azure Functions: <app_root>/data/ml/retraining_cycles/cycles_summary.json
RETRAINING_CYCLES_ARTIFACT_REL_PATH = Path("retraining_cycles") / "cycles_summary.json"
BI_PROVENANCE_TEMPLATE = (
    "Sumber: Bank Indonesia, Survei Harga Properti Residensial (SHPR), "
    "dataset vintage {vintage} (observasi seri bersih terakhir: {source_period})"
)
FORECAST_DISCLAIMER = (
    "Output ini adalah prediksi Indeks Harga Properti Residensial (IHPR, basis 2018=100), "
    "bukan nominal harga rumah dalam Rupiah. Status tabel pertumbuhan Gold: provisional_pending_D4. "
    "Catatan evaluasi: pada horizon h=1, model Ridge_a1 belum mengalahkan Naive Persistence pada MAE/MAPE "
    "(unggul tipis pada RMSE), sedangkan pada h=2 dan h=4 model mengungguli Naive Persistence."
)


@dataclass(frozen=True)
class ApiSettings:
    """Environment-driven paths and runtime settings (contains zero secrets)."""

    models_dir: Path
    ml_data_dir: Path
    log_level: str = "INFO"

    @classmethod
    def from_env(cls) -> "ApiSettings":
        return cls(
            models_dir=Path(os.environ.get("IHPR_MODELS_DIR", "models/ihpr")),
            ml_data_dir=Path(os.environ.get("IHPR_ML_DATA_DIR", "data/ml")),
            log_level=os.environ.get("IHPR_LOG_LEVEL", "INFO"),
        )
