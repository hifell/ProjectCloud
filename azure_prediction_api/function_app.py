"""Azure Functions Python v2 ASGI entry point for the IHPR Prediction API.

Wraps the existing FastAPI application (``prediction_api.app``) via
``azure.functions.AsgiFunctionApp`` without duplicating prediction, model loading,
or validation logic. Supports both:
  1. Self-contained staged/deployed bundles (local ``prediction_api/``, ``models/ihpr/``,
     and ``data/ml/`` inside this directory).
  2. In-repository local runs via ``func start`` (falling back to parent repo paths).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

import azure.functions as func

APP_ROOT = Path(__file__).resolve().parent
REPO_ROOT = APP_ROOT.parent


def resolve_runtime_paths(
    app_root: Path = APP_ROOT,
    repo_root: Path = REPO_ROOT,
) -> tuple[Path, Path, Path]:
    """Determine (import_root, models_dir, ml_data_dir) for bundled or in-repo execution."""
    bundled_pkg = app_root / "prediction_api"
    bundled_models = app_root / "models" / "ihpr"
    bundled_ml_data = app_root / "data" / "ml"

    import_root = app_root if bundled_pkg.exists() else repo_root
    models_dir = bundled_models if bundled_models.exists() else (repo_root / "models" / "ihpr")
    ml_data_dir = bundled_ml_data if bundled_ml_data.exists() else (repo_root / "data" / "ml")
    return import_root, models_dir, ml_data_dir


def build_fastapi_app(
    app_root: Path = APP_ROOT,
    repo_root: Path = REPO_ROOT,
) -> Any:
    """Configure environment defaults (if unset) and return the FastAPI ASGI app."""
    import_root, default_models_dir, default_ml_data_dir = resolve_runtime_paths(app_root, repo_root)

    if str(import_root) not in sys.path:
        sys.path.insert(0, str(import_root))

    # Apply defaults before importing prediction_api.app; explicit App Settings win.
    os.environ.setdefault("IHPR_MODELS_DIR", str(default_models_dir))
    os.environ.setdefault("IHPR_ML_DATA_DIR", str(default_ml_data_dir))
    os.environ.setdefault("IHPR_LOG_LEVEL", "INFO")

    from prediction_api.app import create_app
    from prediction_api.config import ApiSettings

    return create_app(ApiSettings.from_env())


fastapi_app = build_fastapi_app()

# NOTE: AuthLevel.ANONYMOUS is intended for local testing or behind Azure API Management.
# For direct public exposure in production, switch to AuthLevel.FUNCTION or enable EasyAuth/APIM.
app = func.AsgiFunctionApp(
    app=fastapi_app,
    http_auth_level=func.AuthLevel.ANONYMOUS,
)
