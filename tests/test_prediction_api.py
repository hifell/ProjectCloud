"""Integration and unit tests for Prediction API (Fase 3).

Uses a zero-socket ASGI 3.0 coroutine driver with explicit step/time guards
so FastAPI routing, Pydantic validation, exception handlers, and JSON responses
are tested directly without hanging on Windows sandbox socketpair restrictions.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
import time
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline

from prediction_api.app import create_app
from prediction_api.config import MODEL_FEATURE_COLS, ApiSettings
from prediction_api.model_loader import ChampionModelStore

CHAMPION_FILES = (
    Path("models/ihpr/model_h1.joblib"),
    Path("models/ihpr/model_h2.joblib"),
    Path("models/ihpr/model_h4.joblib"),
    Path("models/ihpr/registry.json"),
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def asgi_request(
    app: Any,
    method: str,
    path: str,
    json_body: dict[str, Any] | None = None,
    raw_body: bytes | None = None,
    timeout_seconds: float = 5.0,
) -> tuple[int, dict[str, Any]]:
    """Invoke a FastAPI ASGI 3.0 app directly with a strict timeout guard."""
    if raw_body is not None:
        body = raw_body
    elif json_body is not None:
        body = json.dumps(json_body).encode("utf-8")
    else:
        body = b""

    headers = [
        (b"content-type", b"application/json"),
        (b"content-length", str(len(body)).encode("ascii")),
    ]
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method.upper(),
        "scheme": "http",
        "path": path,
        "raw_path": path.encode("ascii"),
        "query_string": b"",
        "headers": headers,
        "client": ("127.0.0.1", 12345),
        "server": ("testserver", 80),
    }

    in_queue = [{"type": "http.request", "body": body, "more_body": False}]
    sent_messages: list[dict[str, Any]] = []

    async def receive() -> dict[str, Any]:
        if in_queue:
            return in_queue.pop(0)
        return {"type": "http.disconnect"}

    async def send(message: dict[str, Any]) -> None:
        sent_messages.append(message)

    coro = app(scope, receive, send)
    deadline = time.monotonic() + timeout_seconds
    steps = 0
    try:
        while True:
            if time.monotonic() > deadline:
                raise TimeoutError(f"ASGI call timed out after {timeout_seconds}s: {method} {path}")
            steps += 1
            if steps > 5000:
                raise RuntimeError(f"ASGI call exceeded step budget: {method} {path}")
            coro.send(None)
    except StopIteration:
        pass
    finally:
        coro.close()

    status_code = 500
    resp_chunks: list[bytes] = []
    for msg in sent_messages:
        if msg["type"] == "http.response.start":
            status_code = int(msg["status"])
        elif msg["type"] == "http.response.body":
            resp_chunks.append(msg.get("body", b""))

    raw_resp = b"".join(resp_chunks).decode("utf-8")
    payload = json.loads(raw_resp) if raw_resp else {}
    return status_code, payload


class TestPredictionAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        for p in CHAMPION_FILES:
            if not p.exists():
                raise unittest.SkipTest(f"Missing champion artifact: {p}")
        if not Path("data/ml/features_lag_only.parquet").exists():
            raise unittest.SkipTest("Missing data/ml/features_lag_only.parquet")

        cls.initial_hashes = {p: _sha256(p) for p in CHAMPION_FILES}
        cls.app = create_app(ApiSettings.from_env())

    @classmethod
    def tearDownClass(cls) -> None:
        final_hashes = {p: _sha256(p) for p in CHAMPION_FILES}
        if final_hashes != cls.initial_hashes:
            raise AssertionError("Champion artifacts or registry.json changed during tests!")

    def test_01_health_endpoint_ok(self) -> None:
        status, data = asgi_request(self.app, "GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["models_loaded"], {"h1": True, "h2": True, "h4": True})
        self.assertTrue(data["features_available"])
        self.assertEqual(data["valid_cities_count"], 17)
        self.assertEqual(data["errors"], [])

    def test_02_champion_models_loaded_readonly(self) -> None:
        store = ChampionModelStore(Path("models/ihpr"))
        for h in (1, 2, 4):
            model, meta = store.load_model(h)
            self.assertTrue(hasattr(model, "predict"))
            self.assertEqual(meta["horizon"], h)
            self.assertEqual(meta["feature_cols"], MODEL_FEATURE_COLS)

    def test_03_predict_horizon_1_ok(self) -> None:
        status, data = asgi_request(
            self.app, "POST", "/forecast/predict",
            {"geography_code": "3273", "building_type": "TOTAL", "horizon": 1},
        )
        self.assertEqual(status, 200)
        self.assertEqual(data["geography_code"], "3273")
        self.assertEqual(data["building_type"], "TOTAL")
        self.assertEqual(data["horizon"], 1)
        self.assertEqual(data["source_period"], "2026Q3")
        self.assertEqual(data["forecast_period"], "2026Q4")
        self.assertFalse(data["is_stale_origin"])
        self.assertEqual(data["model_name"], "Ridge_a1")

    def test_04_predict_horizon_2_ok(self) -> None:
        status, data = asgi_request(
            self.app, "POST", "/forecast/predict",
            {"geography_code": "3273", "building_type": "TOTAL", "horizon": 2},
        )
        self.assertEqual(status, 200)
        self.assertEqual(data["horizon"], 2)
        self.assertEqual(data["source_period"], "2026Q3")
        self.assertEqual(data["forecast_period"], "2027Q1")
        self.assertEqual(data["model_name"], "Ridge_a10")

    def test_05_predict_horizon_4_ok(self) -> None:
        status, data = asgi_request(
            self.app, "POST", "/forecast/predict",
            {"geography_code": "3273", "building_type": "TOTAL", "horizon": 4},
        )
        self.assertEqual(status, 200)
        self.assertEqual(data["horizon"], 4)
        self.assertEqual(data["source_period"], "2026Q3")
        self.assertEqual(data["forecast_period"], "2027Q3")
        self.assertEqual(data["model_name"], "Ridge_a10")

    def test_06_invalid_horizon_rejected(self) -> None:
        for bad_h in (0, 3, 5, -1):
            status, data = asgi_request(
                self.app, "POST", "/forecast/predict",
                {"geography_code": "3273", "building_type": "TOTAL", "horizon": bad_h},
            )
            self.assertEqual(status, 422, msg=f"Expected 422 for horizon={bad_h}, got {status}: {data}")

    def test_07_unknown_city_rejected(self) -> None:
        for bad_city in ("9999", "0000", "UNKNOWN"):
            status, _ = asgi_request(
                self.app, "POST", "/forecast/predict",
                {"geography_code": bad_city, "building_type": "TOTAL", "horizon": 1},
            )
            self.assertEqual(status, 422)

    def test_08_unknown_building_type_and_malformed_body_rejected(self) -> None:
        status_bt, _ = asgi_request(
            self.app, "POST", "/forecast/predict",
            {"geography_code": "3273", "building_type": "MEWAH", "horizon": 1},
        )
        self.assertEqual(status_bt, 422)

        status_mal, _ = asgi_request(
            self.app, "POST", "/forecast/predict",
            raw_body=b"{invalid json",
        )
        self.assertEqual(status_mal, 422)

    def test_09_stale_origin_series_and_provenance_distinction(self) -> None:
        # 1671 PALEMBANG BESAR has latest clean source_period = 2025Q3 (< 2026Q3)
        for h, expected_target in [(1, "2025Q4"), (2, "2026Q1"), (4, "2026Q3")]:
            status, data = asgi_request(
                self.app, "POST", "/forecast/predict",
                {"geography_code": "1671", "building_type": "BESAR", "horizon": h},
            )
            self.assertEqual(status, 200)
            self.assertEqual(data["source_period"], "2025Q3")
            self.assertEqual(data["latest_dataset_period"], "2026Q3")
            self.assertTrue(data["is_stale_origin"])
            self.assertEqual(data["forecast_period"], expected_target)
            # Provenance must distinguish vintage 2026Q3 from series observation 2025Q3
            self.assertIn("vintage 2026Q3", data["provenance"])
            self.assertIn("2025Q3", data["provenance"])

        # 1871 BANDAR LAMPUNG TOTAL has NaN rolling_mean_bi_qoq_4q handled by pipeline imputer
        st_bl, d_bl = asgi_request(
            self.app, "POST", "/forecast/predict",
            {"geography_code": "1871", "building_type": "TOTAL", "horizon": 1},
        )
        self.assertEqual(st_bl, 200)
        self.assertTrue(d_bl["has_imputed_rolling_feature"])

    def test_10_missing_core_feature_returns_422(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            ml_dir = tmp_path / "ml"
            ml_dir.mkdir(parents=True, exist_ok=True)
            df = pd.read_parquet("data/ml/features_lag_only.parquet")
            # Nullify core feature index_value on the latest row of 3273 TOTAL
            mask = (df["geography_code"] == "3273") & (df["building_type"] == "TOTAL") & (df["period"] == "2026Q3")
            df.loc[mask, "index_value"] = np.nan
            df.to_parquet(ml_dir / "features_lag_only.parquet", index=False)

            isolated_app = create_app(ApiSettings(models_dir=Path("models/ihpr"), ml_data_dir=ml_dir))
            status, data = asgi_request(
                isolated_app, "POST", "/forecast/predict",
                {"geography_code": "3273", "building_type": "TOTAL", "horizon": 1},
            )
            self.assertEqual(status, 422)
            self.assertEqual(data["error"], "validation_error")

    def test_11_missing_or_corrupt_model_file_returns_503(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_models = Path(tmp) / "models"
            tmp_models.mkdir(parents=True, exist_ok=True)
            shutil.copy2("models/ihpr/registry.json", tmp_models / "registry.json")
            shutil.copy2("models/ihpr/model_h1.joblib", tmp_models / "model_h1.joblib")
            # Intentionally omit model_h2.joblib and corrupt model_h4.joblib
            (tmp_models / "model_h4.joblib").write_bytes(b"corrupt-bytes")

            bad_app = create_app(ApiSettings(models_dir=tmp_models, ml_data_dir=Path("data/ml")))
            h_status, h_data = asgi_request(bad_app, "GET", "/health")
            self.assertEqual(h_status, 503)
            self.assertEqual(h_data["status"], "degraded")
            self.assertTrue(h_data["models_loaded"]["h1"])
            self.assertFalse(h_data["models_loaded"]["h2"])
            self.assertFalse(h_data["models_loaded"]["h4"])

            p2_status, p2_data = asgi_request(
                bad_app, "POST", "/forecast/predict",
                {"geography_code": "3273", "building_type": "TOTAL", "horizon": 2},
            )
            self.assertEqual(p2_status, 503)
            self.assertEqual(p2_data["error"], "model_not_found")

            p4_status, p4_data = asgi_request(
                bad_app, "POST", "/forecast/predict",
                {"geography_code": "3273", "building_type": "TOTAL", "horizon": 4},
            )
            self.assertEqual(p4_status, 503)
            self.assertEqual(p4_data["error"], "model_load_error")

    def test_12_model_info_returns_verified_metrics(self) -> None:
        status, data = asgi_request(self.app, "GET", "/forecast/model-info")
        self.assertEqual(status, 200)
        self.assertEqual(data["target_vintage"], "2026Q3")
        self.assertEqual(data["index_base"], "2018=100")
        self.assertEqual(data["decision_status"], "provisional_pending_D4")
        self.assertEqual(set(data["models"].keys()), {"1", "2", "4"})

        # Verify factual metrics against registry.json
        reg = json.loads(Path("models/ihpr/registry.json").read_text(encoding="utf-8"))
        for h_str in ("1", "2", "4"):
            self.assertEqual(data["models"][h_str]["config_id"], reg["models"][h_str]["config_id"])
            self.assertAlmostEqual(data["models"][h_str]["test_metrics"]["mae"], reg["models"][h_str]["mae"], places=5)
        self.assertFalse(data["models"]["1"]["naive_baseline_comparison"]["beats_naive_mae"])
        self.assertTrue(data["models"]["2"]["naive_baseline_comparison"]["beats_naive_mae"])
        self.assertTrue(data["models"]["4"]["naive_baseline_comparison"]["beats_naive_mae"])

    def test_13_monitoring_separates_actual_from_simulation(self) -> None:
        status, data = asgi_request(self.app, "GET", "/forecast/monitoring")
        self.assertEqual(status, 200)
        actual = data["actual_observations"]
        sims = data["simulations_and_dry_runs"]

        self.assertIn("feature_drift", actual)
        self.assertIn("performance_monitoring", actual)
        self.assertIn("vintage_and_retraining", actual)
        self.assertNotIn("controlled_simulations", actual)
        self.assertNotIn("controlled_drift_simulations", actual)

        self.assertTrue(sims["controlled_drift_simulations"]["is_simulation"])
        self.assertIn("BUKAN observasi produksi aktual", sims["warning"])

    def test_14_output_is_ihpr_index_not_rupiah(self) -> None:
        for h in (1, 2, 4):
            status, data = asgi_request(
                self.app, "POST", "/forecast/predict",
                {"geography_code": "3578", "building_type": "TOTAL", "horizon": h},
            )
            self.assertEqual(status, 200)
            self.assertEqual(data["index_base"], "2018=100")
            self.assertIn("not IDR", data["unit"])
            self.assertIn("bukan nominal harga rumah dalam Rupiah", data["disclaimer"])
            self.assertGreater(data["forecast_index"], 80.0)
            self.assertLess(data["forecast_index"], 200.0)

    def test_15_no_training_or_fit_called_during_inference(self) -> None:
        with patch.object(Pipeline, "fit", side_effect=AssertionError("fit must not be called")), \
             patch.object(Ridge, "fit", side_effect=AssertionError("Ridge.fit must not be called")):
            for h in (1, 2, 4):
                status, _ = asgi_request(
                    self.app, "POST", "/forecast/predict",
                    {"geography_code": "3273", "building_type": "TOTAL", "horizon": h},
                )
                self.assertEqual(status, 200)

    def test_16_model_cache_isolated_across_horizons(self) -> None:
        store = ChampionModelStore(Path("models/ihpr"))
        m1_first, _ = store.load_model(1)
        m1_second, _ = store.load_model(1)
        m2, _ = store.load_model(2)
        m4, _ = store.load_model(4)

        self.assertIs(m1_first, m1_second)
        self.assertIsNot(m1_first, m2)
        self.assertIsNot(m2, m4)
        self.assertAlmostEqual(float(m1_first.named_steps["reg"].alpha), 1.0)
        self.assertAlmostEqual(float(m2.named_steps["reg"].alpha), 10.0)
        self.assertAlmostEqual(float(m4.named_steps["reg"].alpha), 10.0)

        # Verify joblib.load is only called once per horizon while cached
        with patch.object(joblib, "load", side_effect=AssertionError("Should use cache")) as _:
            cached_m1, _ = store.load_model(1)
            self.assertIs(cached_m1, m1_first)

    def test_17_response_consistency_across_repeated_calls(self) -> None:
        s1, d1 = asgi_request(
            self.app, "POST", "/forecast/predict",
            {"geography_code": "7371", "building_type": "MENENGAH", "horizon": 2},
        )
        s2, d2 = asgi_request(
            self.app, "POST", "/forecast/predict",
            {"geography_code": "7371", "building_type": "MENENGAH", "horizon": 2},
        )
        self.assertEqual(s1, 200)
        self.assertEqual(s2, 200)
        self.assertEqual(d1, d2)

    def test_18_champion_sha256_unchanged(self) -> None:
        current = {p: _sha256(p) for p in CHAMPION_FILES}
        self.assertEqual(current, self.initial_hashes)


if __name__ == "__main__":
    unittest.main()
