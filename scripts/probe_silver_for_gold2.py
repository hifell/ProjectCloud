"""Second-round read-only probes: Samarinda anomaly, geography coverage gaps,
Tapera grain + double counting, month parsing, name pollution.

Usage: python3 scripts/probe_silver_for_gold2.py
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
    print(json.dumps(payload, indent=1, default=str), flush=True)


def main() -> None:
    spark = spark_session("ProbeSilverForGold2")
    spark.sparkContext.setLogLevel("ERROR")

    pi = load(spark, "bank_indonesia/fact_price_index")
    pg = load(spark, "bank_indonesia/fact_price_growth")
    bl = load(spark, "bps/fact_housing_backlog")
    hc = load(spark, "bps/fact_housing_condition")
    so = load(spark, "bps/fact_socioeconomic")
    ev = load(spark, "bp_tapera/fact_supply_event")
    pl = load(spark, "bp_tapera/fact_supply_project_latest")
    pme = load(spark, "bp_tapera/fact_supply_province_monthly_events")
    pls = load(spark, "bp_tapera/fact_supply_province_latest_state")
    dprov = load(spark, "dimensions/dim_province")
    dreg = load(spark, "dimensions/dim_regency")
    dgeo = load(spark, "dimensions/dim_geography")
    dp = load(spark, "dimensions/dim_period")

    # ---- BI: national vs city coverage per vintage ----
    out("bi_area_period_coverage", [
        r.asDict() for r in pi.groupBy("level", "area", "vintage").agg(
            F.countDistinct("period").alias("n_periods"),
            F.min("period").alias("min_p"), F.max("period").alias("max_p")).collect()
    ])
    out("bi_national_rows_sample", [
        r.asDict() for r in pi.filter(F.col("level") == "national").groupBy(
            "area", "vintage", "period", "building_type", "index_value", "geography_code",
            "geography_match_status", "matched_official_name", "qc_flag").count()
            .filter(F.col("building_type") == "TOTAL").orderBy("vintage", "period").limit(12).collect()
    ])

    # ---- BI: Samarinda series full, both vintages, TOTAL ----
    out("bi_samarinda_total_series", [
        r.asDict() for r in pi.filter((F.col("area") == "SAMARINDA") & (F.col("building_type") == "TOTAL"))
        .select("period", "vintage", "index_value", "qc_flag", "qc_note").orderBy("vintage", "period").collect()
    ])
    # Samarinda vs national, same vintage, TOTAL: ratio to detect divergence
    out("bi_samarinda_vs_national", [
        r.asDict() for r in pi.filter((F.col("building_type") == "TOTAL") &
                                      (F.col("area").isin(["SAMARINDA", "NASIONAL"])))
        .select("area", "period", "vintage", "index_value").orderBy("vintage", "period", "area").collect()
    ])

    # ---- geography: is '99' in dim_geography? ----
    out("geo_code_99", [
        r.asDict() for r in dgeo.filter(F.col("geography_code") == "99").collect()
    ])
    out("dim_geography_levels", [
        r.asDict() for r in dgeo.groupBy("geography_level", "validation_status").count().collect()
    ])
    out("dim_geography_national_like", [
        r.asDict() for r in dgeo.filter(F.col("geography_level").isin(["national", "province", "regency"]))
        .groupBy("geography_level", "validation_status", "source").count().collect()
    ])

    # ---- province coverage gap: BPS 39 vs dim_province 38 ----
    bps_prov = [
        r[0] for r in bl.filter(F.col("geography_level") == "province").select("geography_name").distinct().collect()
    ]
    dim_prov = [r[0] for r in dprov.select("province_name").collect()]
    out("province_coverage_gap", {
        "bps_backlog_provinces_n": len(bps_prov),
        "dim_province_n": len(dim_prov),
        "bps_not_in_dim": sorted(set(bps_prov) - set(dim_prov)),
        "dim_not_in_bps": sorted(set(dim_prov) - set(bps_prov)),
    })
    out("bps_province_names_backlog", sorted(bps_prov))

    # ---- socio: name pollution for one province ----
    out("socio_name_pollution_sample", [
        r.asDict() for r in so.filter(F.col("indicator_code") == "pengeluaran_per_kapita")
        .groupBy("geography_name").agg(
            F.count("*").alias("n"),
            F.max("value").alias("max_v"),
            F.min("value").alias("min_v"),
            F.first("geography_match_status").alias("st")).collect()
    ][:40])

    # ---- condition: name vs code for regencies ----
    out("condition_regency_name_examples_unmatched", [
        r.asDict() for r in hc.filter((F.col("geography_level") == "regency") &
                                      (F.col("geography_match_status") == "unmatched"))
        .select("geography_name", "indicator_code", "observation_year").limit(10).collect()
    ])
    out("condition_province_names", sorted(
        r[0] for r in hc.filter(F.col("geography_level") == "province").select("geography_name").distinct().collect()))

    # ---- tapera: month parsing from event_id vs bulan ----
    evm = ev.withColumn(
        "month_from_eid", F.regexp_extract(F.col("event_id"), r"\|(\d{4}-\d{2})\|", 1))
    out("tapera_month_parse_check", {
        "months_from_event_id": sorted(r[0] for r in evm.select("month_from_eid").distinct().collect()),
        "n_distinct_bulan_col": ev.select("bulan").distinct().count(),
        "rows_with_unparseable_eid": evm.filter(F.col("month_from_eid") == F.lit("")).count(),
        "null_bulan": ev.filter(F.col("bulan").isNull()).count(),
    })
    # verify bulan Calendar YEAR/MONTH agree with event_id month
    yr = F.regexp_extract(F.col("bulan"), r"YEAR=(\d{4})", 1)
    mo = F.regexp_extract(F.col("bulan"), r"MONTH=(\d{1,2})", 1)
    evchk = ev.withColumn("y", yr).withColumn("m", F.lpad(mo, 2, "0")).withColumn(
        "month_from_eid", F.regexp_extract(F.col("event_id"), r"\|(\d{4}-\d{2})\|", 1))
    evchk = evchk.withColumn("cal_month_1based", F.lpad(
        (F.col("m").cast("int") + 1).cast("string"), 2, "0"))
    out("tapera_bulan_vs_eventid_mismatch", {
        "mismatch_rows_naive_1based": evchk.filter(
            F.concat(F.col("y"), F.lit("-"), F.col("m")) != F.col("month_from_eid")).count(),
        "mismatch_rows_calendar_0based_corrected": evchk.filter(
            F.concat(F.col("y"), F.lit("-"), F.col("cal_month_1based")) != F.col("month_from_eid")).count(),
        "total": ev.count(),
    })
    # event grain
    out("tapera_grain_tests", {
        "dup_per_project_month": ev.groupBy("perumahan", "bulan").count().filter(F.col("count") > 1).count(),
        "dup_per_project_month_dev": ev.groupBy("perumah", "bulan").count().filter(F.col("count") > 1).count()
            if "perumah" in ev.columns else None,
        "dup_project_dev_type_month": ev.groupBy("perumahan", "pengembang", "tipe_rumah", "bulan")
            .count().filter(F.col("count") > 1).count(),
        "dup_project_dev_type_month_kec": ev.groupBy(
            "perumahan", "pengembang", "tipe_rumah", "bulan", "kecamatan").count()
            .filter(F.col("count") > 1).count(),
        "dup_event_id": ev.groupBy("event_id").count().filter(F.col("count") > 1).count(),
        "dup_grain_flag_true": ev.filter(F.col("duplicate_grain_flag")).count(),
    })
    out("tapera_event_sum", {
        "sum_total_units_recorded": ev.agg(F.sum("total_units_recorded").alias("s")).first()["s"],
        "sum_subsidi_terjual": ev.agg(F.sum("Subsidi-Terjual").alias("s")).first()["s"],
        "sum_subsidi_kavling": ev.agg(F.sum("Subsidi-Kavling").alias("s")).first()["s"],
        "sum_komersil": ev.agg(F.sum("Komersil").alias("s")).first()["s"],
        "n_rows": ev.count(),
        "n_projects": ev.select("perumahan").distinct().count(),
        "n_event_ids": ev.select("event_id").distinct().count(),
    })
    # latest-state vs event: does summing events exceed latest-state totals?
    out("tapera_latest_vs_events", {
        "prov_latest_sum_total": pls.agg(F.sum("total_units_recorded").alias("s")).first()["s"]
            if "total_units_recorded" in pls.columns else "n/a",
        "prov_monthly_sum_event_terjual": pme.agg(F.sum("event_Subsidi-Terjual").alias("s")).first()["s"],
        "prov_monthly_rows": pme.count(),
        "prov_monthly_months": pme.select("bulan").distinct().count(),
        "prov_latest_rows": pls.count(),
    })
    out("tapera_province_latest_sample", [r.asDict() for r in pls.limit(3).collect()])
    out("tapera_monthly_sample", [r.asDict() for r in pme.limit(2).collect()])

    # project_latest: is it truly latest per project?
    out("tapera_project_latest_checks", {
        "rows": pl.count(),
        "distinct_project": pl.select("perumahan").distinct().count(),
        "dup_per_project": pl.groupBy("perumahan").count().filter(F.col("count") > 1).count(),
        "state_as_of_clean": pl.filter(~F.col("state_as_of").rlike("GregorianCalendar")).count(),
        "n_distinct_state_as_of_clean": pl.filter(~F.col("state_as_of").rlike("GregorianCalendar"))
            .select("state_as_of").distinct().count(),
        "months_from_bulan_corrupt": pl.filter(F.col("bulan").rlike("GregorianCalendar")).count(),
    })
    # province code coverage in tapera
    out("tapera_province_coverage", {
        "tapera_province_names_n": ev.select("provinsi").distinct().count(),
        "tapera_province_codes_n": ev.select("province_code").distinct().count(),
        "names_without_code": sorted(
            r[0] for r in ev.filter(F.col("province_code").isNull()).select("provinsi").distinct().collect()),
        "dim_province_names_n": dprov.count(),
        "tapera_names_not_in_dim": sorted(
            set(r[0] for r in ev.select("provinsi").distinct().collect()) -
            set(r[0] for r in dprov.select("province_name").collect())),
    })
    # regency join cardinality tapera -> dim_regency
    out("tapera_regency_join_cardinality", {
        "tapera_regency_codes_n": ev.filter(F.col("regency_code").isNotNull()).select("regency_code").distinct().count(),
        "dim_regency_codes_n": dreg.count(),
        "tapera_codes_not_in_dim_regency": sorted(
            r[0] for r in ev.filter(F.col("regency_code").isNotNull()).select("regency_code").distinct()
            .join(dreg.select(F.col("regency_code").alias("rc")), F.col("regency_code") == F.col("rc"), "left_anti")
            .select("regency_code").collect()),
    })
    # backlog regency coverage overlap between backlog types
    out("backlog_type_coverage_overlap", {
        "b1_names": sorted(r[0] for r in bl.filter(F.col("backlog_type") == "backlog_1")
                           .select("geography_name").distinct().collect()),
        "b2_names": sorted(r[0] for r in bl.filter(F.col("backlog_type") == "backlog_2")
                           .select("geography_name").distinct().collect()),
    })
    # dim_period coverage
    out("dim_period_coverage", {
        "periods": [r[0] for r in dp.select("period").orderBy("period_index").collect()],
        "min_index": dp.agg(F.min("period_index").alias("a")).first()["a"],
        "years": sorted(r[0] for r in dp.select("year").distinct().collect()),
    })
    spark.stop()
    print("\nDONE2")


if __name__ == "__main__":
    main()
