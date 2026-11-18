"""Read-only assessment of the Silver defects found during the Gold design audit.

Produces data/audit/silver_remediation/before_state.json with the exact
"before" metrics for every affected table.  Writes nothing to raw/silver.

Run: python3 scripts/assess_silver_before.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pyspark.sql.functions as F
from _silver_lib import AUDIT, SILVER, spark_session

OUT_DIR = AUDIT / "silver_remediation"
CAL_RE = "java.util.GregorianCalendar"

TAPERA_TABLES = [
    "bp_tapera/fact_supply_event",
    "bp_tapera/fact_supply_project_latest",
    "bp_tapera/fact_supply_province_latest_state",
    "bp_tapera/fact_supply_regency_latest_state",
    "bp_tapera/fact_supply_developer_latest_state",
    "bp_tapera/fact_supply_province_monthly_events",
    "bp_tapera/fact_supply_type_monthly_events",
]


def load(spark, rel: str):
    return spark.read.format("delta").load(str(SILVER / rel))


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    spark = spark_session("assess-silver-before")
    out: dict = {}
    try:
        # ---------------------------------------------------------- Tapera dates
        tap = {}
        for rel in TAPERA_TABLES:
            df = load(spark, rel)
            cols = df.columns
            rec = {"rows": df.count(), "columns": cols}
            for c in ("bulan", "state_as_of"):
                if c in cols:
                    rec[f"{c}_calendar_rows"] = df.filter(F.col(c).like(f"%{CAL_RE}%")).count()
                    rec[f"{c}_null_rows"] = df.filter(F.col(c).isNull()).count()
                    rec[f"{c}_sample"] = (
                        df.filter(F.col(c).isNotNull()).select(c).distinct().limit(2).collect()
                    )
                    rec[f"{c}_sample"] = [r[0] for r in rec[f"{c}_sample"]]
            if "state_year" in cols:
                rec["state_year_null_rows"] = df.filter(F.col("state_year").isNull()).count()
            tap[rel] = rec
        out["tapera"] = tap

        # event_id recovery check (source of truth for the month)
        ev = load(spark, "bp_tapera/fact_supply_event")
        rec_ym = F.regexp_extract(F.col("event_id"), r"\|(\d{4}-\d{2})\|", 1)
        out["tapera_event_id_recovery"] = {
            "rows": ev.count(),
            "event_id_ym_extracted_non_null": ev.filter(rec_ym != "").count(),
            "distinct_event_id": ev.select("event_id").distinct().count(),
            "distinct_event_id_plus_ym": ev.select("event_id", rec_ym).distinct().count(),
        }

        # ------------------------------------------------------------ BPS geography
        bps = {}
        for rel in [
            "bps/fact_socioeconomic",
            "bps/fact_housing_condition",
            "bps/fact_housing_backlog",
        ]:
            df = load(spark, rel)
            rec = {"rows": df.count()}
            if "geography_level" in df.columns:
                rec["geography_level_distribution"] = {
                    r["geography_level"]: r["n"]
                    for r in df.groupBy("geography_level").agg(F.count(F.lit(1)).alias("n")).collect()
                }
            if "geography_code" in df.columns:
                rec["geography_code_null_rows"] = df.filter(F.col("geography_code").isNull()).count()
                rec["geography_code_non_null_rows"] = df.filter(F.col("geography_code").isNotNull()).count()
            if "geography_match_status" in df.columns:
                rec["geography_match_status_distribution"] = {
                    r["geography_match_status"]: r["n"]
                    for r in df.groupBy("geography_match_status").agg(F.count(F.lit(1)).alias("n")).collect()
                }
            # conflicting duplicates on the business key
            key = [c for c in ("geography_code", "indicator_code", "backlog_type", "observation_year")
                   if c in df.columns]
            if key and "value_pct" in df.columns:
                grp = df.groupBy(*key).agg(
                    F.countDistinct("value_pct").alias("n_distinct"),
                    F.count(F.lit(1)).alias("n_rows"),
                )
                rec["conflict_groups_on_key"] = grp.filter(F.col("n_distinct") > 1).count()
                rec["duplicate_row_groups_on_key"] = grp.filter(F.col("n_rows") > 1).count()
            bps[rel] = rec
        out["bps"] = bps

        # -------------------------------------------------------------- BI growth
        gr = load(spark, "bank_indonesia/fact_price_growth")
        idx = load(spark, "bank_indonesia/fact_price_index")
        areas = {r["area"]: r["n"] for r in gr.groupBy("area").agg(F.count(F.lit(1)).alias("n")).collect()}
        frag = {a: n for a, n in areas.items() if a in {"(TERMASUK JABODEBEK", "DAN BANTEN)", "GABUNGAN 16 KOTA"}}
        out["bi_growth"] = {
            "rows": gr.count(),
            "area_row_counts": areas,
            "fragment_areas": frag,
            "fragment_rows_total": sum(frag.values()),
            "areas_count": len(areas),
        }
        iareas = {r["area"]: r["n"] for r in idx.groupBy("area").agg(F.count(F.lit(1)).alias("n")).collect()}
        out["bi_index"] = {
            "rows": idx.count(),
            "area_row_counts": iareas,
            "gabungan_18_rows": iareas.get("GABUNGAN 18 KOTA", 0),
            "nasional_rows": iareas.get("NASIONAL", 0),
        }
        if "geography_code" in idx.columns:
            out["bi_index"]["gabungan_18_geography_codes"] = [
                r["geography_code"]
                for r in idx.filter(F.col("area") == "GABUNGAN 18 KOTA")
                        .select("geography_code").distinct().collect()
            ]
            out["bi_index"]["nasional_geography_codes"] = [
                r["geography_code"]
                for r in idx.filter(F.col("area") == "NASIONAL")
                        .select("geography_code").distinct().collect()
            ]
    finally:
        spark.stop()

    (OUT_DIR / "before_state.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False)[:6000])
    print(f"\nwritten: {OUT_DIR / 'before_state.json'}")


if __name__ == "__main__":
    main()
