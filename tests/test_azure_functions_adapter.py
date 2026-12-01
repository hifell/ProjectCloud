"""Unit and integration tests for Azure Functions adapter and deployment staging (Fase 4C)."""

from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import json
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from typing import Iterator
from unittest.mock import patch

from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline

from azure_prediction_api.stage_bundle import (
    REQUIRED_ML_DATA_FILES,
    REQUIRED_MODEL_FILES,
    stage_bundle,
)
from tests.test_prediction_api import CHAMPION_FILES, _sha256, asgi_request


def _make_mock_azure_functions() -> types.ModuleType:
    """Create a lightweight mock of azure.functions for offline adapter testing."""
    az_pkg = types.ModuleType("azure")
    func_mod = types.ModuleType("azure.functions")

    class AuthLevel:
        ANONYMOUS = "ANONYMOUS"
        FUNCTION = "FUNCTION"
        ADMIN = "ADMIN"

    class AsgiFunctionApp:
        def __init__(self, app: object, http_auth_level: str = AuthLevel.ANONYMOUS) -> None:
            self.app = app
            self.http_auth_level = http_auth_level

    func_mod.AuthLevel = AuthLevel
    func_mod.AsgiFunctionApp = AsgiFunctionApp
    az_pkg.functions = func_mod
    return az_pkg


@contextlib.contextmanager
def _mock_azure_only() -> Iterator[None]:
    """Inject mock azure.functions into sys.modules without rolling back other imports."""
    az_pkg = _make_mock_azure_functions()
    prev_az = sys.modules.get("azure")
    prev_func = sys.modules.get("azure.functions")
    prev_path = list(sys.path)
    sys.modules["azure"] = az_pkg
    sys.modules["azure.functions"] = az_pkg.functions
    try:
        yield
    finally:
        if prev_az is None:
            sys.modules.pop("azure", None)
        else:
            sys.modules["azure"] = prev_az
        if prev_func is None:
            sys.modules.pop("azure.functions", None)
        else:
            sys.modules["azure.functions"] = prev_func
        sys.path[:] = prev_path


class TestAzureFunctionsAdapter(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.repo_root = Path(__file__).resolve().parent.parent
        cls.az_dir = cls.repo_root / "azure_prediction_api"
        for p in CHAMPION_FILES:
            if not p.exists():
                raise unittest.SkipTest(f"Missing champion file: {p}")
        cls.initial_hashes = {p: _sha256(p) for p in CHAMPION_FILES}

    @classmethod
    def tearDownClass(cls) -> None:
        final_hashes = {p: _sha256(p) for p in CHAMPION_FILES}
        if final_hashes != cls.initial_hashes:
            raise AssertionError("Champion files or registry.json modified during Fase 4C tests!")

    def test_01_deployment_folder_structure_and_configs(self) -> None:
        for fname in (
            "function_app.py",
            "host.json",
            "requirements.txt",
            "local.settings.json.example",
            "README.md",
            "stage_bundle.py",
        ):
            self.assertTrue((self.az_dir / fname).exists(), msg=f"Missing {fname}")

        host_cfg = json.loads((self.az_dir / "host.json").read_text(encoding="utf-8"))
        self.assertEqual(host_cfg["version"], "2.0")
        self.assertEqual(host_cfg["extensions"]["http"]["routePrefix"], "")

        local_cfg = json.loads((self.az_dir / "local.settings.json.example").read_text(encoding="utf-8"))
        vals = local_cfg["Values"]
        self.assertEqual(vals["FUNCTIONS_WORKER_RUNTIME"], "python")
        self.assertIn("IHPR_MODELS_DIR", vals)
        self.assertIn("IHPR_ML_DATA_DIR", vals)
        self.assertIn("IHPR_LOG_LEVEL", vals)
        # Ensure no secret/connection string is hardcoded
        self.assertEqual(vals["AzureWebJobsStorage"], "")

    def test_02_azure_requirements_pinned_runtime_only(self) -> None:
        req_text = (self.az_dir / "requirements.txt").read_text(encoding="utf-8")
        for expected_pin in (
            "azure-functions==1.24.0",
            "fastapi==0.135.3",
            "pydantic==2.12.5",
            "joblib==1.6.0",
            "scikit-learn==1.9.1",
            "pandas==2.3.0",
            "pyarrow==26.0.0",
            "numpy==2.4.4",
            "scipy==1.18.1",
        ):
            self.assertIn(expected_pin, req_text)
        self.assertNotIn("httpx", req_text)
        self.assertNotIn("pytest", req_text)

    def test_03_adapter_wraps_fastapi_and_preserves_routes(self) -> None:
        with _mock_azure_only():
            spec = importlib.util.spec_from_file_location(
                "test_az_function_app", self.az_dir / "function_app.py"
            )
            assert spec is not None and spec.loader is not None
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)

            self.assertEqual(mod.app.http_auth_level, "ANONYMOUS")
            routes = {r.path for r in mod.fastapi_app.routes if hasattr(r, "methods")}
            for expected_path in ("/health", "/forecast/predict", "/forecast/model-info", "/forecast/monitoring"):
                self.assertIn(expected_path, routes)

    def test_04_staged_bundle_self_contained_and_serves_all_endpoints(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bundle_dir = Path(tmp) / "bundle"
            manifest = stage_bundle(self.repo_root, bundle_dir)

            for mf in REQUIRED_MODEL_FILES:
                self.assertTrue((bundle_dir / "models" / "ihpr" / mf).exists())
                self.assertEqual(
                    manifest["champion_checksums"][mf]["source_sha256"],
                    manifest["champion_checksums"][mf]["staged_sha256"],
                )
            for df in REQUIRED_ML_DATA_FILES:
                self.assertTrue((bundle_dir / "data" / "ml" / df).exists())
            self.assertTrue((bundle_dir / "prediction_api" / "app.py").exists())
            self.assertFalse((bundle_dir / "models" / "ihpr" / "candidates").exists())

            # Load function_app from inside the staged bundle with isolated env paths
            env_patch = {
                "IHPR_MODELS_DIR": str(bundle_dir / "models" / "ihpr"),
                "IHPR_ML_DATA_DIR": str(bundle_dir / "data" / "ml"),
                "IHPR_LOG_LEVEL": "INFO",
            }
            with patch.dict(os.environ, env_patch), _mock_azure_only():
                spec = importlib.util.spec_from_file_location(
                    "staged_function_app", bundle_dir / "function_app.py"
                )
                assert spec is not None and spec.loader is not None
                staged_mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(staged_mod)

                imp_root, m_dir, d_dir = staged_mod.resolve_runtime_paths(
                    app_root=bundle_dir, repo_root=Path(tmp) / "nonexistent_parent"
                )
                self.assertEqual(imp_root, bundle_dir)
                self.assertEqual(m_dir, bundle_dir / "models" / "ihpr")
                self.assertEqual(d_dir, bundle_dir / "data" / "ml")

                wrapped_fastapi = staged_mod.app.app
                st_h, d_h = asgi_request(wrapped_fastapi, "GET", "/health")
                self.assertEqual(st_h, 200)
                self.assertEqual(d_h["status"], "ok")

                with patch.object(Pipeline, "fit", side_effect=AssertionError("fit forbidden")), \
                     patch.object(Ridge, "fit", side_effect=AssertionError("fit forbidden")):
                    st_p, d_p = asgi_request(
                        wrapped_fastapi, "POST", "/forecast/predict",
                        {"geography_code": "3273", "building_type": "TOTAL", "horizon": 1},
                    )
                self.assertEqual(st_p, 200)
                self.assertEqual(d_p["decision_status"], "provisional_pending_D4")

                st_i, d_i = asgi_request(wrapped_fastapi, "GET", "/forecast/model-info")
                self.assertEqual(st_i, 200)
                self.assertEqual(d_i["decision_status"], "provisional_pending_D4")

                st_m, d_m = asgi_request(wrapped_fastapi, "GET", "/forecast/monitoring")
                self.assertEqual(st_m, 200)
                self.assertIn("feature_drift", d_m["actual_observations"])
                self.assertEqual(d_m["actual_observations"]["performance_monitoring"]["horizons"]["4"]["status"], "warning")
                self.assertTrue(d_m["simulations_and_dry_runs"]["controlled_drift_simulations"]["is_simulation"])

    def test_05_champion_sha256_untouched(self) -> None:
        current = {p: _sha256(p) for p in CHAMPION_FILES}
        self.assertEqual(current, self.initial_hashes)


if __name__ == "__main__":
    unittest.main()
