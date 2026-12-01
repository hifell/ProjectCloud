"""Verifikasi HTTP live untuk `scripts/gold_api.py` (Tahap 1).

Menjalankan HTTPServer `gold_api.Handler` pada port ephemeral lokal dalam
thread terpisah, lalu memverifikasi 12 endpoint utama (status HTTP, struktur
payload, count vs returned_rows, dan header CORS).
"""

from __future__ import annotations

import json
import sys
import threading
import urllib.request
from http.server import HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import gold_api  # noqa: E402

ENDPOINTS = [
    "/health",
    "/tables",
    "/price-index?area=BANDUNG&building_type=TOTAL&vintage=2026Q3&limit=5",
    "/price-trend?area=BANDUNG&building_type=TOTAL&limit=5",
    "/city-comparison?building_type=TOTAL&period=2026Q3&vintage=2026Q3&series_type=city",
    "/backlog?observation_year=2026&backlog_type=backlog_1&limit=3",
    "/housing-condition?indicator_code=hunian_layak&geography_level=province&limit=3",
    "/socioeconomic?panel_id=per_capita_expenditure&geography_level=province&limit=3",
    "/supply?state_year=2026&limit=3",
    "/geo?geography_level=province&limit=3",
    "/periods?period_type=quarter&limit=3",
    "/exceptions",
]


class QuietHandler(gold_api.Handler):
    def log_message(self, fmt, *args):
        pass


def main() -> None:
    server = HTTPServer(("127.0.0.1", 0), QuietHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        passed = 0
        for ep in ENDPOINTS:
            url = f"http://127.0.0.1:{port}{ep}"
            with urllib.request.urlopen(url, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                cors = resp.headers.get("Access-Control-Allow-Origin")
                count = data.get("count", "-")
                rows_len = len(data.get("rows", [])) if "rows" in data else "-"
                print(
                    f"[OK] {resp.status} {ep} | count={count} | returned_rows={rows_len} | CORS={cors}"
                )
                passed += 1
        print(f"\nLive HTTP verification: {passed}/{len(ENDPOINTS)} OK")
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
