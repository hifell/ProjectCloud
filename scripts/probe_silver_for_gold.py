"""Deep read-only probes on Silver tables for Gold design.

Checks composite grains, coverage arithmetic, base-year/vintage semantics and
join cardinalities. Writes nothing to data/raw or data/silver.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pyspark.sql.functions as F  # noqa: E402

from _silver_lib import ROOT, SILVER, spark_session  # noqa: E402


def load(spark, rel):
    return spark.read.format("delta").load(str(SILVER / rel))


def out(section, payload):
    print(f"\n########## {section}", flush=True)
    print(json.dumps(payload, indent=2, default=str), flush=True)


def main() -> None:
    spark = spark_session("ProbeSilverForGold")
    spark.sparkContext.setLogLevel("ERROR")
    res = {}

    # ---------- BI price index ----------
    pi = load(spark, "bank_indonesia/fact_price_index")
    out("bi_index_meta", {
        "base_year_values": [r[0] for r in pi.groupBy("base_year").count().collect()],
        "index_type_values": [r[0] for r in pi.groupBy("index_type").count().collect()],
        "market_segment_values": [r[0] for r in pi.groupBy("market_segment").count().collect()],
        "source_institution": [r[0] for r in pi.groupBy("source_institution").count().collect()],
        "source_dataset": [r[0] for r in pi.groupBy("source_dataset").count().collect()],
    })
    out("bi_index_grain_dup", {
        "dup_on_level_area_btype_period_vintage": pi.groupBy(
            "level", "area", "building_type", "period", "vintage").count().filter(F.col("count") > 1).count(),
        "dup_on_area_btype_period_vintage": pi.groupBy(
            "area", "building_type", "period", "vintage").count().filter(F.col("count") > 1).count(),
        "rows": pi.count(),
    })
    out("bi_index_area_level_vintage", [
        row.asDict() for row in pi.groupBy("level", "area", "vintage").agg(
            F.countDistinct("period").alias("n_periods"),
            F.min("period").alias("min_p"), F.max("period").alias("max_p"),
            F.countDistinct("geography_code").alias("n_codes"),
            F.first("geography_code").alias("geo_code"),
            F.first("geography_match_status").alias("match_status"),
            F.first("matched_official_name").alias("off_name"),
        ).orderBy("level", "area", "vintage").collect()
    ])
    out("bi_index_periods_by_vintage", {
        v: sorted(r[0] for r in pi.filter(F.col("vintage") == v).select("period").distinct().collect())
        for v in ["2025Q3", "2026Q3"]
    })
    out("bi_index_base_year_by_vintage", [
        r.asDict() for r in pi.groupBy("vintage", "base_year", "index_type").count().collect()
    ])
    # Samarinda anomaly
    out("bi_samarinda", [
        r.asDict() for r in pi.filter(F.col("area") == "SAMARINDA").groupBy(
            "period", "vintage", "building_type", "index_value", "qc_flag", "qc_note"
        ).count().orderBy("period").collect()
    ])
    out("bi_qc_flag_by_vintage", [
        r.asDict() for r in pi.groupBy("vintage", "qc_flag").count().collect()
    ])

    # ---------- BI growth ----------
    pg = load(spark, "bank_indonesia/fact_price_growth")
    out("bi_growth_meta", {
        "base_year": [r[0] for r in pg.groupBy("base_year").count().collect()],
        "growth_type": [r[0] for r in pg.groupBy("growth_type").count().collect()],
        "dup_on_area_btype_period_vintage_growthtype": pg.groupBy(
            "area", "building_type", "period", "vintage", "growth_type").count().filter(F.col("count") > 1).count(),
        "rows": pg.count(),
    })
    out("bi_growth_area_codes", [
        r.asDict() for r in pg.groupBy("area", "vintage", "growth_type").agg(
            F.countDistinct("period").alias("n_periods"),
            F.first("geography_code").alias("geo_code"),
            F.first("geography_match_status").alias("match_status"),
            F.first("matched_official_name").alias("off_name"),
        ).orderBy("area", "vintage").collect()
    ])
    out("bi_growth_periods_by_vintage", {
        v: sorted(r[0] for r in pg.filter(F.col("vintage") == v).select("period").distinct().collect())
        for v in ["2025Q3", "2026Q3"]
    })

    # ---------- dim_period ----------
    dp = load(spark, "dimensions/dim_period")
    out("dim_period", [r.asDict() for r in dp.orderBy("period_index").collect()])

    # ---------- BPS backlog ----------
    bl = load(spark, "bps/fact_housing_backlog")
    out("backlog_shape", [
        r.asDict() for r in bl.groupBy("geography_level", "observation_year", "backlog_type").agg(
            F.count("*").alias("n"),
            F.countDistinct("geography_code").alias("n_code"),
            F.countDistinct("geography_name").alias("n_name"),
            F.countDistinct("source_table").alias("n_srctbl"),
            F.countDistinct("indicator_definition").alias("n_def"),
            F.countDistinct("unit_pct").alias("u_pct"),
            F.countDistinct("unit_households").alias("u_hh"),
            F.countDistinct("frequency").alias("freq"),
        ).collect()
    ])
    out("backlog_sample", [r.asDict() for r in bl.limit(4).collect()])
    out("backlog_units", {
        "unit_pct": [r[0] for r in bl.select("unit_pct").distinct().collect()],
        "unit_households": [r[0] for r in bl.select("unit_households").distinct().collect()],
        "indicator_definition": [r[0] for r in bl.select("indicator_definition").distinct().collect()],
        "frequency": [r[0] for r in bl.select("frequency").distinct().collect()],
        "source_publication": [r[0] for r in bl.select("source_publication").distinct().collect()],
    })
    out("backlog_unmatched", [
        r.asDict() for r in bl.filter(F.col("geography_match_status") == "unmatched")
        .select("geography_level", "geography_name", "observation_year", "backlog_type", "source_table")
        .collect()
    ])
    out("backlog_regency_coverage", {
        "regency_names_2025": bl.filter((F.col("geography_level") == "regency") & (F.col("observation_year") == 2025)).count(),
        "regency_names_2026": bl.filter((F.col("geography_level") == "regency") & (F.col("observation_year") == 2026)).count(),
        "distinct_regency_names": bl.filter(F.col("geography_level") == "regency").select("geography_name").distinct().count(),
        "distinct_regency_codes_matched": bl.filter((F.col("geography_level") == "regency") & F.col("geography_code").isNotNull()).select("geography_code").distinct().count(),
        "distinct_province_codes": bl.filter((F.col("geography_level") == "province") & F.col("geography_code").isNotNull()).select("geography_code").distinct().count(),
    })
    out("backlog_dup_grain", {
        "dup_level_code_year_type": bl.groupBy("geography_level", "geography_code", "observation_year", "backlog_type")
        .count().filter(F.col("count") > 1).count(),
        "dup_level_name_year_type": bl.groupBy("geography_level", "geography_name", "observation_year", "backlog_type")
        .count().filter(F.col("count") > 1).count(),
    })

    # ---------- BPS condition ----------
    hc = load(spark, "bps/fact_housing_condition")
    out("condition_shape", [
        r.asDict() for r in hc.groupBy("geography_level", "indicator_code", "observation_year", "geography_match_status").agg(
            F.count("*").alias("n"),
            F.countDistinct("geography_code").alias("n_code"),
            F.countDistinct("geography_name").alias("n_name"),
            F.countDistinct("source_table").alias("n_src"),
        ).orderBy("indicator_code", "observation_year").collect()
    ])
    out("condition_dup_grain", {
        "dup_level_name_ind_year": hc.groupBy("geography_level", "geography_name", "indicator_code", "observation_year")
        .count().filter(F.col("count") > 1).count(),
    })
    out("condition_units", {
        "unit": [r[0] for r in hc.select("unit").distinct().collect()],
        "freq": [r[0] for r in hc.select("frequency").distinct().collect()],
        "pub": [r[0] for r in hc.select("source_publication").distinct().collect()],
    })

    # ---------- BPS socioeconomic ----------
    so = load(spark, "bps/fact_socioeconomic")
    out("socio_shape", [
        r.asDict() for r in so.groupBy("geography_level", "indicator_code", "observation_year", "geography_match_status").agg(
            F.count("*").alias("n"),
            F.countDistinct("geography_code").alias("n_code"),
            F.countDistinct("geography_name").alias("n_name"),
        ).collect()
    ])
    out("socio_dup_grain", {
        "dup_level_name_ind_year": so.groupBy("geography_level", "geography_name", "indicator_code", "observation_year")
        .count().filter(F.col("count") > 1).count(),
    })
    out("socio_national_rows", [
        r.asDict() for r in so.filter(F.col("geography_level") == "national").collect()
    ])

    # ---------- Tapera ----------
    ev = load(spark, "bp_tapera/fact_supply_event")
    out("tapera_event", {
        "metric_class": [r[0] for r in ev.select("metric_class").distinct().collect()],
        "metric_class_note": [r[0] for r in ev.select("metric_class_note").distinct().collect()],
        "data_nature": [r[0] for r in ev.select("data_nature").distinct().collect()],
        "is_stock_snapshot": [r[0] for r in ev.select("is_stock_snapshot").distinct().collect()],
        "tipe_rumah": [r[0] for r in ev.select("tipe_rumah").distinct().collect()],
        "geography_mapping_status": [r[0] for r in ev.select("geography_mapping_status").distinct().collect()],
        "bulan_min": ev.agg(F.min("bulan").alias("a"), F.max("bulan").alias("b")).first().asDict(),
        "bulan_sample": sorted(r[0] for r in ev.select("bulan").distinct().limit(6).collect()),
        "dup_event_id": ev.groupBy("event_id").count().filter(F.col("count") > 1).count(),
        "dup_grain_proj_bulan": ev.groupBy("perumahan", "bulan").count().filter(F.col("count") > 1).count(),
        "dup_grain_proj_bulan_type": ev.groupBy("perumahan", "bulan", "tipe_rumah").count().filter(F.col("count") > 1).count(),
        "duplicate_grain_flag_true": ev.filter(F.col("duplicate_grain_flag")).count(),
        "sum_total_units": ev.agg(F.sum("total_units_recorded").alias("s")).first()["s"],
        "rows": ev.count(),
        "distinct_perumahan": ev.select("perumahan").distinct().count(),
        "distinct_kecamatan": ev.select("kecamatan").distinct().count(),
    })
    out("tapera_event_duplicate_rows", [
        r.asDict() for r in ev.groupBy("event_id").count().filter(F.col("count") > 1).collect()
    ])
    out("tapera_event_dupe_grain_sample", [
        r.asDict() for r in ev.groupBy("perumahan", "bulan", "tipe_rumah").count().filter(F.col("count") > 1)
        .orderBy(F.desc("count")).limit(5).collect()
    ])
    out("tapera_event_sample", [r.asDict() for r in ev.limit(2).collect()])

    for rel in ["bp_tapera/fact_supply_province_latest_state",
                "bp_tapera/fact_supply_regency_latest_state",
                "bp_tapera/fact_supply_developer_latest_state",
                "bp_tapera/fact_supply_province_monthly_events",
                "bp_tapera/fact_supply_type_monthly_events"]:
        df = load(spark, rel)
        out(f"tapera_agg_{rel.split('/')[-1]}", {
            "metric_class": [r[0] for r in df.select("metric_class").distinct().collect()],
            "metric_basis": [r[0] for r in df.select("metric_basis").distinct().collect()],
            "is_stock_snapshot": [r[0] for r in df.select("is_stock_snapshot").distinct().collect()],
            "rows": df.count(),
            "state_as_of": sorted(r[0] for r in df.select("state_as_of").distinct().collect())[:12],
            "n_state_as_of": df.select("state_as_of").distinct().count(),
        })
    pl = load(spark, "bp_tapera/fact_supply_project_latest")
    out("tapera_project_latest", {
        "note": [r[0] for r in pl.select("note").distinct().collect()],
        "metric_class": [r[0] for r in pl.select("metric_class").distinct().collect()],
        "metric_basis": [r[0] for r in pl.select("metric_basis").distinct().collect()] if "metric_basis" in [f.name for f in pl.schema.fields] else None,
        "has_metric_basis": "metric_basis" in [f.name for f in pl.schema.fields],
        "rows": pl.count(),
        "distinct_projects": pl.select("perumahan").distinct().count(),
        "state_as_of": sorted(r[0] for r in pl.select("state_as_of").distinct().collect())[:12],
        "n_state_as_of": pl.select("state_as_of").distinct().count(),
        "dup_perumahan": pl.groupBy("perumahan").count().filter(F.col("count") > 1).count(),
    })

    # ---------- dimensions ----------
    dg = load(spark, "dimensions/dim_geography")
    out("dim_geography_shape", [
        r.asDict() for r in dg.groupBy("geography_level", "validation_status", "source").count().collect()
    ])
    out("dim_geography_level_code_dup", {
        "dup_level_code": dg.groupBy("geography_level", "geography_code").count().filter(F.col("count") > 1).count(),
        "dup_level_name": dg.groupBy("geography_level", "geography_name").count().filter(F.col("count") > 1).count(),
    })
    dd = load(spark, "dimensions/dim_district")
    out("dim_district_shape", [
        r.asDict() for r in dd.groupBy("validation_status").count().collect()
    ])
    out("dim_district_dup", {
        "dup_name": dd.groupBy("district_name").count().filter(F.col("count") > 1).count(),
        "dup_regency_name": dd.groupBy("regency_name_tapera").count().filter(F.col("count") > 1).count(),
    })
    dr = load(spark, "dimensions/dim_regency")
    out("dim_regency_shape", {
        "rows": dr.count(),
        "distinct_code": dr.select("regency_code").distinct().count(),
        "distinct_name": dr.select("regency_name").distinct().count(),
        "distinct_province": dr.select("province_code").distinct().count(),
        "validation_status": [r[0] for r in dr.select("validation_status").distinct().collect()],
        "reference_year": [r[0] for r in dr.select("reference_year").distinct().collect()],
    })
    dprov = load(spark, "dimensions/dim_province")
    out("dim_province_shape", {
        "rows": dprov.count(),
        "distinct_code": dprov.select("province_code").distinct().count(),
        "validation_status": [r[0] for r in dprov.select("validation_status").distinct().collect()],
    })
    dpt = load(spark, "dimensions/dim_property_type")
    out("dim_property_type", [r.asDict() for r in dpt.collect()])

    # ---------- cross-source join cardinality probes ----------
    dgr = dg.filter(F.col("geography_level") == "regency").select(
        F.col("geography_code").alias("geo_code"), F.col("validation_status").alias("geo_status"))
    out("join_probe_geo_codes", {
        "bi_index_matched_codes_not_in_dim_geography": sorted(
            r[0] for r in pi.filter(F.col("geography_match_status") == "matched")
            .select("geography_code").distinct()
            .join(dgr, F.col("geography_code") == F.col("geo_code"), "left_anti")
            .select("geography_code").collect()
        ),
        "bi_index_matched_codes_with_geo_status": sorted(
            (r[0], r[1]) for r in pi.filter(F.col("geography_match_status") == "matched")
            .select("geography_code").distinct()
            .join(dgr, F.col("geography_code") == F.col("geo_code"))
            .select("geography_code", "geo_status").collect()
        ),
    })

    spark.stop()
    print("\nDONE")


if __name__ == "__main__":
    main()
