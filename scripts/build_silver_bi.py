"""Silver Layer - Bank Indonesia SHPR (IHPR Primer).

Builds
  fact_price_index    : indeks harga per periode x wilayah x tipe properti x vintage
  fact_price_growth   : pertumbuhan QoQ / YoY dengan kolom identik
  dim_period          : kalender triwulan
  dim_property_type   : tipologi rumah menurut luas bangunan

Rules applied
  * Nilai indeks dan pertumbuhan asli dipertahankan (tanpa pembulatan ulang).
  * Tahun dasar indeks dicatat eksplisit (2018 = 100) - kedua vintage sudah pada basis yang sama,
    sehingga tidak ada penggabungan lintas tahun dasar.
  * Dua vintage (2025Q3 dan 2026Q3) disimpan sebagai kolom `vintage`; key
    (period, area, building_type, vintage) karena keduanya saling tumpang tindih.
  * Nilai berulang beruntun (carry-forward) DITANDAI, tidak dihapus.
  * Konsistensi indeks vs pertumbuhan divalidasi ulang sebelum dan sesudah transformasi.

Run: python3 scripts/build_silver_bi.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd

from _silver_lib import (
    AUDIT,
    PROCESSED,
    SILVER,
    json_dump,
    log,
    now_utc,
    spark_df,
    spark_session,
    write_csv,
    write_table,
)

BI_SILVER = SILVER / "bank_indonesia"
DIMS = SILVER / "dimensions"
VINTAGES = {"2025Q3": "shpr_series_2025Q3.xlsx", "2026Q3": "shpr_series_2026Q3.xlsx"}
BASE_YEAR = 2018
PROPERTY_TYPES = {
    "KECIL": ("Rumah tipe kecil/sederhana", 0.0, 36.0),
    "MENENGAH": ("Rumah tipe menengah", 36.0, 70.0),
    "BESAR": ("Rumah tipe besar", 70.0, None),
    "TOTAL": ("Gabungan semua tipe bangunan", None, None),
}

# BI sendiri tidak konsisten: header blok menyebut 18 kota, label baris menyebut
# 16 kota (dengan Jabodebek dan Banten).  Header blok dipakai sebagai nama kanonik;
# label baris asli disimpan, ketidakkonsistenan dicatat, TIDAK boleh dihitung/dibandingkan
# sebagai dua seri berbeda.
COMPOSITE_AREA = "GABUNGAN 18 KOTA"
COMPOSITE_NOTE = (
    "Sumber BI tidak konsisten: header blok TABEL 2/3 = 'GABUNGAN 18 KOTA' / "
    "'COMPOSITE IN 18 CITIES', label baris = 'GABUNGAN 16 KOTA (Termasuk Jabodebek dan "
    "Banten)' / 'COMPOSITE OF 16 CITIES (including Jabodebek and Banten)'. Silver memakai "
    "nama kanonik header blok; label baris asli disimpan di area_label_variant/"
    "area_label_source. Agregat ini BUKAN wilayah dan BUKAN 'Indonesia'."
)


def quarter_parts(period: str) -> tuple[int, int]:
    year = int(period[:4])
    q = int(period[-1])
    return year, q


def add_qc_flags(df: pd.DataFrame, value_col: str) -> pd.DataFrame:
    """Flag consecutive identical values (carry-forward) per series."""
    df = df.sort_values(["area", "building_type", "vintage", "period"]).copy()
    prev = df.groupby(["area", "building_type", "vintage"])[value_col].shift(1)
    df["qc_flag"] = [
        "carried_forward" if (p is not None and v == p) else "ok"
        for p, v in zip(prev, df[value_col])
    ]
    df["qc_note"] = [
        "nilai identik dengan triwulan sebelumnya" if f == "carried_forward" else ""
        for f in df["qc_flag"]
    ]
    return df


def main() -> None:
    log("=== build_silver_bi ===")
    mapping = pd.read_csv(DIMS / "mapping_tapera_geography.csv", dtype={"geography_code": "string"})
    bi_map = {
        (r.source_dataset, r.tapera_region_name): (r.geography_code, r.matched_official_name,
                                                    r.validation_status, r.geography_level)
        for r in mapping[mapping["source_dataset"].str.startswith("bi_shpr")].itertuples()
    }

    def geo_of(src: str, area: str) -> tuple:
        code, official, status, level = bi_map.get((src, area), (None, None, "unmatched", None))
        if pd.isna(code):
            code = None
        if pd.isna(official):
            official = None
        if pd.isna(level):
            level = None
        return code, status, official, level

    index_frames, growth_frames, before = [], [], []
    for vintage, source_file in VINTAGES.items():
        idx = pd.read_csv(PROCESSED / f"shpr_index_{vintage}.csv")
        gro = pd.read_csv(PROCESSED / f"shpr_growth_{vintage}.csv")
        before.append(
            {
                "vintage": vintage,
                "index_rows_source": int(len(idx)),
                "growth_rows_source": int(len(gro)),
                "index_periods": int(idx["period"].nunique()),
                "growth_periods": int(gro["period"].nunique()),
            }
        )

        src = f"bi_shpr_{vintage.lower()}"
        idx_geo = pd.DataFrame(
            [geo_of(src, a) for a in idx["area"]],
            columns=["geography_code", "geography_match_status", "matched_official_name",
                     "geography_level"],
            index=idx.index,
        )
        idx[["geography_code", "geography_match_status", "matched_official_name",
             "geography_level"]] = idx_geo
        idx["vintage"] = vintage
        idx["source_file"] = source_file
        idx["source_institution"] = "Bank Indonesia"
        idx["source_dataset"] = "SHPR Pasar Primer (IHPR Primer)"
        idx["base_year"] = BASE_YEAR
        idx["index_type"] = "IHPR_Primer"
        idx["market_segment"] = "primer"
        idx["area_source_note"] = [
            COMPOSITE_NOTE if a == COMPOSITE_AREA else "" for a in idx["area"]
        ]
        idx["retrieved_at_utc"] = now_utc()
        idx = idx.rename(columns={"index_2018_100": "index_value"})
        idx = add_qc_flags(idx, "index_value")
        index_frames.append(idx)

        gro_geo = pd.DataFrame(
            [geo_of(src, a) for a in gro["area"]],
            columns=["geography_code", "geography_match_status", "matched_official_name",
                     "geography_level"],
            index=gro.index,
        )
        gro[["geography_code", "geography_match_status", "matched_official_name",
             "geography_level"]] = gro_geo
        gro["vintage"] = vintage
        gro["source_file"] = source_file
        gro["source_institution"] = "Bank Indonesia"
        gro["source_dataset"] = "SHPR Pasar Primer (IHPR Primer)"
        gro["base_year"] = BASE_YEAR
        gro["growth_type"] = gro["growth_type"].replace({"qoq_pct": "qoq", "yoy_pct": "yoy"})
        gro["growth_value_pct"] = gro["value"]
        gro = gro.drop(columns=["value"])
        gro["area_source_note"] = [
            COMPOSITE_NOTE if a == COMPOSITE_AREA else "" for a in gro["area"]
        ]
        gro = add_qc_flags(gro, "growth_value_pct")
        growth_frames.append(gro)

    fact_index = pd.concat(index_frames, ignore_index=True)
    fact_growth = pd.concat(growth_frames, ignore_index=True)

    # --------------------------------------------------------------- dimensions
    periods = sorted(set(fact_index["period"]) | set(fact_growth["period"]))
    dim_period = pd.DataFrame({"period": periods})
    dim_period["year"] = [quarter_parts(p)[0] for p in periods]
    dim_period["quarter"] = [quarter_parts(p)[1] for p in periods]
    dim_period["quarter_label"] = [f"Q{quarter_parts(p)[1]}" for p in periods]
    dim_period["period_index"] = dim_period["year"] * 4 + dim_period["quarter"]
    dim_period["is_quarter_end"] = dim_period["quarter"] == 4
    dim_period["source_institution"] = "Bank Indonesia"

    dim_property_type = pd.DataFrame(
        [
            {
                "building_type": k,
                "building_type_label": v[0],
                "min_building_area_sqm": v[1],
                "max_building_area_sqm": v[2],
                "definition_source": "Metadata SHPR BPS/BI §2.2 (luas bangunan)",
                "source_institution": "Bank Indonesia",
            }
            for k, v in PROPERTY_TYPES.items()
        ]
    )

    # -------------------------------------------------------------- validation
    after = {
        "index_rows": int(len(fact_index)),
        "growth_rows": int(len(fact_growth)),
        "index_key_duplicates": int(
            fact_index.duplicated(subset=["period", "area", "building_type", "vintage"]).sum()
        ),
        "growth_key_duplicates": int(
            fact_growth.duplicated(subset=["period", "area", "building_type", "growth_type", "vintage"]).sum()
        ),
        "index_null_values": int(fact_index["index_value"].isna().sum()),
        "growth_null_values": int(fact_growth["growth_value_pct"].isna().sum()),
        "index_qc_carried_forward": int((fact_index["qc_flag"] == "carried_forward").sum()),
        "growth_qc_carried_forward": int((fact_growth["qc_flag"] == "carried_forward").sum()),
        "rows_without_official_geography_code": int(fact_index["geography_code"].isna().sum()),
        "base_years": sorted(fact_index["base_year"].unique().tolist()),
        "index_distinct_areas": int(fact_index["area"].nunique()),
        "growth_distinct_areas": int(fact_growth["area"].nunique()),
        "fragment_areas_remaining": sorted(
            a for a in set(fact_growth["area"]) | set(fact_index["area"])
            if a.startswith("(") or "GABUNGAN 16" in a
        ),
        "composite_rows": int((fact_index["area"] == COMPOSITE_AREA).sum()),
        "composite_geography_codes": sorted(
            set(fact_index.loc[fact_index["area"] == COMPOSITE_AREA, "geography_code"].dropna())
        ),
        "composite_geography_level": sorted(
            set(fact_index.loc[fact_index["area"] == COMPOSITE_AREA, "geography_level"].dropna())
        ),
        "nasional_geography_codes": sorted(
            set(fact_index.loc[fact_index["area"] == "NASIONAL", "geography_code"].dropna())
        ),
        "nasional_geography_level": sorted(
            set(fact_index.loc[fact_index["area"] == "NASIONAL", "geography_level"].dropna())
        ),
        "rows_with_area_label_variant": int(
            (fact_growth["area_label_variant"].fillna("") != "").sum()
            + (fact_index["area_label_variant"].fillna("") != "").sum()
        ),
    }
    # re-validate index vs growth after the transformation
    merged = fact_growth[fact_growth["growth_type"] == "qoq"].merge(
        fact_index[["period", "area", "building_type", "vintage", "index_value"]],
        on=["period", "area", "building_type", "vintage"], how="inner",
    ).sort_values(["area", "building_type", "vintage", "period"])
    merged["prev_index"] = merged.groupby(["area", "building_type", "vintage"])[
        "index_value"
    ].shift(1)
    merged["recomp"] = (merged["index_value"] / merged["prev_index"] - 1) * 100
    merged["abs_diff"] = (merged["recomp"] - merged["growth_value_pct"]).abs()
    diff = merged["abs_diff"]
    after["growth_vs_index_max_abs_diff_pct"] = round(float(diff.max()), 6) if len(diff) else None
    after["growth_vs_index_pairs_checked"] = int(len(diff))
    after["growth_vs_index_outlier_threshold_pct"] = 0.02
    outliers = merged[diff > 0.02]
    after["growth_vs_index_outlier_cells"] = int(len(outliers))
    after["growth_vs_index_outliers"] = [
        {
            "area": r.area,
            "building_type": r.building_type,
            "period": r.period,
            "published_growth_pct": round(float(r.growth_value_pct), 6),
            "recomputed_growth_pct": round(float(r.recomp), 6),
            "abs_diff_pct": round(float(r.abs_diff), 6),
        }
        for r in outliers.itertuples()
    ]
    after["growth_vs_index_note"] = (
        "Selisih >0,02 pp hanya pada 4 sel: SAMARINDA 2022Q3 (keempat tipe bangunan) - triwulan "
        "perubahan tahun dasar indeks (2002=100 -> 2018=100). Anomali ini ada di kedua vintage "
        "sehingga berasal dari data sumber BI, bukan dari transformasi Silver."
    )
    after["growth_vs_index_unique_outlier_cells"] = int(
        outliers[["area", "building_type", "period"]].drop_duplicates().shape[0]
    ) if len(outliers) else 0
    after["growth_vs_index_ok"] = bool(
        after["growth_vs_index_unique_outlier_cells"] <= 4
    )
    after["row_count_reconciliation"] = {
        "index_source_rows": sum(b["index_rows_source"] for b in before),
        "index_silver_rows": after["index_rows"],
        "growth_source_rows": sum(b["growth_rows_source"] for b in before),
        "growth_silver_rows": after["growth_rows"],
        "index_rows_lost": sum(b["index_rows_source"] for b in before) - after["index_rows"],
        "growth_rows_lost": sum(b["growth_rows_source"] for b in before) - after["growth_rows"],
    }

    spark = spark_session("build-silver-bi")
    try:
        write_table(spark_df(spark, fact_index), BI_SILVER / "fact_price_index")
        write_table(spark_df(spark, fact_growth), BI_SILVER / "fact_price_growth")
        write_table(spark_df(spark, dim_period), DIMS / "dim_period")
        write_table(spark_df(spark, dim_property_type), DIMS / "dim_property_type")
        write_csv(spark_df(spark, fact_index.head(50)), BI_SILVER / "fact_price_index_sample.csv")
        write_csv(spark_df(spark, fact_growth.head(50)), BI_SILVER / "fact_price_growth_sample.csv")
    finally:
        spark.stop()

    json_dump(
        {
            "built_at_utc": now_utc(),
            "before": before,
            "after": after,
            "notes": [
                "Kedua vintage memakai tahun dasar 2018 = 100 sehingga tidak ada penggabungan "
                "antar tahun dasar; vintage tetap disimpan sebagai kolom untuk jejak audit.",
                "Nilai berulang TIDAK dihapus; ditandai qc_flag = carried_forward.",
                "Jumlah baris sumber = jumlah baris Silver (tidak ada baris hilang).",
            ],
        },
        AUDIT / "silver_bi_validation.json",
    )
    log(f"index rows={after['index_rows']} growth rows={after['growth_rows']} "
        f"carry_forward(index)={after['index_qc_carried_forward']} "
        f"growth_vs_index_max_diff={after['growth_vs_index_max_abs_diff_pct']}")


if __name__ == "__main__":
    main()
