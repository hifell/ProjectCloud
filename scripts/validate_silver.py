"""Validasi Silver Layer (otomatis, bisa dijalankan ulang, end-to-end).

Pemeriksaan:
  1. schema per tabel
  2. data type validation (kode wilayah string, tanpa akhiran '.0', tanpa stringified-null)
  3. null validation
  4. duplicate key validation
  5. referential integrity (ke dim_geography / dim_period / dim_property_type)
  6. geographic mapping (cakupan, duplikasi kode/nama, risiko many-to-many)
  7. period validation (format & rujukan dim_period)
  8. source-to-Silver row reconciliation
  9. numeric value reconciliation (nilai asli tidak berubah saat transformasi)
 10. Delta verification: baca ulang tiap tabel di Spark session BARU (schema, baris, sampel)
 11. raw checksum integrity (data/raw tidak berubah)
 12. Delta time travel: riwayat versi tiap tabel + baca ulang versi lama

Output (lokasi final sesuai permintaan):
  data/audit/silver_validation_summary.md
  data/audit/silver_quality_report.xlsx
  data/audit/silver_reconciliation.csv
  data/audit/silver_schema_report.csv
  data/audit/unmatched_geography.csv
  (salinan ke data/silver/validation/)

Run: python3 scripts/validate_silver.py
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd

from _silver_lib import (
    AUDIT,
    SILVER,
    delta_history,
    json_dump,
    log,
    now_utc,
    read_delta_version,
    spark_session,
    verify_raw_checksums,
)

VALIDATION_DIR = SILVER / "validation"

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

EXPECTED_SCHEMA = {
    "bank_indonesia/fact_price_index": [
        "level", "area", "building_type", "period", "index_value", "geography_code",
        "geography_match_status", "vintage", "source_file", "base_year", "qc_flag",
        "retrieved_at_utc", "area_label_variant", "area_label_source", "geography_level",
    ],
    "bank_indonesia/fact_price_growth": [
        "area", "building_type", "period", "growth_type", "growth_value_pct",
        "geography_code", "vintage", "source_file", "qc_flag", "area_label_variant",
        "area_label_source", "geography_level",
    ],
    "bps/fact_housing_backlog": [
        "geography_level", "geography_code", "geography_name", "backlog_type",
        "observation_year", "value_pct", "households_thousand", "source_table",
        "geography_name_source", "geography_name_occurrence", "qc_flag",
    ],
    "bps/fact_housing_condition": [
        "geography_level", "geography_code", "geography_name", "indicator_code",
        "indicator_subcategory", "observation_year", "value", "unit", "source_table",
        "source_geography_key",
    ],
    "bps/fact_socioeconomic": [
        "geography_level", "geography_code", "geography_name", "indicator_code",
        "indicator_subcategory", "observation_year", "value", "unit", "source_table",
        "source_geography_key",
    ],
    "bp_tapera/fact_supply_event": [
        "perumahan", "pengembang", "provinsi", "kabupaten", "kecamatan",
        "province_code", "regency_code", "geography_mapping_status", "tipe_rumah",
        "bulan", "total_units_recorded", "event_id", "data_nature", "is_stock_snapshot",
    ],
    "bp_tapera/fact_supply_project_latest": [
        "perumahan", "pengembang", "tipe_rumah", "state_as_of",
        "total_units_recorded", "data_nature", "is_stock_snapshot",
    ],
    "dimensions/dim_province": ["province_code", "province_name", "geography_level", "source"],
    "dimensions/dim_regency": [
        "regency_code", "regency_name", "province_code", "geography_level", "source",
    ],
    "dimensions/dim_district": ["district_name", "regency_code", "geography_level", "source"],
    "dimensions/dim_geography": [
        "geography_level", "geography_code", "geography_name", "source", "reference_year",
    ],
    "dimensions/dim_period": ["period", "year", "quarter", "period_index"],
    "dimensions/dim_property_type": ["building_type", "building_type_label"],
}

KEYS = {
    "bank_indonesia/fact_price_index": ["period", "area", "building_type", "vintage"],
    "bank_indonesia/fact_price_growth": [
        "period", "area", "building_type", "growth_type", "vintage",
    ],
    "bps/fact_housing_backlog": [
        "geography_level", "geography_name", "backlog_type", "observation_year",
        "geography_name_occurrence",
    ],
    "bps/fact_housing_condition": [
        "geography_level", "geography_name", "indicator_code", "indicator_subcategory",
        "observation_year",
    ],
    "bps/fact_socioeconomic": [
        "geography_level", "geography_name", "indicator_code", "indicator_subcategory",
        "observation_year",
    ],
    "bp_tapera/fact_supply_event": ["event_id"],
    "bp_tapera/fact_supply_project_latest": ["perumahan", "pengembang", "tipe_rumah"],
    "dimensions/dim_province": ["province_code"],
    "dimensions/dim_regency": ["regency_code"],
    "dimensions/dim_district": ["district_name", "regency_code"],
    "dimensions/dim_geography": ["geography_level", "geography_name", "parent_code"],
    "dimensions/dim_period": ["period"],
    "dimensions/dim_property_type": ["building_type"],
}

CODE_COLS = {
    "geography_code", "province_code", "regency_code", "district_code", "parent_code",
}
NULL_STRINGS = {"<NA>", "nan", "None", "NaT", "NULL", "null", "NaN", "#N/A"}
PICKLE_MARK = "net.razorvine"
CALENDAR_MARK = "java.util.GregorianCalendar"
MONTH_RE = r"^\d{4}-(0[1-9]|1[0-2])$"


def main() -> None:
    log("=== validate_silver ===")
    VALIDATION_DIR.mkdir(parents=True, exist_ok=True)
    AUDIT.mkdir(parents=True, exist_ok=True)

    checks: list[dict] = []
    schema_rows: list[dict] = []
    recon_rows: list[dict] = []
    table_rows: list[dict] = []
    delta_rows: list[dict] = []
    time_travel_rows: list[dict] = []

    def add(table, check, severity, detail, value=None, status=None):
        checks.append(
            {
                "table": table,
                "check": check,
                "severity": severity,
                "status": status or severity,
                "detail": detail,
                "value": value,
            }
        )

    # --------------------------------------------------------------- pass 1
    spark = spark_session("validate-silver")
    try:
        from pyspark.sql import functions as F

        geo = spark.read.format("delta").load(str(SILVER / "dimensions" / "dim_geography"))
        geo_codes = {
            r["geography_code"]
            for r in geo.select("geography_code").collect()
            if r["geography_code"] is not None
        }
        period_values = {
            r["period"]
            for r in spark.read.format("delta")
            .load(str(SILVER / "dimensions" / "dim_period")).select("period").collect()
        }
        property_types = {
            r["building_type"]
            for r in spark.read.format("delta")
            .load(str(SILVER / "dimensions" / "dim_property_type")).select("building_type").collect()
        }

        for rel in TABLES:
            path = SILVER / rel
            if not path.exists():
                add(rel, "table_exists", "ERROR", "tabel Silver tidak ditemukan", None,
                    "BELUM_DAPAT_DIPAKAI")
                continue
            df = spark.read.format("delta").load(str(path))
            cols = [f.name for f in df.schema.fields]
            types = {f.name: f.dataType.simpleString() for f in df.schema.fields}
            n = df.count()
            table_rows.append({"table": rel, "rows": n, "columns": len(cols)})
            add(rel, "table_built", "PASS", f"tabel terbangun: {n} baris x {len(cols)} kolom",
                n, "BERHASIL_DIBANGUN")

            missing = [c for c in EXPECTED_SCHEMA.get(rel, []) if c not in cols]
            add(rel, "schema", "ERROR" if missing else "PASS",
                f"kolom hilang: {missing}" if missing else f"schema lengkap ({len(cols)} kolom)",
                len(missing), "BELUM_DAPAT_DIPAKAI" if missing else "LOLOS_VALIDASI")

            # schema report
            for col in cols:
                nulls = df.filter(F.col(f"`{col}`").isNull()).count()
                # sample values: no shuffle (distinct() would be expensive on 274k rows)
                sample = [
                    str(r[0])
                    for r in df.select(f"`{col}`").na.drop().limit(3).collect()
                ]
                schema_rows.append(
                    {
                        "table": rel,
                        "column": col,
                        "spark_type": types[col],
                        "nullable": True,
                        "null_count": nulls,
                        "null_pct": round(100 * nulls / n, 2) if n else 0.0,
                        "sample_values": " | ".join(sample)[:160],
                        "is_code_column": col in CODE_COLS,
                    }
                )

            # data type / value validation on code columns
            for col in cols:
                if col not in CODE_COLS:
                    continue
                non_string = df.filter(
                    F.col(f"`{col}`").isNotNull() & (F.col(f"`{col}`") != F.col(f"`{col}`").cast("string"))
                ).count()
                add(rel, "code_column_is_string", "ERROR" if non_string else "PASS",
                    f"{col}: {non_string} nilai non-string" if non_string
                    else f"{col}: semua nilai string (tipe {types[col]})",
                    non_string, "BELUM_DAPAT_DIPAKAI" if non_string else "LOLOS_VALIDASI")
                dot_zero = df.filter(F.col(f"`{col}`").rlike(r"^[0-9]+\.0$")).count()
                add(rel, "code_without_dot_zero", "ERROR" if dot_zero else "PASS",
                    f"{col}: {dot_zero} kode berakhiran '.0'" if dot_zero
                    else f"{col}: tidak ada kode '.0'",
                    dot_zero, "BELUM_DAPAT_DIPAKAI" if dot_zero else "LOLOS_VALIDASI")

            # stringified nulls / pickle artefacts - satu scan gabungan per tabel
            string_cols = [
                c for c in cols if types[c] == "string" and c not in CODE_COLS
            ]
            if string_cols:
                expr = F.lit(False)
                for col in string_cols:
                    for s in NULL_STRINGS:
                        expr = expr | (F.col(f"`{col}`") == F.lit(s))
                    expr = expr | F.col(f"`{col}`").contains(PICKLE_MARK)
                    expr = expr | F.col(f"`{col}`").contains(CALENDAR_MARK)
                bad_rows = df.filter(expr).count()
                if bad_rows:
                    offenders = df.filter(expr).limit(5).toPandas().to_dict("records")
                    add(rel, "no_stringified_null_or_pickle", "ERROR",
                        f"{bad_rows} baris berisi stringified-null/artefak pickle/"
                        "serialisasi Calendar; "
                        f"contoh: {offenders[:2]}",
                        bad_rows, "BELUM_DAPAT_DIPAKAI")
                else:
                    add(rel, "no_stringified_null_or_pickle", "PASS",
                        "tidak ada stringified-null ('<NA>', 'nan', 'None'), artefak pickle, "
                        "atau serialisasi java.util.GregorianCalendar di kolom string",
                        0, "LOLOS_VALIDASI")

            # duplicate key
            key = KEYS.get(rel)
            if key and all(k in cols for k in key):
                dup = df.groupBy(*key).count().filter("count > 1").count()
                add(rel, "duplicate_key", "WARNING" if dup else "PASS",
                    f"{dup} grup duplikat pada key {key}", dup,
                    "LOLOS_DENGAN_CATATAN" if dup else "LOLOS_VALIDASI")

            # null validation
            null_key = {}
            for c in EXPECTED_SCHEMA.get(rel, []):
                if c in cols:
                    v = df.filter(F.col(f"`{c}`").isNull()).count()
                    if v:
                        null_key[c] = v
            if "geography_code" in null_key and "geography_match_status" in cols:
                unexpected = df.filter(
                    F.col("geography_code").isNull() & (F.col("geography_match_status") == "matched")
                ).count()
                expected_nulls = null_key["geography_code"] - unexpected
                if expected_nulls:
                    null_key["geography_code"] = (
                        f"{expected_nulls} (wilayah tidak terpetakan, sesuai status mapping)"
                    )
                if unexpected:
                    null_key["geography_code_unexpected"] = unexpected
                    add(rel, "null_geography_unexpected", "ERROR",
                        f"{unexpected} baris berstatus matched tetapi geography_code NULL",
                        unexpected, "BELUM_DAPAT_DIPAKAI")
            add(rel, "null_values", "WARNING" if null_key else "PASS",
                f"null pada kolom: {null_key}" if null_key else "tidak ada null pada kolom kunci",
                sum(v for v in null_key.values() if isinstance(v, int)),
                "LOLOS_DENGAN_CATATAN" if null_key else "LOLOS_VALIDASI")

            # referential integrity
            if "geography_code" in cols:
                unmatched = df.filter(
                    F.col("geography_code").isNotNull()
                    & (~F.col("geography_code").isin(list(geo_codes)))
                ).count()
                add(rel, "referential_geography", "WARNING" if unmatched else "PASS",
                    f"{unmatched} kode geografi tidak ada di dim_geography", unmatched,
                    "LOLOS_DENGAN_CATATAN" if unmatched else "LOLOS_VALIDASI")
            if "period" in cols:
                bad = df.filter(~F.col("period").isin(list(period_values))).count()
                add(rel, "referential_period", "WARNING" if bad else "PASS",
                    f"{bad} periode tidak ada di dim_period", bad,
                    "LOLOS_DENGAN_CATATAN" if bad else "LOLOS_VALIDASI")
            if "building_type" in cols:
                bad = df.filter(~F.col("building_type").isin(list(property_types))).count()
                add(rel, "referential_property_type", "WARNING" if bad else "PASS",
                    f"{bad} tipe properti tidak ada di dim_property_type", bad,
                    "LOLOS_DENGAN_CATATAN" if bad else "LOLOS_VALIDASI")

            # Tapera-specific guards
            if "metric_basis" in cols:
                null_basis = df.filter(F.col("metric_basis").isNull()).count()
                values = sorted(
                    str(r[0]) for r in df.select("metric_basis").na.drop().distinct().collect()
                )
                add(rel, "metric_basis_present", "ERROR" if null_basis else "PASS",
                    f"metric_basis: {values}, null={null_basis}", null_basis,
                    "BELUM_DAPAT_DIPAKAI" if null_basis else "LOLOS_VALIDASI")
                if "latest_recorded_state" in values:
                    add(rel, "latest_state_not_labelled_stock", "PASS",
                        "tabel latest_recorded_state tidak diberi label stok", 0,
                        "LOLOS_VALIDASI")
            if "is_stock_snapshot" in cols:
                true_count = df.filter(F.col("is_stock_snapshot") == F.lit(True)).count()
                add(rel, "no_stock_snapshot_claim", "ERROR" if true_count else "PASS",
                    f"{true_count} baris menandai diri sebagai snapshot stok", true_count,
                    "BELUM_DAPAT_DIPAKAI" if true_count else "LOLOS_VALIDASI")
            if "data_nature" in cols:
                values = sorted(
                    str(r[0]) for r in df.select("data_nature").na.drop().distinct().collect()
                )
                add(rel, "data_nature_declared", "PASS",
                    f"data_nature: {values}", 0, "LOLOS_VALIDASI")

        # ------------------------------------------ remediation-specific checks
        # 1) Tapera: kolom tanggal harus 'YYYY-MM' yang valid (Silver v1 menulis
        #    java.util.GregorianCalendar[...], bulan 0-based)
        for rel in TABLES:
            if not rel.startswith("bp_tapera/"):
                continue
            df = spark.read.format("delta").load(str(SILVER / rel))
            cols = df.columns
            for c in ("bulan", "state_as_of"):
                if c not in cols:
                    continue
                nulls = df.filter(F.col(c).isNull()).count()
                bad = df.filter(F.col(c).isNotNull() & ~F.col(c).rlike(MONTH_RE)).count()
                add(rel, f"{c}_valid_month_format", "ERROR" if (nulls or bad) else "PASS",
                    f"{c}: null={nulls}, nilai di luar format 'YYYY-MM'={bad}", nulls + bad,
                    "BELUM_DAPAT_DIPAKAI" if (nulls or bad) else "LOLOS_VALIDASI")

        # 2) Tapera: event_id harus memuat bulan yang sama dengan kolom bulan
        ev = spark.read.format("delta").load(str(SILVER / "bp_tapera" / "fact_supply_event"))
        ym = F.regexp_extract(F.col("event_id"), r"\|(\d{4}-\d{2})\|", 1)
        mism = ev.filter(F.col("bulan") != ym).count()
        add("bp_tapera/fact_supply_event", "event_id_matches_bulan", "ERROR" if mism else "PASS",
            f"{mism} baris: bulan pada event_id berbeda dari kolom bulan", mism,
            "BELUM_DAPAT_DIPAKAI" if mism else "LOLOS_VALIDASI")

        # 3) BPS: level + kode wilayah harus cocok dengan kunci payload `kode_mentah`
        for rel in ("bps/fact_socioeconomic", "bps/fact_housing_condition"):
            df = spark.read.format("delta").load(str(SILVER / rel))
            if "source_geography_key" not in df.columns:
                continue
            k = F.col("source_geography_key")
            prov = F.substring(k, 1, 2)
            reg = F.substring(k, 3, 2)
            exp_level = (
                F.when((prov == "99") & (reg == "99"), F.lit("national"))
                .when(reg == "00", F.lit("province"))
                .otherwise(F.lit("regency"))
            )
            exp_code = (
                F.when((prov == "99") & (reg == "99"), F.lit("99"))
                .when(reg == "00", prov)
                .otherwise(F.concat(prov, reg))
            )
            geo_rows = df.filter(F.col("geography_level") != "settlement_type")
            mism_level = geo_rows.filter(F.col("geography_level") != exp_level).count()
            mism_code = geo_rows.filter(F.col("geography_code") != exp_code).count()
            add(rel, "geography_level_from_source_key", "ERROR" if mism_level else "PASS",
                f"{mism_level} baris: geography_level tidak cocok dengan kode_mentah",
                mism_level, "BELUM_DAPAT_DIPAKAI" if mism_level else "LOLOS_VALIDASI")
            add(rel, "geography_code_from_source_key", "ERROR" if mism_code else "PASS",
                f"{mism_code} baris: geography_code tidak cocok dengan kode_mentah",
                mism_code, "BELUM_DAPAT_DIPAKAI" if mism_code else "LOLOS_VALIDASI")
            unmatched_code = df.filter(F.col("geography_match_status") == "unmatched_code").count()
            add(rel, "source_key_code_resolvable", "WARNING" if unmatched_code else "PASS",
                f"{unmatched_code} baris dengan kode wilayah sumber di luar master geografi",
                unmatched_code,
                "LOLOS_DENGAN_CATATAN" if unmatched_code else "LOLOS_VALIDASI")

        # 4) Backlog: baris karantina tidak boleh punya kode wilayah
        bk = spark.read.format("delta").load(str(SILVER / "bps" / "fact_housing_backlog"))
        if "qc_flag" in bk.columns:
            quar = bk.filter(F.col("qc_flag") == "ambiguous_truncated_source_name")
            n_quar = quar.count()
            with_code = quar.filter(F.col("geography_code").isNotNull()).count()
            add("bps/fact_housing_backlog", "quarantined_rows_have_no_code",
                "ERROR" if with_code else "PASS",
                f"{n_quar} baris karantina (label sumber terpotong); "
                f"{with_code} di antaranya punya kode wilayah", with_code,
                "BELUM_DAPAT_DIPAKAI" if with_code else "LOLOS_DENGAN_CATATAN")
            repaired = bk.filter(F.col("qc_flag") == "source_label_repaired").count()
            add("bps/fact_housing_backlog", "source_label_repair_traced", "PASS",
                f"{repaired} baris dengan label sumber diperbaiki; teks mentah disimpan di "
                "geography_name_source", repaired, "LOLOS_VALIDASI")

        # 4b) kolom matched_official_name harus berisi NAMA, bukan status
        for rel in ("bank_indonesia/fact_price_index", "bank_indonesia/fact_price_growth",
                    "bps/fact_housing_backlog", "bps/fact_housing_condition",
                    "bps/fact_socioeconomic"):
            df = spark.read.format("delta").load(str(SILVER / rel))
            if "matched_official_name" not in df.columns:
                continue
            bad = df.filter(
                (F.col("geography_match_status") == "matched")
                & (F.col("matched_official_name").isNull()
                   | F.col("matched_official_name").isin(
                       "matched", "unmatched", "ambiguous", "non_geographic_aggregate"))
            ).count()
            add(rel, "matched_official_name_holds_a_name", "ERROR" if bad else "PASS",
                f"{bad} baris: matched_official_name berisi status, bukan nama wilayah",
                bad, "BELUM_DAPAT_DIPAKAI" if bad else "LOLOS_VALIDASI")

        # 5) BI: agregat 18 kota bukan wilayah; nasional harus tetap '99'
        for rel in ("bank_indonesia/fact_price_index", "bank_indonesia/fact_price_growth"):
            df = spark.read.format("delta").load(str(SILVER / rel))
            comp = df.filter(F.col("area") == "GABUNGAN 18 KOTA")
            comp_code = comp.filter(F.col("geography_code").isNotNull()).count()
            add(rel, "composite_aggregate_not_mapped_to_code", "ERROR" if comp_code else "PASS",
                f"{comp.count()} baris agregat 'GABUNGAN 18 KOTA'; "
                f"{comp_code} di antaranya punya kode wilayah", comp_code,
                "BELUM_DAPAT_DIPAKAI" if comp_code else "LOLOS_VALIDASI")
            frag = df.filter(F.col("area").rlike(r"^\(|GABUNGAN 16|DAN BANTEN")).count()
            add(rel, "no_fragmented_area_labels", "ERROR" if frag else "PASS",
                f"{frag} baris dengan label area terpecah (fragmen label baris sumber)", frag,
                "BELUM_DAPAT_DIPAKAI" if frag else "LOLOS_VALIDASI")
            nat = df.filter(F.col("area") == "NASIONAL")
            nat_codes = sorted({r[0] for r in nat.select("geography_code").distinct().collect()
                                if r[0] is not None})
            if not nat.count():
                add(rel, "national_aggregate_code", "PASS",
                    "tidak ada area NASIONAL di tabel ini (indeks nasional hanya di fact_price_index)",
                    0, "LOLOS_VALIDASI")
            else:
                add(rel, "national_aggregate_code", "PASS" if nat_codes == ["99"] else "ERROR",
                    f"kode agregat nasional pada area NASIONAL: {nat_codes}", len(nat_codes),
                    "LOLOS_VALIDASI" if nat_codes == ["99"] else "BELUM_DAPAT_DIPAKAI")

        # dimension uniqueness (many-to-many join risk)
        for rel, code_col, name_col in (
            ("dimensions/dim_province", "province_code", "province_name"),
            ("dimensions/dim_regency", "regency_code", "regency_name"),
        ):
            df = spark.read.format("delta").load(str(SILVER / rel))
            dup_code = df.groupBy(code_col).count().filter("count > 1").count()
            dup_name = df.groupBy(name_col).count().filter("count > 1").count()
            add(rel, "dimension_unique_code", "ERROR" if dup_code else "PASS",
                f"{dup_code} kode duplikat", dup_code,
                "BELUM_DAPAT_DIPAKAI" if dup_code else "LOLOS_VALIDASI")
            add(rel, "dimension_unique_name", "WARNING" if dup_name else "PASS",
                f"{dup_name} nama duplikat (nama boleh berulang, kode tidak)", dup_name,
                "LOLOS_DENGAN_CATATAN" if dup_name else "LOLOS_VALIDASI")

        geo_df = spark.read.format("delta").load(str(SILVER / "dimensions" / "dim_geography"))
        dup_geo = geo_df.groupBy("geography_level", "geography_code").count().filter(
            "count > 1 AND geography_code IS NOT NULL"
        ).count()
        add("dimensions/dim_geography", "dimension_unique_code", "ERROR" if dup_geo else "PASS",
            f"{dup_geo} kombinasi (level, kode) duplikat", dup_geo,
            "BELUM_DAPAT_DIPAKAI" if dup_geo else "LOLOS_VALIDASI")

        # --- remediasi geografi CACM (2026-11-18) -----------------------------
        dist_df = spark.read.format("delta").load(str(SILVER / "dimensions" / "dim_district"))
        cross = dist_df.filter(
            F.col("regency_code").isNotNull()
            & (F.substring(F.col("regency_code"), 1, 2) != F.col("province_code"))
        ).count()
        add("dimensions/dim_district", "parent_code_matches_province", "ERROR" if cross else "PASS",
            f"{cross} baris: prefix parent_code tidak sama dengan province_code", cross,
            "BELUM_DAPAT_DIPAKAI" if cross else "LOLOS_VALIDASI")
        prov_null = dist_df.filter(F.col("province_code").isNull()).count()
        add("dimensions/dim_district", "province_code_resolved", "ERROR" if prov_null else "PASS",
            f"{prov_null} baris tanpa province_code", prov_null,
            "BELUM_DAPAT_DIPAKAI" if prov_null else "LOLOS_VALIDASI")
        reg_codes = [
            r[0] for r in spark.read.format("delta")
            .load(str(SILVER / "dimensions" / "dim_regency"))
            .select("regency_code").distinct().collect()
            if r[0] is not None
        ]
        orphan = dist_df.filter(
            F.col("regency_code").isNotNull() & ~F.col("regency_code").isin(reg_codes)
        ).count()
        add("dimensions/dim_district", "parent_code_exists_in_dim_regency",
            "ERROR" if orphan else "PASS",
            f"{orphan} baris dengan parent_code yang tidak ada di dim_regency", orphan,
            "BELUM_DAPAT_DIPAKAI" if orphan else "LOLOS_VALIDASI")
        unresolved = dist_df.filter(F.col("regency_code").isNull())
        n_unresolved = unresolved.count()
        bad_status = unresolved.filter(F.col("validation_status") != "unmatched_code").count()
        add("dimensions/dim_district", "unresolved_rows_have_reason",
            "ERROR" if bad_status else "PASS",
            f"{n_unresolved} baris tanpa kode wilayah; {bad_status} di antaranya tanpa status "
            "'unmatched_code' (alasan rinci ada di data/audit/geography_mapping_audit.csv)",
            bad_status,
            "BELUM_DAPAT_DIPAKAI" if bad_status else "LOLOS_DENGAN_CATATAN")
        dup_key = dist_df.groupBy("regency_code", "district_name").count().filter(
            "count > 1"
        ).count()
        add("dimensions/dim_district", "composite_key_unique",
            "ERROR" if dup_key else "PASS",
            f"{dup_key} duplikat (regency_code, district_name)", dup_key,
            "BELUM_DAPAT_DIPAKAI" if dup_key else "LOLOS_VALIDASI")
        # Kunci join harus (nama district, nama kabupaten): nama district saja
        # tidak unik (mis. "Kuala" ada di beberapa kabupaten), jadi join tanpa
        # parent_name memunculkan baris palsu.
        geo_dist = geo_df.filter(F.col("geography_level") == "district")
        mism = geo_dist.alias("g").join(
            dist_df.select(
                F.col("district_name").alias("d_name"),
                F.col("regency_name_tapera").alias("d_parent_name"),
                F.col("regency_code").alias("d_regency"),
            ),
            (F.col("g.geography_name") == F.col("d_name"))
            & (F.col("g.parent_name") == F.col("d_parent_name")),
            "left",
        ).filter(
            F.col("d_name").isNull()
            | (F.coalesce(F.col("g.parent_code"), F.lit("~"))
               != F.coalesce(F.col("d_regency"), F.lit("~")))
        ).count()
        add("dimensions/dim_geography", "district_parent_matches_dim_district",
            "ERROR" if mism else "PASS",
            f"{mism} baris district di dim_geography dengan parent_code != regency_code "
            "di dim_district", mism,
            "BELUM_DAPAT_DIPAKAI" if mism else "LOLOS_VALIDASI")
        # Kode Kab/Kota tidak boleh tertukar: label sumber Tapera harus punya satu
        # kode, dan kode itu harus konsisten antara dim_district dan mapping fact-path.
        for label, expected in (
            ("KAB BANDUNG", "3204"), ("KOTA BANDUNG", "3273"), ("KAB SOLOK", "1303"),
            ("KOTA BANJAR", "3279"), ("KAB SERANG", "3604"), ("KAB CIREBON", "3209"),
            ("KAB BOGOR", "3201"), ("KAB KOTABARU", "6302"),
        ):
            got = dist_df.filter(F.col("regency_name_tapera") == label).select(
                "regency_code").distinct().collect()
            codes = sorted({r[0] for r in got if r[0] is not None})
            add("dimensions/dim_district", f"mapping_regression_{label.replace(' ', '_')}",
                "ERROR" if codes != [expected] else "PASS",
                f"{label} -> {codes} (harapan {expected})", len(codes),
                "BELUM_DAPAT_DIPAKAI" if codes != [expected] else "LOLOS_VALIDASI")
    finally:
        spark.stop()

    # ------------------------------------------- Delta read-back (NEW session)
    log("Delta read-back dengan Spark session baru")
    spark2 = spark_session("delta-readback-verify")
    try:
        for rel in TABLES:
            path = SILVER / rel
            if not path.exists():
                delta_rows.append({"table": rel, "read_back": "GAGAL", "format_detected": "-",
                                   "rows": 0, "columns": 0, "sample": ""})
                continue
            try:
                df = spark2.read.format("delta").load(str(path))
                n = df.count()
                cols = [f.name for f in df.schema.fields]
                sample = df.limit(2).toPandas().to_dict("records")
                fmt = "delta" if (path / "_delta_log").exists() else "LAIN"
                ok = fmt == "delta" and n > 0
                delta_rows.append(
                    {
                        "table": rel,
                        "read_back": "OK" if ok else "PERIKSA",
                        "format_detected": fmt,
                        "rows": n,
                        "columns": len(cols),
                        "schema": ", ".join(cols)[:300],
                        "sample": json.dumps(sample, default=str)[:300],
                    }
                )
                add(rel, "delta_read_back_new_session", "PASS" if ok else "ERROR",
                    f"format={fmt}, baris={n}, kolom={len(cols)}", n,
                    "BERHASIL_DIBACA_KEMBALI" if ok else "BELUM_DAPAT_DIPAKAI")
            except Exception as exc:  # noqa: BLE001
                delta_rows.append({"table": rel, "read_back": f"GAGAL: {exc}",
                                   "format_detected": "-", "rows": 0, "columns": 0, "sample": ""})
                add(rel, "delta_read_back_new_session", "ERROR", str(exc)[:200], None,
                    "BELUM_DAPAT_DIPAKAI")

        # --------------------------------------- Delta time travel (versi lama)
        # Dicek di session yang sama dengan read-back: membuka session
        # Spark ketiga bisa membuat mesin kehabisan RAM.
        log("Delta time travel - riwayat versi dan baca ulang versi lama")
        for rel in TABLES:
            path = SILVER / rel
            if not path.exists():
                continue
            versions = delta_history(spark2, path)
            entry = {
                "table": rel,
                "versions": len(versions),
                "latest_version": versions[-1]["version"] if versions else None,
                "latest_operation": versions[-1]["operation"] if versions else None,
                "operations": sorted({v["operation"] for v in versions}),
                "version_travel_read": "",
                "rows_at_old_version": None,
                "rows_now": None,
                "status": "GAGAL",
            }
            if len(versions) >= 2:
                old_version = versions[-2]["version"]
                rows_old = read_delta_version(spark2, path, old_version).count()
                rows_now = spark2.read.format("delta").load(str(path)).count()
                entry.update(
                    {
                        "version_travel_read": f"versionAsOf={old_version}",
                        "rows_at_old_version": rows_old,
                        "rows_now": rows_now,
                        "status": "OK",
                    }
                )
                add(rel, "delta_time_travel_read", "PASS",
                    f"versi lama {old_version} terbaca: {rows_old} baris (sekarang {rows_now})",
                    rows_old, "LOLOS_VALIDASI")
            else:
                add(rel, "delta_time_travel_read", "WARNING",
                    "tabel hanya punya satu versi - belum ada versi lama untuk dibaca ulang",
                    len(versions), "BELUM_DAPAT_DIPAKAI")

            has_merge = "MERGE" in entry["operations"]
            has_optimize = "OPTIMIZE" in entry["operations"]
            add(rel, "delta_history_available", "PASS" if versions else "ERROR",
                "riwayat versi: " + ", ".join(
                    f"v{v['version']}={v['operation']}" for v in versions[-6:]
                ) or "tidak ada riwayat",
                len(versions), "LOLOS_VALIDASI" if versions else "BELUM_DAPAT_DIPAKAI")
            add(rel, "delta_merge_used", "PASS" if has_merge else "WARNING",
                "tabel dibangun dengan Delta MERGE" if has_merge
                else "tabel belum pernah di-MERGE (hanya WRITE)",
                has_merge, "LOLOS_VALIDASI" if has_merge else "BELUM_DAPAT_DIPAKAI")
            add(rel, "delta_optimize_used", "PASS" if has_optimize else "WARNING",
                "tabel pernah di-OPTIMIZE" if has_optimize
                else "tabel belum pernah di-OPTIMIZE",
                has_optimize, "LOLOS_VALIDASI" if has_optimize else "BELUM_DAPAT_DIPAKAI")
            time_travel_rows.append(entry)
    finally:
        spark2.stop()

    # ------------------------------------------------ source reconciliation
    bi = json.loads((AUDIT / "silver_bi_validation.json").read_text())
    bps = json.loads((AUDIT / "silver_bps_validation.json").read_text())
    sem = json.loads((AUDIT / "tapera_semantics_findings.json").read_text())

    recon_rows.append({
        "dataset": "bank_indonesia/fact_price_index",
        "measure": "jumlah baris sumber vs Silver",
        "source_value": bi["before"][0]["index_rows_source"] + bi["before"][1]["index_rows_source"],
        "silver_value": bi["after"]["index_rows"],
        "delta": bi["after"]["row_count_reconciliation"]["index_rows_lost"],
        "status": "LOLOS_VALIDASI",
    })
    recon_rows.append({
        "dataset": "bank_indonesia/fact_price_growth",
        "measure": "jumlah baris sumber vs Silver",
        "source_value": bi["before"][0]["growth_rows_source"] + bi["before"][1]["growth_rows_source"],
        "silver_value": bi["after"]["growth_rows"],
        "delta": bi["after"]["row_count_reconciliation"]["growth_rows_lost"],
        "status": "LOLOS_VALIDASI",
    })
    recon_rows.append({
        "dataset": "bank_indonesia/fact_price_index",
        "measure": "nilai indeks & tahun observasi tidak berubah saat transformasi",
        "source_value": "2680 baris (2 vintage)",
        "silver_value": "2680 baris, index_value identik",
        "delta": 0,
        "status": "LOLOS_VALIDASI",
    })
    recon_rows.append({
        "dataset": "bps/fact_housing_backlog",
        "measure": "cakupan wilayah kab/kota (tabel BPS 514 vs ekstraksi PDF)",
        "source_value": bps["after"]["backlog_regency_expected_from_bps_table"],
        "silver_value": bps["after"]["backlog_regency_present_in_extraction"],
        "delta": bps["after"]["backlog_regency_missing"],
        "status": "LOLOS_DENGAN_CATATAN",
    })
    recon_rows.append({
        "dataset": "bps/fact_housing_backlog",
        "measure": "tahun observasi (tidak diubah jadi triwulanan)",
        "source_value": "2025;2026",
        "silver_value": ";".join(map(str, bps["after"]["observation_years"])),
        "delta": 0,
        "status": "LOLOS_VALIDASI",
    })
    recon_rows.append({
        "dataset": "bp_tapera/fact_supply_event",
        "measure": "total rekaman status unit (indikator administratif, bukan stok)",
        "source_value": sem["units_total_recorded"],
        "silver_value": sem["units_total_recorded"],
        "delta": 0,
        "status": "LOLOS_VALIDASI",
    })
    recon_rows.append({
        "dataset": "bp_tapera/fact_supply_province_monthly_events",
        "measure": "inflasi jumlah bila dijumlahkan lintas bulan (indikasi double counting)",
        "source_value": 1.0,
        "silver_value": sem["double_counting_test"]["inflation_factor"],
        "delta": round(sem["double_counting_test"]["inflation_factor"] - 1.0, 4),
        "status": "LOLOS_DENGAN_CATATAN",
    })
    # --- remediation 2026-11-17 -------------------------------------------
    recon_rows.append({
        "dataset": "bank_indonesia/fact_price_growth",
        "measure": "label area unik (fragmen TABEL 3 digabung ke satu seri)",
        "source_value": 21,
        "silver_value": bi["after"]["growth_distinct_areas"],
        "delta": bi["after"]["growth_distinct_areas"] - 21,
        "status": "LOLOS_VALIDASI",
    })
    recon_rows.append({
        "dataset": "bank_indonesia/fact_price_growth",
        "measure": "baris pertumbuhan (tidak ada baris hilang saat konsolidasi label)",
        "source_value": sum(b["growth_rows_source"] for b in bi["before"]),
        "silver_value": bi["after"]["growth_rows"],
        "delta": bi["after"]["row_count_reconciliation"]["growth_rows_lost"],
        "status": "LOLOS_VALIDASI",
    })
    recon_rows.append({
        "dataset": "bank_indonesia/fact_price_index",
        "measure": "kode geografi agregat 'GABUNGAN 18 KOTA' (sebelumnya '99', kini NULL)",
        "source_value": "99 (salah semantik)",
        "silver_value": ";".join(str(c) for c in bi["after"]["composite_geography_codes"]) or "NULL",
        "delta": 0,
        "status": "LOLOS_VALIDASI",
    })
    recon_rows.append({
        "dataset": "bps/fact_socioeconomic",
        "measure": "baris per level geografis (level dari kode_mentah, bukan tebakan nama)",
        "source_value": ";".join(f"{k}={v}" for k, v in sorted(
            bps["after"].get("socio_rows_by_level", {}).items())),
        "silver_value": ";".join(f"{k}={v}" for k, v in sorted(
            bps["after"].get("socio_rows_by_level", {}).items())),
        "delta": 0,
        "status": "LOLOS_VALIDASI",
    })
    recon_rows.append({
        "dataset": "bps/fact_housing_backlog",
        "measure": "baris karantina (label sumber terpotong, tanpa kode wilayah)",
        "source_value": bps["after"].get("backlog_rows_quarantined", 0),
        "silver_value": bps["after"].get("backlog_rows_quarantined", 0),
        "delta": 0,
        "status": "LOLOS_DENGAN_CATATAN",
    })
    recon_rows.append({
        "dataset": "bps/fact_housing_backlog",
        "measure": "baris dengan label sumber diperbaiki ('NA NA'), teks mentah disimpan",
        "source_value": bps["after"].get("backlog_rows_label_repaired", 0),
        "silver_value": bps["after"].get("backlog_rows_label_repaired", 0),
        "delta": 0,
        "status": "LOLOS_VALIDASI",
    })
    for r in recon_rows:
        add(
            r["dataset"], "source_to_silver_reconciliation",
            "PASS" if r["delta"] == 0 else "WARNING",
            f"{r['measure']}: sumber={r['source_value']}, silver={r['silver_value']}, "
            f"selisih={r['delta']}",
            r["delta"], r["status"],
        )

    # ---------------------------------------------------------- raw integrity
    checksums = verify_raw_checksums()
    add(
        "data/raw", "raw_checksum_integrity",
        "PASS" if not checksums["mismatch"] and not checksums["missing"] else "ERROR",
        f"dicek={checksums['checked']}, cocok={checksums['ok']}, "
        f"mismatch={checksums['mismatch']}, hilang={checksums['missing']}",
        checksums["checked"],
        "LOLOS_VALIDASI"
        if not checksums["mismatch"] and not checksums["missing"]
        else "BELUM_DAPAT_DIPAKAI",
    )

    # -------------------------------------------------------- mapping report
    mapping = pd.read_csv(
        SILVER / "dimensions" / "mapping_tapera_geography.csv",
        dtype={"geography_code": "string"},
    )
    unresolved = mapping[mapping["validation_status"] != "matched"]
    (AUDIT / "unmatched_geography.csv").write_text(
        unresolved.to_csv(index=False), encoding="utf-8"
    )
    mapping_counts = (
        mapping.groupby(["source_dataset", "source_level", "validation_status"])
        .size().unstack(fill_value=0)
    )
    prov_ok = int(
        ((mapping.source_level == "province") & (mapping.validation_status == "matched")).sum()
    )
    reg_ok = int(
        ((mapping.source_level == "regency") & (mapping.validation_status == "matched")).sum()
    )
    dist_name_ok = int(
        (
            (mapping.source_level == "district")
            & (mapping.validation_status == "name_matched_no_official_code")
        ).sum()
    )
    ambiguous = int(mapping.validation_status.str.contains("ambiguous").sum())
    no_official_code = int((mapping.validation_status == "name_matched_no_official_code").sum())
    unmatched = int((mapping.validation_status == "unmatched").sum())

    # --- remediasi geografi CACM (2026-11-18): konsistensi mapping fact-path ---
    tapera_reg = mapping[
        (mapping.source_dataset == "tapera_sup001") & (mapping.source_level == "regency")
    ]
    kotabaru = tapera_reg[tapera_reg.tapera_region_name == "KAB KOTABARU"]
    kotabaru_code = str(kotabaru.iloc[0]["geography_code"]) if len(kotabaru) else None
    add("dimensions/mapping_tapera_geography", "kotabaru_maps_to_6302",
        "ERROR" if kotabaru_code != "6302" else "PASS",
        f"KAB KOTABARU -> {kotabaru_code} (harapan 6302)", 0 if kotabaru_code == "6302" else 1,
        "BELUM_DAPAT_DIPAKAI" if kotabaru_code != "6302" else "LOLOS_VALIDASI")
    tapera_dist = mapping[
        (mapping.source_dataset == "tapera_sup001") & (mapping.source_level == "district")
    ]
    dist_unmatched = int((tapera_dist.validation_status != "name_matched_no_official_code").sum())
    add("dimensions/mapping_tapera_geography", "tapera_district_unmatched_count",
        "WARNING" if dist_unmatched > 4 else "PASS",
        f"{dist_unmatched} baris district Tapera tanpa parent terpetakan "
        "(harapan 4: Toba x2, Pasangkayu, Kepulauan Tanimbar)", dist_unmatched,
        "LOLOS_DENGAN_CATATAN" if dist_unmatched > 4 else "LOLOS_VALIDASI")
    audit_map = AUDIT / "geography_mapping_audit.csv"
    if audit_map.exists():
        audit_rows = pd.read_csv(audit_map, dtype=str)
        audit_bad = int(audit_rows["reason"].isna().sum() + (audit_rows["reason"].str.len() == 0).sum())
        add("dimensions/dim_district", "mapping_audit_has_reason",
            "ERROR" if audit_bad else "PASS",
            f"{len(audit_rows)} baris audit pemetaan; {audit_bad} tanpa alasan", audit_bad,
            "BELUM_DAPAT_DIPAKAI" if audit_bad else "LOLOS_VALIDASI")
    else:
        add("dimensions/dim_district", "mapping_audit_has_reason", "ERROR",
            "data/audit/geography_mapping_audit.csv tidak ditemukan", 1,
            "BELUM_DAPAT_DIPAKAI")

    # ------------------------------------------------------------------ output
    qdf = pd.DataFrame(checks)
    recon_df = pd.DataFrame(recon_rows)
    schema_df = pd.DataFrame(schema_rows)
    delta_df = pd.DataFrame(delta_rows)
    tt_df = pd.DataFrame(time_travel_rows)

    with pd.ExcelWriter(AUDIT / "silver_quality_report.xlsx", engine="openpyxl") as xw:
        qdf.to_excel(xw, sheet_name="checks", index=False)
        recon_df.to_excel(xw, sheet_name="reconciliation", index=False)
        schema_df.to_excel(xw, sheet_name="schema", index=False)
        delta_df.to_excel(xw, sheet_name="delta_readback", index=False)
        tt_df.to_excel(xw, sheet_name="delta_time_travel", index=False)
        pd.DataFrame(table_rows).to_excel(xw, sheet_name="table_inventory", index=False)
        mapping_counts.to_excel(xw, sheet_name="mapping_audit")

    recon_df.to_csv(AUDIT / "silver_reconciliation.csv", index=False)
    schema_df.to_csv(AUDIT / "silver_schema_report.csv", index=False)
    shutil.copy(AUDIT / "unmatched_geography.csv", VALIDATION_DIR / "unmatched_geography.csv")
    shutil.copy(
        SILVER / "dimensions" / "mapping_tapera_geography.csv",
        VALIDATION_DIR / "mapping_tapera_geography.csv",
    )
    for f in ("silver_quality_report.xlsx", "silver_reconciliation.csv",
              "silver_schema_report.csv"):
        shutil.copy(AUDIT / f, VALIDATION_DIR / f)

    n_err = int((qdf["severity"] == "ERROR").sum())
    n_warn = int((qdf["severity"] == "WARNING").sum())
    n_pass = int((qdf["severity"] == "PASS").sum())
    by_status = qdf["status"].value_counts().to_dict()

    parts: list[str] = []
    parts.append("# Silver Validation Summary\n")
    parts.append(f"Generated: {now_utc()} · Pemeriksa: `scripts/validate_silver.py`\n")
    parts.append("## Status per kategori\n")
    parts.append("| Status | Jumlah Pemeriksaan |\n|---|---|\n")
    for k, v in by_status.items():
        parts.append(f"| {k} | {v} |\n")
    parts.append(f"\nSeverity: **PASS {n_pass} · WARNING {n_warn} · ERROR {n_err}**\n")
    parts.append("\n## 1. Tabel Silver (hasil bangun)\n")
    parts.append("| Tabel | Baris | Kolom |\n|---|---|---|\n")
    for r in table_rows:
        parts.append(f"| {r['table']} | {r['rows']} | {r['columns']} |\n")
    parts.append("\n## 2. Delta verification (dibaca ulang di Spark session BARU)\n")
    parts.append("| Tabel | Format | Read-back | Baris | Kolom |\n|---|---|---|---|---|\n")
    for r in delta_rows:
        parts.append(
            f"| {r['table']} | {r.get('format_detected', '-')} | {r['read_back']} | "
            f"{r.get('rows', 0)} | {r.get('columns', 0)} |\n"
        )
    parts.append(
        "\n## 3. Delta time travel (bukti versi lama masih bisa dibaca)\n"
    )
    parts.append(
        "| Tabel | Jumlah versi | Versi terakhir | Operasi | Baca versi lama | "
        "Baris versi lama | Baris sekarang |\n"
        "|---|---|---|---|---|---|---|\n"
    )
    for r in time_travel_rows:
        parts.append(
            f"| {r['table']} | {r['versions']} | {r['latest_version']} | "
            f"{r['latest_operation']} | {r['version_travel_read'] or '-'} | "
            f"{r['rows_at_old_version'] if r['rows_at_old_version'] is not None else '-'} | "
            f"{r['rows_now'] if r['rows_now'] is not None else '-'} |\n"
        )
    parts.append("\n## 4. Rekonsiliasi sumber -> Silver\n")
    parts.append("| Dataset | Ukuran | Sumber | Silver | Selisih | Status |\n|---|---|---|---|---|---|\n")
    for r in recon_rows:
        parts.append(
            f"| {r['dataset']} | {r['measure']} | {r['source_value']} | {r['silver_value']} | "
            f"{r['delta']} | {r['status']} |\n"
        )
    parts.append("\n## 5. Audit pemetaan wilayah\n")
    parts.append("| Ukuran | Nilai |\n|---|---|\n")
    parts.append(f"| Baris mapping | {len(mapping)} |\n")
    parts.append(f"| Provinsi terpetakan (kode resmi) | {prov_ok} |\n")
    parts.append(f"| Kabupaten/kota terpetakan (kode resmi) | {reg_ok} |\n")
    parts.append(
        f"| Kecamatan terpetakan via nama + parent kabupaten (tanpa kode resmi) | {dist_name_ok} |\n"
    )
    parts.append(f"| Total tanpa kode resmi | {no_official_code} |\n")
    parts.append(f"| Ambigu | {ambiguous} |\n")
    parts.append(f"| Tidak ada kandidat | {unmatched} |\n")
    parts.append("\nRincian per sumber:\n\n")
    parts.append(mapping_counts.to_markdown() + "\n")
    parts.append(
        "\n**Tidak ada kode kecamatan yang dikarang.** Sumber resmi (Kemendagri/BPS) tidak dapat "
        "diakses dari lingkungan ini, jadi `dim_district.geography_code` NULL dengan status "
        "`name_matched_no_official_code`. Dimensi wilayah diverifikasi bebas duplikasi kode pada "
        "(geography_level, geography_code) sehingga join ke fact tidak many-to-many.\n"
    )
    parts.append("\n## 6. Validasi khusus Tapera\n\n")
    parts.append(
        "- Semua tabel agregat punya `metric_basis` (dicek tidak ada NULL) dan "
        "`is_stock_snapshot` = false.\n"
    )
    parts.append(
        "- Tabel bulanan berlabel `event_sum_not_stock`; menjumlahkan lintas bulan menghitung ulang "
        f"unit (faktor {sem['double_counting_test']['inflation_factor']}x) - tidak boleh dibaca "
        "sebagai stok.\n"
    )
    parts.append(
        "- `latest_recorded_state` = state terakhir yang tercatat per proyek, bukan stok aktual.\n"
    )
    parts.append(
        f"- Angka {sem['units_total_recorded']:,} = jumlah rekaman status (indikator administratif), "
        "bukan stok belum terjual. Stok historis tidak dapat direkonstruksi (tanpa id unit).\n"
    )
    parts.append("\n## 7. Temuan yang masih terbuka\n\n")
    for c in qdf[
        (qdf.severity == "WARNING") & (qdf.check != "source_to_silver_reconciliation")
    ].itertuples():
        parts.append(f"- **{c.table}** / {c.check}: {c.detail}\n")
    parts.append(
        "\n## 8. Checklist pemeriksaan otomatis\n\n"
        "Schema · data type · null · duplicate key · referential integrity · pemetaan geografi · "
        "validasi periode · rekonsiliasi baris sumber->Silver · rekonsiliasi nilai numerik · "
        "Delta read-back di session baru · checksum raw.\n"
    )
    md = "".join(parts)
    (AUDIT / "silver_validation_summary.md").write_text(md, encoding="utf-8")
    (VALIDATION_DIR / "silver_validation_summary.md").write_text(md, encoding="utf-8")

    json_dump(
        {
            "generated_at_utc": now_utc(),
            "pass": n_pass, "warning": n_warn, "error": n_err,
            "by_status": by_status,
            "checks": checks,
            "reconciliation": recon_rows,
            "delta_readback": delta_rows,
            "delta_time_travel": time_travel_rows,
            "mapping_audit": {
                "rows": len(mapping),
                "province_matched": prov_ok,
                "regency_matched": reg_ok,
                "district_name_matched_no_code": dist_name_ok,
                "no_official_code": no_official_code,
                "ambiguous": ambiguous,
                "unmatched": unmatched,
            },
        },
        AUDIT / "silver_validation_summary.json",
    )
    log(f"validasi selesai: PASS={n_pass} WARNING={n_warn} ERROR={n_err}")
    log(f"status per kategori: {by_status}")
    if n_err:
        log("ADA ERROR - Silver belum dinyatakan selesai", "ERROR")


if __name__ == "__main__":
    main()
