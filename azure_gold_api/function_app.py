"""Azure Functions Python v2: API Gold + dashboard statik.

Tiga rute dilayani dari satu Function App:

  * `/api-gold/<rute>`  -> fungsi `route()` milik `scripts/gold_api.py`
  * `/api-predict/<...>` -> diteruskan ke Function App prediksi (proxy)
  * `/<lainnya>`        -> berkas statik dashboard (fallback ke index.html)

Dashboard dan API dilayani dari satu origin, jadi tidak ada CORS di sisi
browser. Logika bisnis tetap di `scripts/`, bukan di notebook fungsi ini.
"""

from __future__ import annotations

import json
import mimetypes
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

import azure.functions as func

SITE_ROOT = Path(__file__).resolve().parent
STATIC_DIR = SITE_ROOT / "static"

# `_gold_lib` membaca lokasi data dari env var ini, jadi harus di-set sebelum
# `gold_api` di-import.
os.environ.setdefault("PROJECTCLOUD_DATA_ROOT", str(SITE_ROOT / "data"))
sys.path.insert(0, str(SITE_ROOT))

import gold_api  # noqa: E402

PREDICT_UPSTREAM = os.environ.get("IHPR_PREDICT_UPSTREAM", "").rstrip("/")

app = func.FunctionApp()


def _json_response(payload: dict, status_code: int = 200) -> func.HttpResponse:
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
    except Exception as exc:  # surfaced as 500 with pesan singkat
        return _json_response({"error": str(exc)[:300]}, status_code=500)
    return _json_response(payload, status_code=status_code)


@app.route(route="api-predict/{*path}", methods=["GET", "POST"], auth_level=func.AuthLevel.ANONYMOUS)
def predict_proxy(req: func.HttpRequest) -> func.HttpResponse:
    """Teruskan ke Function App prediksi supaya browser hanya satu origin."""
    if not PREDICT_UPSTREAM:
        return _json_response(
            {"error": "IHPR_PREDICT_UPSTREAM belum dikonfigurasi"}, status_code=503
        )
    suffix = req.route_params.get("path") or ""
    target = f"{PREDICT_UPSTREAM}/{suffix}" if suffix else PREDICT_UPSTREAM
    body = req.get_body() or None
    request = urllib.request.Request(
        target,
        data=body,
        method=req.method,
        headers={"Content-Type": req.headers.get("Content-Type", "application/json")},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = response.read().decode("utf-8", "replace")
            return func.HttpResponse(payload, status_code=response.status,
                                     mimetype="application/json")
    except urllib.error.HTTPError as exc:
        payload = exc.read().decode("utf-8", "replace")
        return func.HttpResponse(payload, status_code=exc.code, mimetype="application/json")
    except Exception as exc:
        return _json_response({"error": str(exc)[:300]}, status_code=502)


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
