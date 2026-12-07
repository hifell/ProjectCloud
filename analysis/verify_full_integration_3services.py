"""Uji Integrasi Live Penuh 3 Layanan (Anggota 1 + Anggota 2 + Anggota 3).

Menyalakan bersamaan dalam 1 run:
1. Gold Data API (Anggota 1)        : http://127.0.0.1:8080
2. IHPR Prediction API (Anggota 3)  : http://127.0.0.1:8081
3. Frontend Vite Server (Anggota 2) : http://127.0.0.1:5173 (proxy /api-gold & /api-predict)

Memverifikasi seluruh jalur komunikasi persis seperti yang dipanggil browser frontend
dan menyimpan hasil terverifikasi ke `analysis/integration_3services_report.json`.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_REPORT = ROOT / "analysis" / "outputs" / "integration_3services_report.json"

GOLD_PORT = int(os.environ.get("IHMI_GOLD_PORT", "8080"))
PRED_PORT = int(os.environ.get("IHMI_PRED_PORT", "8081"))
FRONT_PORT = int(os.environ.get("IHMI_FRONT_PORT", "5173"))

GOLD_BASE = f"http://127.0.0.1:{GOLD_PORT}"
PRED_BASE = f"http://127.0.0.1:{PRED_PORT}"
FRONT_BASE = f"http://127.0.0.1:{FRONT_PORT}"


def wait_for_url(url: str, timeout_s: float = 25.0) -> bool:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(0.5)
    return False


def get_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=10) as r:
        assert r.status == 200, f"GET {url} -> HTTP {r.status}"
        return json.loads(r.read().decode("utf-8"))


def post_json(url: str, payload: dict) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(req, timeout=10) as r:
        assert r.status == 200, f"POST {url} -> HTTP {r.status}"
        return json.loads(r.read().decode("utf-8"))


def main() -> int:
    npm_cmd = "npm.cmd" if os.name == "nt" else "npm"
    gold_proc = subprocess.Popen(
        [sys.executable, "scripts/gold_api.py", "--serve", "--port", str(GOLD_PORT)],
        cwd=str(ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    pred_proc = subprocess.Popen(
        [sys.executable, "-m", "prediction_api.app", "--host", "127.0.0.1", "--port", str(PRED_PORT)],
        cwd=str(ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    vite_env = {
        **os.environ,
        "VITE_PORT": str(FRONT_PORT),
        "VITE_GOLD_API": GOLD_BASE,
        "VITE_PREDICT_API": PRED_BASE,
    }
    vite_proc = subprocess.Popen(
        [npm_cmd, "run", "dev", "--", "--host", "127.0.0.1", "--port", str(FRONT_PORT)],
        cwd=str(ROOT / "frontend"),
        env=vite_env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    try:
        assert wait_for_url(f"{GOLD_BASE}/health", 20), f"Gold API (:{GOLD_PORT}) gagal start"
        assert wait_for_url(f"{PRED_BASE}/health", 25), f"Prediction API (:{PRED_PORT}) gagal start"
        assert wait_for_url(f"{FRONT_BASE}/", 25), f"Vite Frontend (:{FRONT_PORT}) gagal start"
        print(f"[OK] Ketiga layanan aktif bersamaan (:{GOLD_PORT}, :{PRED_PORT}, :{FRONT_PORT})")

        # 1. Health kedua API melalui Vite proxy
        gold_health = get_json(f"{FRONT_BASE}/api-gold/health")
        pred_health = get_json(f"{FRONT_BASE}/api-predict/health")
        assert gold_health["status"] == "ok"
        assert pred_health["status"] == "ok"
        assert pred_health["models_loaded"] == {"h1": True, "h2": True, "h4": True}
        assert pred_health["valid_cities_count"] == 17
        print(
            f"[OK] Proxy /api-gold/health ({gold_health['service']}) & "
            f"/api-predict/health ({pred_health['service']}, 17 kota, 3 model loaded)"
        )

        # 2. Multi-horizon prediction Bandung (3273, TOTAL) via Vite proxy
        bandung_preds = []
        for h in (1, 2, 4):
            res = post_json(
                f"{FRONT_BASE}/api-predict/forecast/predict",
                {"geography_code": "3273", "building_type": "TOTAL", "horizon": h},
            )
            bandung_preds.append(res)
            print(
                f"[OK] POST /api-predict/forecast/predict Bandung h={h} -> "
                f"{res['forecast_period']} = {res['forecast_index']} "
                f"(naive={res['baseline_naive_index']}, model={res['model_name']})"
            )

        # 3. Cross-API consistency: Gold API Bandung 2026Q3 == Prediction API baseline_naive_index
        gold_bdg = get_json(
            f"{FRONT_BASE}/api-gold/price-index?area=BANDUNG&building_type=TOTAL&vintage=2026Q3&limit=50"
        )
        gold_bdg_latest = next(r["index_value"] for r in gold_bdg["rows"] if r["period"] == "2026Q3")
        assert round(gold_bdg_latest, 2) == round(bandung_preds[0]["baseline_naive_index"], 2)
        print(
            f"[OK] Cross-API Consistency (Gold vs ML): Bandung 2026Q3 = {gold_bdg_latest} "
            f"== baseline_naive_index ({bandung_preds[0]['baseline_naive_index']})"
        )

        # 4. Edge cases: Samarinda (6472) & Palembang (1671 - stale origin check)
        smr_h4 = post_json(
            f"{FRONT_BASE}/api-predict/forecast/predict",
            {"geography_code": "6472", "building_type": "TOTAL", "horizon": 4},
        )
        plb_h1 = post_json(
            f"{FRONT_BASE}/api-predict/forecast/predict",
            {"geography_code": "1671", "building_type": "TOTAL", "horizon": 1},
        )
        print(
            f"[OK] Edge-case Samarinda (6472) h=4 -> {smr_h4['forecast_period']}={smr_h4['forecast_index']} "
            f"(origin={smr_h4['source_period']}, stale={smr_h4['is_stale_origin']})"
        )
        print(
            f"[OK] Edge-case Palembang (1671) h=1 -> {plb_h1['forecast_period']}={plb_h1['forecast_index']} "
            f"(origin={plb_h1['source_period']}, stale={plb_h1['is_stale_origin']})"
        )

        # 5. Model Info & Monitoring via proxy
        model_info = get_json(f"{FRONT_BASE}/api-predict/forecast/model-info")
        monitoring = get_json(f"{FRONT_BASE}/api-predict/forecast/monitoring")
        assert set(model_info["models"].keys()) == {"1", "2", "4"}
        assert "actual_observations" in monitoring and "simulations_and_dry_runs" in monitoring
        drift_status = monitoring["actual_observations"]["feature_drift"]["overall_status"]
        perf_status = monitoring["actual_observations"]["performance_monitoring"]["overall_status"]
        retrain_rec = monitoring["actual_observations"]["vintage_and_retraining"][
            "latest_retraining_recommendation"
        ]["recommendation"]
        print(
            f"[OK] GET /api-predict/forecast/model-info & /monitoring -> "
            f"drift={drift_status}, perf={perf_status}, retrain={retrain_rec}"
        )

        report = {
            "status": "PASS",
            "services_tested": [f"gold_api:{GOLD_PORT}", f"prediction_api:{PRED_PORT}", f"vite_frontend:{FRONT_PORT}"],
            "gold_health": gold_health,
            "predict_health": pred_health,
            "bandung_forecasts": bandung_preds,
            "samarinda_h4": smr_h4,
            "palembang_h1": plb_h1,
            "model_info_summary": {
                h: {
                    "config_id": m["config_id"],
                    "test_mae": m["test_metrics"]["mae"],
                    "test_rmse": m["test_metrics"]["rmse"],
                    "naive_mae": m["naive_baseline_comparison"]["naive_mae"],
                    "beats_naive_mae": m["naive_baseline_comparison"]["beats_naive_mae"],
                    "beats_naive_rmse": m["naive_baseline_comparison"]["beats_naive_rmse"],
                }
                for h, m in model_info["models"].items()
            },
            "monitoring_actual_summary": {
                "feature_drift_status": drift_status,
                "performance_monitoring_status": perf_status,
                "retraining_recommendation": retrain_rec,
            },
        }
        OUT_REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\n=== INTEGRASI LIVE 3 LAYANAN (GOLD + ML + FRONTEND): ALL PASS ===")
        print(f"Laporan JSON tersimpan di: {OUT_REPORT}")
        return 0
    finally:
        for proc in (vite_proc, pred_proc, gold_proc):
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    sys.exit(main())
