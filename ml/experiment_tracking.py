"""MLflow experiment tracking untuk siklus retraining walk-forward.

RPS Aspek 5 meminta "MLflow tracking" dan "feature store/experiment tracking".
Feature store-nya sudah ada sebagai tabel Delta di ADLS
(`gold/feature_store/ihpr_features`) plus turunan parquet di
`data/ml/features_lag_only.parquet`. Modul ini menutup bagian experiment
tracking: setiap siklus retraining dicatat sebagai MLflow run dengan
parameter (origin, horizon, konfigurasi kandidat, jumlah fitur) dan metrik
(MAE/RMSE kandidat, naive, dan Champion reference).

Tracking bersifat opsional: kalau MLflow tidak terpasang atau dimatikan,
fungsi-fungsi di sini jadi no-op dan siklus retraining tetap jalan normal.
Tidak ada jalur kode yang bergantung pada MLflow untuk menghasilkan model.

URI tracking diambil dari environment:
  * `MLFLOW_TRACKING_URI` kalau diisi (mis. AML workspace di Azure);
  * kalau kosong, backend sqlite lokal di `data/ml/mlflow.db` - jadi eksperimen
    tetap terekam dan bisa direproduksi secara lokal.

MLflow 3.17 menolak file store backend ("in maintenance mode"), jadi
default memakai sqlite. Artefak model tetap ditulis ke `data/ml/mlartifacts`.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

LOGGER = logging.getLogger(__name__)

DEFAULT_DB_PATH = Path("data/ml/mlflow.db")
DEFAULT_ARTIFACT_DIR = Path("data/ml/mlartifacts")


def _mlflow():
    """Impor MLflow kalau tersedia; None kalau tidak."""
    try:
        import mlflow  # noqa: PLC0415

        return mlflow
    except Exception as exc:  # noqa: BLE001 - MLflow opsional
        LOGGER.info("MLflow tidak dipakai: %s", exc)
        return None


def tracking_uri(explicit: str | None = None) -> str:
    """URI tracking yang akan dipakai.

    Urutan: argumen eksplisit -> env `MLFLOW_TRACKING_URI` -> backend sqlite
    lokal.
    """
    if explicit:
        return explicit
    from_env = os.environ.get("MLFLOW_TRACKING_URI")
    if from_env:
        return from_env
    DEFAULT_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    # Empat garis miring = path absolut pada skema sqlite SQLAlchemy.
    return f"sqlite:///{DEFAULT_DB_PATH.resolve()}"


def log_cycle_run(
    origin: str,
    horizon: int,
    metrics: dict[str, Any],
    params: dict[str, Any],
    tracking: str | None = None,
    experiment: str = "ihmi_ihpr_retraining",
) -> str | None:
    """Catat satu siklus retraining sebagai MLflow run.

    Return: run id MLflow, atau None kalau tracking tidak aktif.
    """
    mlflow = _mlflow()
    if mlflow is None:
        return None

    uri = tracking_uri(tracking)
    mlflow.set_tracking_uri(uri)
    mlflow.set_experiment(experiment)

    run_name = f"retrain_{origin}_h{horizon}"
    with mlflow.start_run(run_name=run_name) as run:
        mlflow.log_params({k: v for k, v in params.items() if v is not None})
        mlflow.log_metrics(
            {
                k: float(v)
                for k, v in metrics.items()
                if isinstance(v, (int, float)) and not isinstance(v, bool)
            }
        )
        return run.info.run_id


def log_cycles_summary(
    summary: dict[str, Any],
    tracking: str | None = None,
    experiment: str = "ihmi_ihpr_retraining",
) -> int:
    """Catat ringkasan multi-siklus sebagai satu MLflow run.

    Dipakai workflow penjadwal supaya jejak eksperimen tetap ada walau
    detail per-siklus tidak dilog di runner yang sama.
    """
    mlflow = _mlflow()
    if mlflow is None:
        return 0

    uri = tracking_uri(tracking)
    mlflow.set_tracking_uri(uri)
    mlflow.set_experiment(experiment)

    with mlflow.start_run(run_name="retrain_cycles_summary") as run:
        mlflow.log_params(
            {
                "n_cycles": summary.get("n_cycles"),
                "origins": ",".join(summary.get("origins", [])),
                "auto_promoted": summary.get("auto_promoted"),
                "champion_untouched": summary.get("champion_untouched"),
            }
        )
        for horizon, agg in (summary.get("by_horizon") or {}).items():
            mlflow.log_metric(f"h{horizon}_mean_challenger_mae", float(agg["mean_challenger_mae"]))
            mlflow.log_metric(f"h{horizon}_mean_naive_mae", float(agg["mean_naive_mae"]))
            mlflow.log_metric(
                f"h{horizon}_n_cycles_beating_naive", float(agg["n_cycles_beating_naive"])
            )
        return 1
