"""Azure Functions Python v2: API Gold + API Prediksi + dashboard statik.

Semua dilayani dari satu Function App (Consumption plan) supaya:

  * frontend dan API satu origin -> tidak ada CORS di browser;
  * tidak butuh App Service plan tambahan (kuota subscription sudah penuh).

Rute:

  * `/api-gold/<rute>`       -> fungsi `route()` milik `scripts/gold_api.py`
  * `/api-predict/<rute>`    -> `ForecastService` milik `prediction_api/`
  * `/<lainnya>`             -> berkas statik dashboard (fallback ke index.html)

Logika bisnis tetap di `scripts/` dan `prediction_api/`, bukan di file fungsi ini.
"""

from __future__ import annotations

import json
import mimetypes
import os
import sys
from pathlib import Path

import azure.functions as func

SITE_ROOT = Path(__file__).resolve().parent
STATIC_DIR = SITE_ROOT / "static"

# `_gold_lib` dan `prediction_api.config` membaca lokasi data dari env var,
# jadi harus di-set sebelum modulnya di-import.
os.environ.setdefault("PROJECTCLOUD_DATA_ROOT", str(SITE_ROOT / "data"))
os.environ.setdefault("IHPR_MODELS_DIR", str(SITE_ROOT / "models" / "ihpr"))
os.environ.setdefault("IHPR_ML_DATA_DIR", str(SITE_ROOT / "data" / "ml"))
sys.path.insert(0, str(SITE_ROOT))

import gold_api  # noqa: E402

app = func.FunctionApp()

_service = None


def forecast_service():
    """Buat `ForecastService` sekali, lalu pakai lagi (model di-cache)."""
    global _service
    if _service is None:
        from prediction_api.config import ApiSettings
        from prediction_api.service import ForecastService

        _service = ForecastService(ApiSettings.from_env())
    return _service


def _json_response(payload, status_code: int = 200) -> func.HttpResponse:
    if hasattr(payload, "model_dump"):
        payload = payload.model_dump()
    return func.HttpResponse(
        json.dumps(payload, default=str),
        status_code=status_code,
        mimetype="application/json",
    )


@app.route(route="api-gold/{*path}", methods=["GET"], auth_level=func.AuthLevel.ANONYMOUS)
def gold_route(req: func.HttpRequest) -> func.HttpResponse:
    """Teruskan rute ke fungsi `route()` yang sama dengan API lokal."""
    path = "/" + (req.route_params.get("path") or "")
    params = {k: v for k, v in req.params.items()}
    try:
        status_code, payload = gold_api.route("GET", path, params)
    except Exception as exc:
        return _json_response({"error": str(exc)[:300]}, status_code=500)
    return _json_response(payload, status_code=status_code)


@app.route(route="api-predict/health", methods=["GET"], auth_level=func.AuthLevel.ANONYMOUS)
def predict_health(req: func.HttpRequest) -> func.HttpResponse:
    try:
        status_code, payload = forecast_service().get_health()
    except Exception as exc:
        return _json_response({"error": str(exc)[:300]}, status_code=500)
    return _json_response(payload, status_code=status_code)


@app.route(route="api-predict/forecast/predict", methods=["POST"], auth_level=func.AuthLevel.ANONYMOUS)
def predict_forecast(req: func.HttpRequest) -> func.HttpResponse:
    from prediction_api.schemas import PredictRequest

    try:
        body = req.get_json() or {}
        request = PredictRequest(**body)
        payload = forecast_service().predict(request)
    except Exception as exc:
        return _json_response({"error": str(exc)[:300]}, status_code=422)
    return _json_response(payload)


@app.route(route="api-predict/forecast/model-info", methods=["GET"], auth_level=func.AuthLevel.ANONYMOUS)
def predict_model_info(req: func.HttpRequest) -> func.HttpResponse:
    try:
        payload = forecast_service().get_model_info()
    except Exception as exc:
        return _json_response({"error": str(exc)[:300]}, status_code=503)
    return _json_response(payload)


@app.route(route="api-predict/forecast/monitoring", methods=["GET"], auth_level=func.AuthLevel.ANONYMOUS)
def predict_monitoring(req: func.HttpRequest) -> func.HttpResponse:
    try:
        payload = forecast_service().get_monitoring()
    except Exception as exc:
        return _json_response({"error": str(exc)[:300]}, status_code=503)
    return _json_response(payload)


@app.route(
    route="api-predict/forecast/retraining-cycles",
    methods=["GET"],
    auth_level=func.AuthLevel.ANONYMOUS,
)
def predict_retraining_cycles(req: func.HttpRequest) -> func.HttpResponse:
    try:
        payload = forecast_service().get_retraining_cycles()
    except Exception as exc:
        return _json_response({"error": str(exc)[:300]}, status_code=503)
    return _json_response(payload)


@app.route(route="{*path}", methods=["GET"], auth_level=func.AuthLevel.ANONYMOUS)
def static_site(req: func.HttpRequest) -> func.HttpResponse:
    """Sajikan dashboard React hasil build Vite (fallback ke index.html)."""
    relative = (req.route_params.get("path") or "").strip("/")
    candidate = (STATIC_DIR / relative) if relative else STATIC_DIR / "index.html"
    if candidate.is_dir():
        candidate = candidate / "index.html"
    if not candidate.is_file():
        # Rute React Router (mis. /pasar) tidak punya berkas - kirim index.html.
        candidate = STATIC_DIR / "index.html"
    if not candidate.is_file():
        return func.HttpResponse("Dashboard belum deployed", status_code=404)
    content_type = mimetypes.guess_type(candidate.name)[0] or "application/octet-stream"
    return func.HttpResponse(candidate.read_bytes(), mimetype=content_type)
