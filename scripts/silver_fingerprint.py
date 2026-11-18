"""Fingerprint tabel Silver: jumlah baris + hash isi (kolom non-waktu).

Dipakai untuk membuktikan tabel non-backlog TIDAK berubah saat remediasi backlog.
Kolom `retrieved_at_utc` dan kolom bertipe metadata waktu dikecualikan dari hash.

Run: python3 scripts/silver_fingerprint.py <output.json>
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _silver_lib import SILVER, now_utc  # noqa: E402

TABLES = [
    "bank_indonesia/fact_price_index",
    "bank_indonesia/fact_price_growth",
    "bps/fact_housing_backlog",
    "bps/fact_housing_condition",
    "bps/fact_socioeconomic",
    "bp_tapera/fact_supply_event",
    "bp_tapera/fact_supply_project_latest",
    "bp_tapera/fact_supply_province_latest_state",
    "bp_tapera/fact_supply_regency_latest_state",
    "bp_tapera/fact_supply_developer_latest_state",
    "bp_tapera/fact_supply_province_monthly_events",
    "bp_tapera/fact_supply_type_monthly_events",
    "dimensions/dim_province",
    "dimensions/dim_regency",
    "dimensions/dim_district",
    "dimensions/dim_geography",
    "dimensions/dim_period",
    "dimensions/dim_property_type",
]

TIME_COLS = {"retrieved_at_utc"}


def fingerprint(spark, rel: str) -> dict:
    df = spark.read.format("delta").load(str(SILVER / rel))
    cols = [c for c in df.columns if c not in TIME_COLS]
    data = df.select(*cols).orderBy(*cols[: min(6, len(cols))]).toPandas()
    h = hashlib.sha256()
    h.update(pd_csv_bytes(data))
    return {
        "rows": int(len(data)),
        "columns": cols,
        "content_sha256": h.hexdigest(),
    }


def pd_csv_bytes(data) -> bytes:
    return data.to_csv(index=False).encode("utf-8")


def main() -> None:
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/audit/silver_fingerprint.json")
    from _silver_lib import spark_session

    spark = spark_session("silver-fingerprint")
    result = {"generated_at_utc": now_utc(), "tables": {}}
    try:
        for rel in TABLES:
            result["tables"][rel] = fingerprint(spark, rel)
            print(f"{rel}: {result['tables'][rel]['rows']} baris")
    finally:
        spark.stop()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"\ntulis {out_path}")


if __name__ == "__main__":
    main()
