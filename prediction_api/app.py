"""FastAPI application and local HTTP entry point for IHPR Prediction API."""

from __future__ import annotations

import argparse
import logging
import sys

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from prediction_api.config import ApiSettings
from prediction_api.model_loader import ModelLoadError, ModelNotFoundError
from prediction_api.schemas import (
    HealthResponse,
    ModelInfoResponse,
    MonitoringResponse,
    PredictRequest,
    PredictResponse,
    RetrainingCyclesResponse,
)
from prediction_api.service import ArtifactUnavailableError, ForecastService, ValidationFailure


def create_app(settings: ApiSettings | None = None) -> FastAPI:
    """Create a configured FastAPI instance backed by read-only champion artifacts."""
    cfg = settings or ApiSettings.from_env()
    logging.basicConfig(
        level=getattr(logging, cfg.log_level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    service = ForecastService(cfg)
    app = FastAPI(
        title="IHPR Regional Forecasting Prediction API",
        description=(
            "Layanan prediksi Indeks Harga Properti Residensial (IHPR, basis 2018=100) "
            "untuk 17 kota cakupan Bank Indonesia pada horizon 1, 2, dan 4 triwulan."
        ),
        version="1.0.0",
    )
    app.state.forecast_service = service

    @app.exception_handler(ValidationFailure)
    async def _validation_exception_handler(_: Request, exc: ValidationFailure) -> JSONResponse:
        return JSONResponse(status_code=422, content={"error": "validation_error", "detail": str(exc)})

    @app.exception_handler(ModelNotFoundError)
    async def _model_not_found_handler(_: Request, exc: ModelNotFoundError) -> JSONResponse:
        return JSONResponse(status_code=503, content={"error": "model_not_found", "detail": str(exc)})

    @app.exception_handler(ModelLoadError)
    async def _model_load_error_handler(_: Request, exc: ModelLoadError) -> JSONResponse:
        return JSONResponse(status_code=503, content={"error": "model_load_error", "detail": str(exc)})

    @app.exception_handler(ArtifactUnavailableError)
    async def _artifact_unavailable_handler(_: Request, exc: ArtifactUnavailableError) -> JSONResponse:
        return JSONResponse(status_code=503, content={"error": "artifact_unavailable", "detail": str(exc)})

    @app.get("/health", response_model=HealthResponse)
    async def health() -> JSONResponse:
        status_code, payload = service.get_health()
        return JSONResponse(status_code=status_code, content=payload.model_dump())

    @app.post("/forecast/predict", response_model=PredictResponse)
    async def forecast_predict(req: PredictRequest) -> PredictResponse:
        return service.predict(req)

    @app.get("/forecast/model-info", response_model=ModelInfoResponse)
    async def forecast_model_info() -> ModelInfoResponse:
        return service.get_model_info()

    @app.get("/forecast/monitoring", response_model=MonitoringResponse)
    async def forecast_monitoring() -> MonitoringResponse:
        return service.get_monitoring()

    @app.get("/forecast/retraining-cycles", response_model=RetrainingCyclesResponse)
    async def forecast_retraining_cycles() -> RetrainingCyclesResponse:
        return service.get_retraining_cycles()

    return app


app = create_app()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run local IHPR Prediction API server.")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8081, help="Bind port (default: 8081)")
    args = parser.parse_args(argv)

    uvicorn.run("prediction_api.app:app", host=args.host, port=args.port, log_level="info")
    return 0


if __name__ == "__main__":
    sys.exit(main())
