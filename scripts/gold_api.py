"""API data lokal untuk layer Gold (stdlib, tanpa dependensi cloud).

Inti API adalah fungsi `route(method, path, params)` yang mengembalikan
(status_code, payload_dict). HTTP server di bawah cuma pembungkus; pemetaan
yang sama bisa dipakai ulang di Azure Functions (tiap rute = satu function)
tanpa mengubah frontend.

Jalankan:
    python3 scripts/gold_api.py --serve --port 8080
    python3 scripts/gold_api.py --selftest

Data dibaca dari data/gold/parquet/*.parquet (read-only, tidak menulis apa pun).
"""

from __future__ import annotations

import argparse
import json
import sys
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _gold_lib import PARQUET  # noqa: E402

TABLES = {
    "dim_period": "Dimensi periode terunified (quarter/month/annual).",
    "dim_geo": "Dimensi geografi konform (level, kode, status, kelayakan join).",
    "dim_wilayah_successor": "Metadata perubahan nama wilayah (bukan tabel join).",
    "gold_price_index": "Indeks harga properti primer BI (IHPR Primer) per area/tipe/triwulan/vintage.",
    "gold_price_growth": "Pertumbuhan indeks SHPR (qoq/yoy) dengan flag anomali.",
    "gold_housing_backlog": "Backlog perumahan (Backlog 1 & 2) per wilayah dan tahun.",
    "gold_housing_condition": "Indikator kondisi perumahan per wilayah, indikator, dan tahun.",
    "gold_socioeconomic": "Konteks daya beli dan kepemilikan per wilayah dan tahun.",
    "gold_supply_project_latest": "Status terakhir tercatat per proyek Tapera (bukan stok).",
    "gold_geography_exceptions": "Karantina baris gagal dipetakan / karakter khusus.",
}


# Tabel yang didistribusikan lewat jalur terpisah (lihat
# docs/data_distribution_policy.md). Tidak ikut di-commit, jadi boleh absen.
EXTERNAL_TABLES = {"gold_price_index", "gold_price_growth"}


@lru_cache(maxsize=None)
def load(table: str):
    import pandas as pd

    path = PARQUET / f"{table}.parquet"
    if not path.exists():
        raise FileNotFoundError(f"tabel tidak tersedia: {table}")
    return pd.read_parquet(path)


def _jsonable(obj):
    if isinstance(obj, dict):
        return {k: _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_jsonable(v) for v in obj]
    if hasattr(obj, "item"):
        try:
            return obj.item()
        except Exception:  # noqa: BLE001
            pass
    if hasattr(obj, "isoformat"):
        return obj.isoformat()
    return obj


def _records(df, limit: int) -> list:
    if df.empty:
        return []
    out = df.head(limit).to_dict(orient="records")
    return _jsonable(out)


def _filter(df, params: dict, columns: list[str]):
    for col in columns:
        val = params.get(col)
        if val is None or val == "":
            continue
        if isinstance(df[col].dtype, type(df[col].dtype)) and str(df[col].dtype).startswith("Int"):
            df = df[df[col] == int(val)]
        else:
            df = df[df[col].astype(str) == str(val)]
    return df


def _limit(params: dict, default: int = 500, maximum: int = 5000) -> int:
    try:
        v = int(params.get("limit", default))
    except (TypeError, ValueError):
        v = default
    return max(1, min(v, maximum))


def route(method: str, path: str, params: dict | None = None) -> tuple[int, dict]:
    """Inti API: (status_code, payload)."""
    try:
        return _dispatch(method, path, params)
    except FileNotFoundError as exc:
        table = str(exc).split(":")[-1].strip()
        return 503, {
            "error": "table_not_available_in_repo",
            "table": table,
            "hint": ("Tabel ini didistribusikan lewat jalur terpisah. "
                     "Lihat docs/data_distribution_policy.md."),
        }


def _dispatch(method: str, path: str, params: dict | None = None) -> tuple[int, dict]:
    """Implementasi rute (lihat route untuk penanganan error)."""
    params = params or {}
    if method != "GET":
        return 405, {"error": "method_not_allowed"}
    path = path.rstrip("/") or "/"

    if path in ("/", "/health"):
        return 200, {"status": "ok", "service": "gold-api-local", "tables": sorted(TABLES)}

    if path == "/tables":
        out = []
        for name, desc in sorted(TABLES.items()):
            p = PARQUET / f"{name}.parquet"
            entry = {"table": name, "description": desc, "exists": p.exists()}
            if p.exists():
                import pandas as pd
                df = pd.read_parquet(p)
                entry["rows"] = int(len(df))
                entry["columns"] = list(df.columns)
            out.append(entry)
        return 200, {"tables": out}

    if path == "/price-index":
        df = load("gold_price_index")
        df = _filter(df, params, ["area", "building_type", "period", "vintage", "series_type"])
        return 200, {"count": int(len(df)), "rows": _records(df, _limit(params))}

    if path == "/price-growth":
        df = load("gold_price_growth")
        df = _filter(df, params, ["area", "building_type", "period", "vintage",
                                  "growth_type", "anomaly_flag"])
        return 200, {"count": int(len(df)), "rows": _records(df, _limit(params))}

    if path == "/price-trend":
        # histori indeks + pertumbuhan satu area
        area = params.get("area")
        bt = params.get("building_type", "TOTAL")
        vintage = params.get("vintage")
        if not area:
            return 400, {"error": "parameter area wajib"}
        filter_params = {"area": area, "building_type": bt}
        filter_cols = ["area", "building_type"]
        if vintage:
            filter_params["vintage"] = vintage
            filter_cols.append("vintage")
        idx = _filter(load("gold_price_index"), filter_params, filter_cols)
        gro = _filter(load("gold_price_growth"), filter_params, filter_cols)
        return 200, {
            "area": area,
            "building_type": bt,
            "vintage": vintage,
            "index": _records(idx, _limit(params)),
            "growth": _records(gro, _limit(params)),
        }

    if path == "/city-comparison":
        df = load("gold_price_index")
        df = _filter(df, params, ["building_type", "period", "vintage", "series_type"])
        return 200, {"count": int(len(df)), "rows": _records(df, _limit(params))}

    if path == "/backlog":
        df = load("gold_housing_backlog")
        df = _filter(df, params, ["geography_level", "geography_code", "backlog_type",
                                  "observation_year"])
        return 200, {"count": int(len(df)), "rows": _records(df, _limit(params))}

    if path == "/housing-condition":
        df = load("gold_housing_condition")
        df = _filter(df, params, ["geography_level", "geography_code", "indicator_code",
                                  "observation_year"])
        return 200, {"count": int(len(df)), "rows": _records(df, _limit(params))}

    if path == "/socioeconomic":
        df = load("gold_socioeconomic")
        df = _filter(df, params, ["geography_level", "geography_code", "indicator_code",
                                  "indicator_subcategory", "observation_year", "panel_id"])
        return 200, {"count": int(len(df)), "rows": _records(df, _limit(params))}

    if path == "/supply":
        df = load("gold_supply_project_latest")
        df = _filter(df, params, ["province_code", "regency_code", "tipe_rumah",
                                  "state_year", "pengembang"])
        return 200, {
            "count": int(len(df)),
            "note": "Status terakhir yang tercatat per proyek - BUKAN stok; jangan dijumlahkan "
                    "menjadi persediaan rumah.",
            "rows": _records(df, _limit(params)),
        }

    if path == "/geo":
        df = load("dim_geo")
        df = _filter(df, params, ["geography_code", "geography_level"])
        return 200, {"count": int(len(df)), "rows": _records(df, _limit(params))}

    if path == "/periods":
        df = load("dim_period")
        df = _filter(df, params, ["period_type"])
        return 200, {"count": int(len(df)), "rows": _records(df, _limit(params))}

    if path == "/exceptions":
        df = load("gold_geography_exceptions")
        df = _filter(df, params, ["source_table", "exception_type"])
        return 200, {"count": int(len(df)), "rows": _records(df, _limit(params))}

    return 404, {"error": "not_found", "path": path}


class Handler(BaseHTTPRequestHandler):
    server_version = "GoldLocalAPI/1.0"

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        params = {k: v[0] for k, v in parse_qs(parsed.query).items()}
        try:
            status, payload = route("GET", parsed.path, params)
        except FileNotFoundError as exc:
            status, payload = 503, {"error": str(exc)}
        except Exception as exc:  # noqa: BLE001
            status, payload = 500, {"error": f"{type(exc).__name__}: {exc}"}
        body = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):  # noqa: A003
        print(f"{self.address_string()} - {fmt % args}")


def selftest() -> int:
    cases = [
        ("/", {}),
        ("/tables", {}),
        ("/price-index", {"area": "BANDUNG"}),
        ("/price-growth", {"growth_type": "yoy"}),
        ("/price-trend", {"area": "BANDUNG"}),
        ("/city-comparison", {"building_type": "TOTAL", "period": "2026Q3"}),
        ("/backlog", {"observation_year": "2026"}),
        ("/housing-condition", {"indicator_code": "hunian_layak"}),
        ("/socioeconomic", {"panel_id": "ownership_share"}),
        ("/supply", {"state_year": "2026"}),
        ("/geo", {"geography_level": "regency"}),
        ("/periods", {"period_type": "quarter"}),
        ("/exceptions", {}),
        ("/tidak-ada", {}),
    ]
    missing_required = [
        name for name in sorted(set(TABLES) - EXTERNAL_TABLES)
        if not (PARQUET / f"{name}.parquet").exists()
    ]
    failed = 0
    for path, params in cases:
        status, payload = route("GET", path, params)
        external_absent = status == 503 and isinstance(payload, dict) \
            and payload.get("table") in EXTERNAL_TABLES
        ok = (200 <= status < 300) or path == "/tidak-ada" or external_absent
        failed += 0 if ok else 1
        n = payload.get("count", "-") if isinstance(payload, dict) else "-"
        note = " (tabel eksternal absen - jalur terpisah)" if external_absent else ""
        print(f"[{'OK' if ok else 'FAIL'}] {status} {path} count={n}{note}")
    if missing_required:
        failed += 1
        print(f"[FAIL] tabel wajib hilang dari repo: {missing_required}")
    print(f"\nselftest: {len(cases) - failed}/{len(cases)} OK")
    return 1 if failed else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--serve", action="store_true")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()

    if args.selftest:
        return selftest()
    if args.serve:
        srv = HTTPServer(("127.0.0.1", args.port), Handler)
        print(f"Gold API lokal siap di http://127.0.0.1:{args.port} (Ctrl-C untuk berhenti)")
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            print("\nstop")
        return 0
    ap.error("pilih --serve atau --selftest")
    return 2


if __name__ == "__main__":
    sys.exit(main())
