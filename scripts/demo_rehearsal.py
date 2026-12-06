"""Rehearsal demo: cek seluruh jalur yang dipakai saat presentasi.

Menembak URL live (Azure Functions) dan mencetak PASS/FAIL per langkah.
Dipakai pagi hari presentasi sebagai checklist terakhir.

Contoh:
    python3 scripts/demo_rehearsal.py
    python3 scripts/demo_rehearsal.py --base http://127.0.0.1:8080
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass
class Step:
    name: str
    ok: bool
    detail: str


def get(base: str, path: str, timeout: int = 60) -> tuple[int, str]:
    url = f"{base.rstrip('/')}{path}"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            return response.status, response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")
    except Exception as exc:  # noqa: BLE001 - laporan kegagalan apa pun
        return 0, str(exc)


def get_retry(base: str, path: str, tries: int = 3, wait: int = 8) -> tuple[int, str]:
    """Health check dengan percobaan ulang.

    Function App yang baru start butuh beberapa detik untuk memuat model, dan
    endpoint health sempat balas 503 saat itu. Menunggu dulu lebih sahih
    daripada menandai demo gagal.
    """
    status, body = get(base, path)
    for _ in range(tries - 1):
        if status == 200:
            return status, body
        time.sleep(wait)
        status, body = get(base, path)
    return status, body


def post(base: str, path: str, payload: dict, timeout: int = 60) -> tuple[int, str]:
    url = f"{base.rstrip('/')}{path}"
    request = urllib.request.Request(
        url, data=json.dumps(payload).encode(), method="POST",
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")
    except Exception as exc:  # noqa: BLE001
        return 0, str(exc)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base", default="https://func-ihmi.azurewebsites.net")
    args = ap.parse_args()
    base = args.base
    steps: list[Step] = []

    # 1. Dashboard
    status, body = get(base, "/")
    steps.append(Step("dashboard (halaman utama)", status == 200 and "<div id=\"root\"" in body,
                      f"HTTP {status}"))

    # 2. API Gold - semua rute yang dipakai modul dashboard
    gold_routes = [
        "/api-gold/health", "/api-gold/tables", "/api-gold/price-index",
        "/api-gold/price-growth", "/api-gold/city-comparison",
        "/api-gold/backlog", "/api-gold/housing-condition", "/api-gold/socioeconomic",
        "/api-gold/supply", "/api-gold/geo", "/api-gold/periods", "/api-gold/exceptions",
    ]
    for route in gold_routes:
        status, body = get(base, route)
        steps.append(Step(f"Gold API {route}", status == 200, f"HTTP {status}"))

    # Rute yang butuh parameter wajib
    status, body = get(base, "/api-gold/price-trend?area=BANDUNG&building_type=TOTAL")
    steps.append(Step("Gold API /api-gold/price-trend?area=BANDUNG", status == 200, f"HTTP {status}"))

    # 3. Fallback snapshot (dipakai dashboard saat API tidak terjangkau)
    status, body = get(base, "/data/dashboard_aggregates.json")
    steps.append(Step("snapshot agregat statis", status == 200 and len(body) > 100_000,
                      f"HTTP {status}, {len(body)} byte"))

    # 4. API Prediksi
    status, body = get_retry(base, "/api-predict/health")
    try:
        payload = json.loads(body)
        ok = status == 200 and payload.get("status") == "ok"
        detail = f"HTTP {status}, status={payload.get('status')}, model h1/h2/h4 = " \
                 f"{payload.get('models_loaded')}, kota={payload.get('valid_cities_count')}"
    except json.JSONDecodeError:
        ok, detail = False, f"HTTP {status}, body bukan JSON"
    steps.append(Step("Prediction API health", ok, detail))

    for route in ("/api-predict/forecast/model-info", "/api-predict/forecast/monitoring",
                  "/api-predict/forecast/retraining-cycles"):
        status, body = get(base, route)
        steps.append(Step(f"Prediction API {route}", status == 200, f"HTTP {status}"))

    # 5. Prediksi nyata - 3 kota x 3 horizon (contoh di slide demo)
    # 6472 = Kota Samarinda, 1671 = Kota Palembang (kode BPS, bukan urutan tabel)
    demo_cities = (("3273", "Bandung", (1, 2, 4)), ("6472", "Samarinda", (1, 2, 4)),
                   ("1671", "Palembang", (1,)), ("7371", "Makassar", (1,)))
    for code, name, horizons in demo_cities:
        for horizon in horizons:
            status, body = post(base, "/api-predict/forecast/predict",
                                {"geography_code": code, "building_type": "TOTAL",
                                 "horizon": horizon})
            try:
                payload = json.loads(body)
                value = payload.get("forecast_index")
                period = payload.get("forecast_period")
                ok = status == 200 and isinstance(value, (int, float))
                detail = f"HTTP {status}, {name} h={horizon}: {value} ({period})"
            except json.JSONDecodeError:
                ok, detail = False, f"HTTP {status}"
            steps.append(Step(f"prediksi {name} h={horizon}", ok, detail))

    # 6. Badge "Live" di dashboard: API Gold dan API prediksi harus hidup
    gold_ok = get_retry(base, "/api-gold/health")[0] == 200
    predict_ok = get_retry(base, "/api-predict/health")[0] == 200
    steps.append(Step("badge Live (Gold + ML API hidup)",
                      gold_ok and predict_ok,
                      f"gold={gold_ok}, predict={predict_ok}"))

    failed = [s for s in steps if not s.ok]
    print(f"rehearsal {datetime.now(timezone.utc).isoformat(timespec='seconds')} -> {base}")
    for step in steps:
        print(f"  [{'PASS' if step.ok else 'FAIL'}] {step.name}: {step.detail}")
    print(f"\n{len(steps) - len(failed)}/{len(steps)} PASS")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
