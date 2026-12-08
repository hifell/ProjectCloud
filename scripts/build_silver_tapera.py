"""Silver Layer - BP Tapera (aggregat dari fact_supply_event).

Every aggregate carries an explicit `metric_basis` so downstream consumers
cannot mistake an event sum for a stock:

  latest_recorded_state : sum of the latest recorded status per project
  max_per_project       : max over months per project (upper bound of cumulative sold)
  event_sum_not_stock   : sum over months (DOUBLE COUNTS units whose status changed)

No historical stock series is produced - the source does not allow it.

Run: python3 scripts/build_silver_tapera.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _silver_lib import (
    AUDIT,
    SILVER,
    delta_history,
    json_dump,
    log,
    merge_table,
    now_utc,
    optimize_table,
    read_delta_version,
    spark_df,
    spark_session,
    write_csv,
    write_table,
)

TAPERA_SILVER = SILVER / "bp_tapera"
STATUS_COLUMNS = [
    "Subsidi-Kavling", "Subsidi-Pembangunan", "Subsidi-Dibooking", "Subsidi-Ready",
    "Subsidi-Terjual", "Komersil", "Komersil-Pembangunan", "Komersil-Dibooking",
    "Komersil-Tersedia", "Komersil-Terjual",
]

# Kunci upsert per tabel aggregate. Kunci harus sama persis dengan grain
# groupBy tabel tersebut, supaya baris di sisi source selalu unik - Delta
# menolak merge kalau satu baris source cocok ke lebih dari satu baris
# target. Dengan `delete_not_matched=True` hasil merge identik dengan
# overwrite (idempotent), tapi tabel menyimpan riwayat versi sehingga bisa
# dibaca ulang (`VERSION AS OF`).
MERGE_KEYS = {
    "fact_supply_province_latest_state": [
        "province_code", "provinsi", "tipe_rumah", "state_year",
    ],
    "fact_supply_regency_latest_state": [
        "regency_code", "kabupaten", "province_code", "tipe_rumah", "state_year",
    ],
    "fact_supply_developer_latest_state": [
        "pengembang", "asosiasi", "provinsi", "tipe_rumah",
    ],
    "fact_supply_province_monthly_events": [
        "province_code", "provinsi", "bulan", "tipe_rumah",
    ],
    "fact_supply_type_monthly_events": ["tipe_rumah", "bulan"],
}


def main() -> None:
    log("=== build_silver_tapera ===")
    spark = spark_session("build-silver-tapera")
    try:
        from pyspark.sql import functions as F

        event = spark.read.format("delta").load(str(TAPERA_SILVER / "fact_supply_event"))
        latest = spark.read.format("delta").load(str(TAPERA_SILVER / "fact_supply_project_latest"))

        # 1) province x type - latest recorded state
        #    `bulan` is a 'YYYY-MM' text column, so the year is read from the text.
        #    F.year() on a text column silently returned NULL in Silver v1 and
        #    collapsed every province into a single reference year.
        prov_latest = (
            latest.filter(F.col("geography_mapping_status") == "matched")
            .groupBy(
                F.col("province_code"), F.col("provinsi"), F.col("tipe_rumah"),
                F.substring(F.col("bulan"), 1, 4).cast("int").alias("state_year"),
            )
            .agg(*[F.sum(F.col(c)).alias(c) for c in STATUS_COLUMNS],
                 F.countDistinct("perumahan").alias("projects"),
                 F.max("bulan").alias("state_as_of"))
            .withColumn("metric_basis", F.lit("latest_recorded_state"))
            .withColumn("metric_class", F.lit("administrative_status_record"))
            .withColumn("is_stock_snapshot", F.lit(False))
            .withColumn("source_dataset", F.lit("BP Tapera SUP-001"))
            .withColumn("retrieved_at_utc", F.lit(now_utc()))
        )
        merge_table(spark, prov_latest, TAPERA_SILVER / "fact_supply_province_latest_state", MERGE_KEYS["fact_supply_province_latest_state"], delete_not_matched=True)

        # 2) regency x type - latest recorded state
        reg_latest = (
            latest.filter(F.col("geography_mapping_status") == "matched")
            .groupBy(
                F.col("regency_code"), F.col("kabupaten"), F.col("province_code"),
                F.col("tipe_rumah"),
                F.substring(F.col("bulan"), 1, 4).cast("int").alias("state_year"),
            )
            .agg(*[F.sum(F.col(c)).alias(c) for c in STATUS_COLUMNS],
                 F.countDistinct("perumahan").alias("projects"),
                 F.max("bulan").alias("state_as_of"))
            .withColumn("metric_basis", F.lit("latest_recorded_state"))
            .withColumn("metric_class", F.lit("administrative_status_record"))
            .withColumn("is_stock_snapshot", F.lit(False))
            .withColumn("source_dataset", F.lit("BP Tapera SUP-001"))
            .withColumn("retrieved_at_utc", F.lit(now_utc()))
        )
        merge_table(spark, reg_latest, TAPERA_SILVER / "fact_supply_regency_latest_state", MERGE_KEYS["fact_supply_regency_latest_state"], delete_not_matched=True)

        # 3) developer x type - latest recorded state (developer market view)
        dev_latest = (
            latest.groupBy("pengembang", "asosiasi", "provinsi", "tipe_rumah")
            .agg(*[F.sum(F.col(c)).alias(c) for c in STATUS_COLUMNS],
                 F.countDistinct("perumahan").alias("projects"),
                 F.max("bulan").alias("state_as_of"))
            .withColumn("metric_basis", F.lit("latest_recorded_state"))
            .withColumn("metric_class", F.lit("administrative_status_record"))
            .withColumn("is_stock_snapshot", F.lit(False))
            .withColumn("source_dataset", F.lit("BP Tapera SUP-001"))
            .withColumn("retrieved_at_utc", F.lit(now_utc()))
        )
        merge_table(spark, dev_latest, TAPERA_SILVER / "fact_supply_developer_latest_state", MERGE_KEYS["fact_supply_developer_latest_state"], delete_not_matched=True)

        # 4) province x month - event sum (explicitly NOT a stock) + max-per-project bound
        prov_month = (
            event.filter(F.col("geography_mapping_status") == "matched")
            .groupBy("province_code", "provinsi", "bulan", "tipe_rumah")
            .agg(*[F.sum(F.col(c)).alias(f"event_{c}") for c in STATUS_COLUMNS],
                 F.count("*").alias("event_records"),
                 F.countDistinct("perumahan").alias("projects"))
            .withColumn("metric_basis", F.lit("event_sum_not_stock"))
            .withColumn("metric_class", F.lit("administrative_status_record"))
            .withColumn("is_stock_snapshot", F.lit(False))
            .withColumn("source_dataset", F.lit("BP Tapera SUP-001"))
            .withColumn("retrieved_at_utc", F.lit(now_utc()))
        )
        merge_table(spark, prov_month, TAPERA_SILVER / "fact_supply_province_monthly_events", MERGE_KEYS["fact_supply_province_monthly_events"], delete_not_matched=True)

        # 5) type x month - same caveat, national level (mirrors SUP-007)
        type_month = (
            event.groupBy("tipe_rumah", "bulan")
            .agg(*[F.sum(F.col(c)).alias(f"event_{c}") for c in STATUS_COLUMNS],
                 F.count("*").alias("event_records"),
                 F.countDistinct("perumahan").alias("projects"))
            .withColumn("metric_basis", F.lit("event_sum_not_stock"))
            .withColumn("metric_class", F.lit("administrative_status_record"))
            .withColumn("is_stock_snapshot", F.lit(False))
            .withColumn("source_dataset", F.lit("BP Tapera SUP-001"))
            .withColumn("retrieved_at_utc", F.lit(now_utc()))
        )
        merge_table(spark, type_month, TAPERA_SILVER / "fact_supply_type_monthly_events", MERGE_KEYS["fact_supply_type_monthly_events"], delete_not_matched=True)

        write_csv(spark_df(spark, prov_latest.toPandas().head(50)),
                  TAPERA_SILVER / "fact_supply_province_latest_state_sample.csv")
        write_csv(spark_df(spark, prov_month.toPandas().head(50)),
                  TAPERA_SILVER / "fact_supply_province_monthly_events_sample.csv")

        stats = {
            "fact_supply_province_latest_state": prov_latest.count(),
            "fact_supply_regency_latest_state": reg_latest.count(),
            "fact_supply_developer_latest_state": dev_latest.count(),
            "fact_supply_province_monthly_events": prov_month.count(),
            "fact_supply_type_monthly_events": type_month.count(),
        }

        # OPTIMIZE + bukti time travel per tabel aggregate.
        delta_ops = {}
        for table in stats:
            path = TAPERA_SILVER / table
            # ZORDER memakai kolom kunci merge - kolom yang paling sering
            # dipakai untuk filter, jadi file bisa dipangkas (pruning).
            optimize_table(spark, path, zorder_by=MERGE_KEYS[table][:1])
            versions = delta_history(spark, path)
            entry = {
                "versions": len(versions),
                "latest_version": versions[-1]["version"] if versions else None,
                "latest_operation": versions[-1]["operation"] if versions else None,
                "history": versions[:10],
            }
            if len(versions) >= 2:
                # Time travel: baca versi sebelum operasi terakhir dan
                # bandingkan jumlah baris - bukti versi lama masih ada.
                prev = versions[-2]["version"]
                entry["time_travel"] = {
                    "version": prev,
                    "rows_at_version": read_delta_version(spark, path, prev).count(),
                    "rows_now": spark.read.format("delta").load(str(path)).count(),
                }
            delta_ops[table] = entry
    finally:
        spark.stop()

    json_dump(
        {
            "built_at_utc": now_utc(),
            "row_counts": stats,
            "delta_operations": delta_ops,
            "notes": [
                "Tidak ada tabel stok historis; seluruh agregat diberi metric_basis eksplisit.",
                "fact_supply_*_monthly_events menjumlahkan rekaman event - menjumlahkannya "
                "lagi per bulan akan menghitung ulang unit.",
                "Tabel aggregate ditulis dengan Delta MERGE (upsert per kunci + hapus "
                "baris yang tidak ada di sumber), bukan overwrite - hasil identik, tapi "
                "riwayat versi tersimpan dan bisa dibaca ulang.",
            ],
        },
        AUDIT / "silver_tapera_validation.json",
    )
    log("row counts: " + ", ".join(f"{k}={v}" for k, v in stats.items()))


if __name__ == "__main__":
    main()
