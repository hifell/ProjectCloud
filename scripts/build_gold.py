"""Build tabel Gold (Silver v3 -> Gold Parquet).

Jalankan:
    python3 scripts/build_gold.py --all          # semua tahap
    python3 scripts/build_gold.py --tables dim_geo dim_period
    python3 scripts/build_gold.py --stage dimensions|price|supply|exceptions

Perilaku:
  * Silver hanya dibaca. Tidak ada write ke data/silver atau data/raw.
  * Output hanya ke data/gold/parquet/ + data/audit/gold/.
  * Idempoten: build kedua menghasilkan file Parquet byte identik.
  * Fingerprint tiap tabel ditulis ke data/audit/gold/gold_build_audit.json;
    fingerprint gabungan ditulis tahap `finger` (scripts/run_gold_pipeline.py).

Exit code: 0 sukses, 1 gagal (error build), 2 usage salah.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _gold_build import (  # noqa: E402
    build_backlog,
    build_condition,
    build_dim_geo,
    build_dim_period,
    build_dim_wilayah_successor,
    build_geography_exceptions,
    build_price_growth,
    build_price_index,
    build_socioeconomic,
    build_supply_project_latest,
    read_silver,
)
from _gold_lib import (  # noqa: E402
    AUDIT_GOLD,
    PARQUET,
    fingerprint_table,
    json_dump,
    log,
    now_utc,
    write_parquet,
)

# (nama tabel, fungsi builder, kolom pengurutan, tahap)
TABLES = [
    ("dim_geo", build_dim_geo, ["geography_level", "geography_code", "geography_name"], "dimensions"),
    ("dim_wilayah_successor", build_dim_wilayah_successor, ["successor_key"], "dimensions"),
    ("dim_period", build_dim_period, ["period_type", "period_index"], "dimensions"),
    ("gold_price_index", build_price_index, ["price_index_key"], "price"),
    ("gold_price_growth", build_price_growth, ["price_growth_key"], "price"),
    ("gold_housing_backlog", build_backlog, ["backlog_key"], "bps"),
    ("gold_housing_condition", build_condition, ["condition_key"], "bps"),
    ("gold_socioeconomic", build_socioeconomic, ["socioeconomic_key"], "bps"),
    ("gold_supply_project_latest", build_supply_project_latest, ["supply_project_latest_key"], "supply"),
]

STAGE_TABLES = {
    "dimensions": ["dim_geo", "dim_wilayah_successor", "dim_period"],
    "price": ["gold_price_index", "gold_price_growth"],
    "bps": ["gold_housing_backlog", "gold_housing_condition", "gold_socioeconomic"],
    "supply": ["gold_supply_project_latest"],
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true", help="build semua tabel")
    ap.add_argument("--tables", nargs="+", help="daftar nama tabel")
    ap.add_argument("--stage", choices=sorted(STAGE_TABLES), help="build per tahap")
    args = ap.parse_args()

    if not (args.all or args.tables or args.stage):
        ap.error("salah satu dari --all, --tables, --stage wajib")

    if args.stage:
        wanted = STAGE_TABLES[args.stage]
    elif args.tables:
        wanted = args.tables
    else:
        wanted = [t[0] for t in TABLES]
    unknown = [t for t in wanted if t not in [x[0] for x in TABLES]]
    if unknown:
        print(f"ERROR: tabel tidak dikenal: {unknown}")
        return 2

    from _silver_lib import spark_session

    log(f"build Gold mulai: tabel={wanted}")
    started = time.time()
    spark = spark_session("build-gold")
    audit = {"generated_at_utc": now_utc(), "tables": {}, "stage": args.stage or "custom"}
    try:
        silver = read_silver(spark)
        log(f"Silver dibaca: {len(silver)} tabel (read-only)")
        built: dict[str, object] = {}

        geo = None
        for name, fn, sort_by, stage in TABLES:
            if name not in wanted:
                continue
            t0 = time.time()
            if name == "dim_geo":
                df = fn(silver)
                geo = df
            elif name in ("dim_wilayah_successor", "dim_period"):
                df = fn(silver)
            else:
                if geo is None:
                    geo = build_dim_geo(silver)
                df = fn(silver, geo)
            path = write_parquet(df, name, sort_by)
            fp = fingerprint_table(path)
            fp["build_seconds"] = round(time.time() - t0, 2)
            audit["tables"][name] = fp
            built[name] = df
            log(f"  {name}: {fp['rows']} baris, {len(fp['columns'])} kolom, {fp['build_seconds']}s")

        if args.all:
            exc = build_geography_exceptions(built)
            path = write_parquet(exc, "gold_geography_exceptions", ["source_table", "exception_type"])
            fp = fingerprint_table(path)
            audit["tables"]["gold_geography_exceptions"] = fp
            log(f"  gold_geography_exceptions: {fp['rows']} baris")
    except Exception as exc:  # noqa: BLE001
        log(f"build Gold GAGAL: {type(exc).__name__}: {exc}", "ERROR")
        raise
    finally:
        spark.stop()

    audit["duration_seconds"] = round(time.time() - started, 2)
    AUDIT_GOLD.mkdir(parents=True, exist_ok=True)
    json_dump(audit, AUDIT_GOLD / "gold_build_audit.json")

    # Fingerprint gabungan ditulis tahap `finger` milik pipeline (satu pemilik
    # file), supaya perbandingan idempotensi tidak tertimpa build.
    log(f"build Gold selesai dalam {audit['duration_seconds']}s -> {PARQUET}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
