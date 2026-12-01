"""Uji Integrasi End-to-End Tahap 5: Gold API (:8080) <-> Vite Proxy (:5173) <-> Frontend.

Menjalankan:
1. `scripts/gold_api.py --serve --port 8080`
2. `npm run dev -- --host 127.0.0.1 --port 5173` di `frontend/`
3. Memverifikasi:
   - HTML frontend & `/data/dashboard_aggregates.json` ter-serve dengan HTTP 200.
   - Proxy `/api-gold/*` meneruskan request ke Gold API tanpa error CORS.
   - Konsistensi angka antara Live Gold API vs `analysis/indicators_tahap_3.json`
     (Bandung 2026Q3 TOTAL = 111.28, Samarinda memiliki anomaly_flag, Supply Jabar live).
4. Mematikan kedua proses secara bersih.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def wait_for_url(url: string_or_str, timeout_s: float = 20.0) -> bool:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(0.5)
    return False


string_or_str = str


def fetch_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=10) as r:
        assert r.status == 200, f"Expected 200 for {url}, got {r.status}"
        return json.loads(r.read().decode("utf-8"))


def main() -> int:
    gold_proc = subprocess.Popen(
        [sys.executable, "scripts/gold_api.py", "--serve", "--port", "8080"],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    vite_proc = subprocess.Popen(
        ["npm.cmd", "run", "dev", "--", "--host", "127.0.0.1", "--port", "5173"],
        cwd=str(ROOT / "frontend"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        assert wait_for_url("http://127.0.0.1:8080/health", 15), "Gold API gagal start di :8080"
        assert wait_for_url("http://127.0.0.1:5173/", 20), "Vite Dev Server gagal start di :5173"
        print("[OK] Gold API (:8080) dan Vite Dev Server (:5173) aktif")

        # 1. Verify frontend HTML
        with urllib.request.urlopen("http://127.0.0.1:5173/", timeout=5) as r:
            html = r.read().decode("utf-8")
            assert "IHMI" in html and r.status == 200
            print("[OK] GET http://127.0.0.1:5173/ (HTML SPA loaded)")

        # 2. Verify static aggregates bundle
        agg = fetch_json("http://127.0.0.1:5173/data/dashboard_aggregates.json")
        assert len(agg["supply"]["by_province"]) == 38
        print("[OK] GET /data/dashboard_aggregates.json (38 provinsi supply terverifikasi)")

        # 3. Verify Vite proxy -> Gold API /health
        h = fetch_json("http://127.0.0.1:5173/api-gold/health")
        assert h["status"] == "ok"
        print(f"[OK] GET /api-gold/health via Vite proxy -> {h['service']} ({len(h['tables'])} tabel)")

        # 4. Verify live price-index consistency vs Stage 3 indicators
        ind = json.loads((ROOT / "analysis" / "outputs" / "indicators_tahap_3.json").read_text(encoding="utf-8"))
        bdg_expected = next(
            c["index_2026Q3_total"]
            for c in ind["market_intelligence"]["city_indicators_2026Q3"]
            if c["area"] == "BANDUNG"
        )
        pi = fetch_json(
            "http://127.0.0.1:5173/api-gold/price-index?area=BANDUNG&building_type=TOTAL&vintage=2026Q3&limit=50"
        )
        bdg_live = next(r["index_value"] for r in pi["rows"] if r["period"] == "2026Q3")
        assert round(bdg_live, 2) == round(bdg_expected, 2), f"{bdg_live} != {bdg_expected}"
        print(
            f"[OK] Konsistensi angka Live API vs EDA/Tahap 3: BANDUNG 2026Q3 TOTAL = {bdg_live} (match 100%)"
        )

        # 5. Verify Samarinda anomaly flag through proxy
        smr = fetch_json(
            "http://127.0.0.1:5173/api-gold/price-growth?area=SAMARINDA&building_type=TOTAL&vintage=2026Q3&growth_type=yoy&limit=50"
        )
        anoms = [r for r in smr["rows"] if r["anomaly_flag"] != "none"]
        assert len(anoms) == 1 and anoms[0]["period"] == "2023Q2"
        print(f"[OK] Deteksi anomali SAMARINDA via proxy: {anoms[0]['period']} ({anoms[0]['anomaly_flag']})")

        # 6. Verify live supply drilldown via proxy
        sup = fetch_json("http://127.0.0.1:5173/api-gold/supply?province_code=32&limit=5")
        assert sup["count"] == 5005 and len(sup["rows"]) == 5
        print(f"[OK] GET /api-gold/supply?province_code=32 -> count={sup['count']} (Jawa Barat)")

        # 7. Verify Kep. Riau live mitigation (province_code=14 filtered to regency 21xx)
        kr = fetch_json("http://127.0.0.1:5173/api-gold/supply?province_code=14&limit=2500")
        kr_rows = [r for r in kr["rows"] if str(r.get("regency_code", "")).startswith("21")]
        assert len(kr_rows) == 461, f"Expected 461 Kep. Riau rows, got {len(kr_rows)}"
        print(f"[OK] Mitigasi live Kep. Riau via proxy: {len(kr_rows)} proyek (match dim_geo)")

        print("\n=== SELURUH UJI INTEGRASI END-TO-END TAHAP 5: 7/7 PASS ===")
        return 0
    finally:
        for proc in (vite_proc, gold_proc):
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    sys.exit(main())
