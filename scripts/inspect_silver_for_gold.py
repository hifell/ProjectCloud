"""Read-only inspection of the actual Silver Delta tables.

Purpose: verify real schemas, dtypes, row counts, sample values and key
relationships before designing the Gold layer. Writes nothing to data/raw or
data/silver; only a JSON report under data/audit/gold_design/.

Usage: python3 scripts/inspect_silver_for_gold.py [outdir]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pyspark.sql.functions as F  # noqa: E402

from _silver_lib import ROOT, SILVER, spark_session  # noqa: E402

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


def main() -> None:
    outdir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "audit" / "gold_design"
    outdir.mkdir(parents=True, exist_ok=True)
    spark = spark_session("InspectSilverForGold")
    spark.sparkContext.setLogLevel("ERROR")

    report: dict = {}
    for rel in TABLES:
        df = spark.read.format("delta").load(str(SILVER / rel))
        cols = df.schema.fields
        n = df.count()
        entry = {
            "table": rel,
            "row_count": n,
            "columns": [
                {"name": f.name, "type": f.dataType.simpleString(), "nullable": f.nullable}
                for f in cols
            ],
        }

        profile = {}
        for c in entry["columns"]:
            nm = c["name"]
            agg = df.agg(
                F.countDistinct(F.col(nm)).alias("d"),
                F.count(F.col(nm)).alias("nn"),
            ).first()
            profile[nm] = {"distinct": agg["d"], "non_null": agg["nn"], "nulls": n - agg["nn"]}
        entry["profile"] = profile

        cat = {}
        for c in entry["columns"]:
            nm = c["name"]
            d = profile[nm]["distinct"]
            if d is not None and 1 < d <= 30:
                vals = df.groupBy(nm).count().orderBy(F.desc("count")).limit(30).collect()
                cat[nm] = [(v[0], v[1]) for v in vals]
        entry["categorical"] = cat

        entry["sample"] = [r.asDict(recursive=True) for r in df.limit(3).collect()]
        report[rel] = entry
        print(f"[OK] {rel}: {n} rows, {len(cols)} cols", flush=True)

    out = outdir / "silver_actual_inspection.json"
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, default=str)
    print(f"written: {out}")
    spark.stop()


if __name__ == "__main__":
    main()
