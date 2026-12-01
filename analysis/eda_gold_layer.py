"""Eksplorasi dan Analisis Data (EDA) Layer Gold untuk Anggota 2.

Menjalankan profiling menyeluruh pada 10 tabel Parquet di `data/gold/parquet/`
dengan mematuhi seluruh aturan kontrak data di `docs/anggota_2_data_handoff.md`:
- Tidak menjumlahkan / merata-ratakan `index_value` antar kota.
- Tidak menggabungkan 2 vintage (`2025Q3` & `2026Q3`).
- Memisahkan `backlog_1` dan `backlog_2`, serta tidak mengubah NULL menjadi 0.
- Memperlakukan `gold_supply_project_latest` sebagai status terakhir tercatat
  per proyek (BUKAN stok rumah).
- Memfilter NULL dan `is_official_code=True` sebelum join ke `dim_geo`.

Keluaran:
- `analysis/eda_summary.json` (ringkasan terstruktur untuk referensi Tahap 2-4)
- Ringkasan terformat di stdout.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PARQUET_DIR = ROOT / "data" / "gold" / "parquet"
OUT_JSON = ROOT / "analysis" / "outputs" / "eda_summary.json"

TABLES = [
    "dim_geo",
    "dim_period",
    "dim_wilayah_successor",
    "gold_price_index",
    "gold_price_growth",
    "gold_housing_backlog",
    "gold_housing_condition",
    "gold_socioeconomic",
    "gold_supply_project_latest",
    "gold_geography_exceptions",
]


def to_native(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {str(k): to_native(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [to_native(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        if np.isnan(obj) or np.isinf(obj):
            return None
        return round(float(obj), 4)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if pd.isna(obj):
        return None
    return obj


def load_tables() -> dict[str, pd.DataFrame]:
    dfs = {}
    for name in TABLES:
        path = PARQUET_DIR / f"{name}.parquet"
        dfs[name] = pd.read_parquet(path)
    return dfs


def section_inventory(dfs: dict[str, pd.DataFrame]) -> list[dict]:
    items = []
    for name in TABLES:
        df = dfs[name]
        p = PARQUET_DIR / f"{name}.parquet"
        null_cols = {
            c: int(df[c].isna().sum())
            for c in df.columns
            if df[c].isna().sum() > 0
        }
        dec = (
            sorted(df["decision_status"].dropna().unique().tolist())
            if "decision_status" in df.columns
            else []
        )
        items.append(
            {
                "table": name,
                "rows": int(len(df)),
                "cols": int(len(df.columns)),
                "size_kb": round(p.stat().st_size / 1024, 2),
                "decision_status": dec,
                "null_columns": null_cols,
            }
        )
    return items


def section_dimensions(dfs: dict[str, pd.DataFrame]) -> dict:
    geo = dfs["dim_geo"]
    per = dfs["dim_period"]
    succ = dfs["dim_wilayah_successor"]
    exc = dfs["gold_geography_exceptions"]

    geo_by_level = (
        geo.groupby("geography_level")
        .agg(
            rows=("geo_key", "count"),
            official_code=("is_official_code", "sum"),
            join_eligible=("join_eligible", "sum"),
            code_null=("geography_code", lambda s: int(s.isna().sum())),
        )
        .reset_index()
        .to_dict(orient="records")
    )

    period_summary = []
    for ptype, grp in per.groupby("period_type"):
        keys = sorted(grp["period_key"].tolist())
        period_summary.append(
            {
                "period_type": ptype,
                "count": int(len(grp)),
                "min_key": keys[0],
                "max_key": keys[-1],
                "sources": sorted(grp["source_institution"].dropna().unique().tolist()),
            }
        )

    exc_rows = exc[
        [
            "source_table",
            "exception_type",
            "raw_region_name",
            "source_vintage",
            "affected_row_count",
        ]
    ].to_dict(orient="records")

    return {
        "dim_geo_by_level": geo_by_level,
        "dim_geo_validation_status": geo["validation_status"].value_counts().to_dict(),
        "dim_period_summary": period_summary,
        "dim_wilayah_successor_rows": int(len(succ)),
        "dim_wilayah_successor_types": succ["jenis_perubahan"].value_counts().to_dict(),
        "exceptions_count": int(len(exc)),
        "exceptions_total_affected_rows": int(exc["affected_row_count"].sum()),
        "exceptions_rows": exc_rows,
    }


def section_price(dfs: dict[str, pd.DataFrame]) -> dict:
    idx = dfs["gold_price_index"]
    gro = dfs["gold_price_growth"]

    # Distribusi vintage & series_type
    idx_vintage_series = (
        idx.groupby(["vintage", "series_type"]).size().unstack(fill_value=0).to_dict()
    )
    gro_vintage_series = (
        gro.groupby(["vintage", "series_type", "growth_type"])
        .size()
        .reset_index(name="rows")
        .to_dict(orient="records")
    )

    # Nasional TOTAL vintage 2026Q3
    nat_26 = idx[
        (idx["area"] == "NASIONAL")
        & (idx["building_type"] == "TOTAL")
        & (idx["vintage"] == "2026Q3")
    ].sort_values("period")

    nat_by_type_latest = (
        idx[
            (idx["area"] == "NASIONAL")
            & (idx["vintage"] == "2026Q3")
            & (idx["period"] == "2026Q3")
        ][["building_type", "building_type_label", "index_value", "qc_flag"]]
        .sort_values("building_type")
        .to_dict(orient="records")
    )

    # 17 Kota BI pada 2026Q3 TOTAL vintage 2026Q3
    cities_26 = idx[
        (idx["vintage"] == "2026Q3")
        & (idx["series_type"] == "city")
        & (idx["building_type"] == "TOTAL")
    ]
    city_periods = (
        cities_26.groupby("area")["period"]
        .agg(["count", "min", "max"])
        .reset_index()
        .to_dict(orient="records")
    )
    cities_latest = (
        cities_26[cities_26["period"] == "2026Q3"][
            ["area", "geography_code", "geography_name", "index_value", "qc_flag"]
        ]
        .sort_values("index_value", ascending=False)
        .to_dict(orient="records")
    )

    # Multi-city aggregates di index vs growth
    agg_idx = (
        idx[(idx["vintage"] == "2026Q3") & (idx["series_type"] == "multi_city_aggregate")][
            ["area", "period", "building_type", "index_value"]
        ]
        .groupby("area")
        .agg(rows=("index_value", "count"), min_period=("period", "min"), max_period=("period", "max"))
        .reset_index()
        .to_dict(orient="records")
    )
    agg_gro = (
        gro[(gro["vintage"] == "2026Q3") & (gro["series_type"] == "multi_city_aggregate")][
            ["area", "area_label_variant", "period", "growth_type"]
        ]
        .groupby(["area", "growth_type"], dropna=False)
        .agg(rows=("period", "count"), min_period=("period", "min"), max_period=("period", "max"))
        .reset_index()
        .to_dict(orient="records")
    )

    # Perbandingan vintage 2025Q3 vs 2026Q3 untuk kota yg tersedia
    cities_v25 = sorted(
        idx[(idx["vintage"] == "2025Q3") & (idx["series_type"] == "city")]["area"].unique().tolist()
    )
    cities_v26 = sorted(
        idx[(idx["vintage"] == "2026Q3") & (idx["series_type"] == "city")]["area"].unique().tolist()
    )
    overlap_nat = (
        idx[
            (idx["area"] == "NASIONAL")
            & (idx["building_type"] == "TOTAL")
            & (idx["period"] == "2025Q3")
        ][["vintage", "index_value", "qc_flag"]]
        .to_dict(orient="records")
    )

    # Pertumbuhan harga 2026Q3 (YoY & QoQ) untuk kota TOTAL vintage 2026Q3
    gro_city_latest_yoy = (
        gro[
            (gro["vintage"] == "2026Q3")
            & (gro["series_type"] == "city")
            & (gro["building_type"] == "TOTAL")
            & (gro["period"] == "2026Q3")
            & (gro["growth_type"] == "yoy")
        ][
            [
                "area",
                "geography_code",
                "growth_value_pct",
                "growth_recomputed_pct",
                "delta_pp",
                "qc_flag",
                "anomaly_flag",
            ]
        ]
        .sort_values("growth_value_pct", ascending=False)
        .to_dict(orient="records")
    )
    gro_city_latest_qoq = (
        gro[
            (gro["vintage"] == "2026Q3")
            & (gro["series_type"] == "city")
            & (gro["building_type"] == "TOTAL")
            & (gro["period"] == "2026Q3")
            & (gro["growth_type"] == "qoq")
        ][
            [
                "area",
                "geography_code",
                "growth_value_pct",
                "qc_flag",
                "anomaly_flag",
            ]
        ]
        .sort_values("growth_value_pct", ascending=False)
        .to_dict(orient="records")
    )

    # Anomali & QC flags
    anomalies = gro[gro["anomaly_flag"] != "none"]
    anom_summary = (
        anomalies.groupby(["area", "vintage", "growth_type", "period", "anomaly_flag"])
        .size()
        .reset_index(name="rows")
        .to_dict(orient="records")
    )

    idx_qc = idx.groupby(["vintage", "qc_flag"]).size().reset_index(name="rows").to_dict(orient="records")
    gro_qc = gro.groupby(["vintage", "qc_flag"]).size().reset_index(name="rows").to_dict(orient="records")

    # Carried forward per kota di vintage 2026Q3 (index)
    cf_cities = (
        idx[(idx["vintage"] == "2026Q3") & (idx["qc_flag"] == "carried_forward")]
        .groupby("area")
        .size()
        .sort_values(ascending=False)
        .to_dict()
    )

    # Cek apakah NASIONAL ada di gold_price_growth
    has_national_in_growth = bool((gro["area"] == "NASIONAL").any())

    return {
        "index_vintage_x_series_type": idx_vintage_series,
        "growth_vintage_x_series_x_type": gro_vintage_series,
        "has_national_in_growth": has_national_in_growth,
        "national_total_2026Q3_series": {
            "count": int(len(nat_26)),
            "first_period": nat_26.iloc[0]["period"],
            "first_value": float(nat_26.iloc[0]["index_value"]),
            "last_period": nat_26.iloc[-1]["period"],
            "last_value": float(nat_26.iloc[-1]["index_value"]),
            "min_value": float(nat_26["index_value"].min()),
            "max_value": float(nat_26["index_value"].max()),
            "cumulative_change_pct_from_first": round(
                (nat_26.iloc[-1]["index_value"] / nat_26.iloc[0]["index_value"] - 1) * 100, 2
            ),
            "yearly_q3_snapshots": nat_26[nat_26["quarter"] == 3][["period", "index_value"]].to_dict(
                orient="records"
            ),
        },
        "national_latest_by_building_type": nat_by_type_latest,
        "cities_count_v2025Q3": len(cities_v25),
        "cities_count_v2026Q3": len(cities_v26),
        "cities_only_in_v2025Q3": sorted(set(cities_v25) - set(cities_v26)),
        "cities_only_in_v2026Q3": sorted(set(cities_v26) - set(cities_v25)),
        "overlap_national_2025Q3_comparison": overlap_nat,
        "cities_2026Q3_total_ranking": cities_latest,
        "cities_2026Q3_period_coverage": city_periods,
        "multi_city_aggregates_index": agg_idx,
        "multi_city_aggregates_growth": agg_gro,
        "growth_2026Q3_total_yoy_ranking": gro_city_latest_yoy,
        "growth_2026Q3_total_qoq_ranking": gro_city_latest_qoq,
        "anomalies_total_rows": int(len(anomalies)),
        "anomalies_breakdown": anom_summary,
        "anomalies_forecasting_eligible_false": int((~gro["is_forecasting_eligible"]).sum()),
        "index_qc_flags": idx_qc,
        "growth_qc_flags": gro_qc,
        "index_v2026Q3_carried_forward_by_area": cf_cities,
        "growth_delta_pp_nonzero_rows": int((gro["delta_pp"].notna() & (gro["delta_pp"] != 0)).sum()),
        "growth_recomputed_null_rows": int(gro["growth_recomputed_pct"].isna().sum()),
    }


def section_backlog(dfs: dict[str, pd.DataFrame]) -> dict:
    bl = dfs["gold_housing_backlog"]

    level_year_type = (
        bl.groupby(["geography_level", "observation_year", "backlog_type"])
        .agg(
            rows=("backlog_key", "count"),
            null_pct=("backlog_pct", lambda s: int(s.isna().sum())),
            null_hh=("backlog_households_thousand", lambda s: int(s.isna().sum())),
            join_eligible=("join_eligible", "sum"),
        )
        .reset_index()
        .to_dict(orient="records")
    )

    national = (
        bl[bl["is_national_aggregate"]][
            [
                "geography_level",
                "geography_name",
                "observation_year",
                "backlog_type",
                "backlog_pct",
                "backlog_households_thousand",
            ]
        ]
        .sort_values(["backlog_type", "observation_year"])
        .to_dict(orient="records")
    )

    # Top/Bottom Provinsi 2026 per backlog_type (excluding national aggregate)
    prov_26 = bl[
        (bl["geography_level"] == "province")
        & (~bl["is_national_aggregate"])
        & (bl["observation_year"] == 2026)
    ]
    prov_summary = {}
    for btype in ["backlog_1", "backlog_2"]:
        sub = prov_26[prov_26["backlog_type"] == btype].dropna(subset=["backlog_pct"])
        prov_summary[btype] = {
            "count_provinces": int(len(sub)),
            "median_pct": float(sub["backlog_pct"].median()),
            "min_pct": float(sub["backlog_pct"].min()),
            "max_pct": float(sub["backlog_pct"].max()),
            "top5_by_pct": sub.sort_values("backlog_pct", ascending=False)
            .head(5)[["geography_code", "geography_name", "backlog_pct", "backlog_households_thousand"]]
            .to_dict(orient="records"),
            "bottom5_by_pct": sub.sort_values("backlog_pct", ascending=True)
            .head(5)[["geography_code", "geography_name", "backlog_pct", "backlog_households_thousand"]]
            .to_dict(orient="records"),
            "top5_by_households": sub.sort_values("backlog_households_thousand", ascending=False)
            .head(5)[["geography_code", "geography_name", "backlog_pct", "backlog_households_thousand"]]
            .to_dict(orient="records"),
        }

    # Regency 2026 stats
    reg_26 = bl[(bl["geography_level"] == "regency") & (bl["observation_year"] == 2026)]
    reg_summary = {}
    for btype in ["backlog_1", "backlog_2"]:
        sub_all = reg_26[reg_26["backlog_type"] == btype]
        sub_val = sub_all.dropna(subset=["backlog_pct"])
        reg_summary[btype] = {
            "total_rows": int(len(sub_all)),
            "valid_rows": int(len(sub_val)),
            "null_rows": int(sub_all["backlog_pct"].isna().sum()),
            "median_pct": float(sub_val["backlog_pct"].median()),
            "p25_pct": float(sub_val["backlog_pct"].quantile(0.25)),
            "p75_pct": float(sub_val["backlog_pct"].quantile(0.75)),
            "min_pct": float(sub_val["backlog_pct"].min()),
            "max_pct": float(sub_val["backlog_pct"].max()),
            "top5_by_pct": sub_val.sort_values("backlog_pct", ascending=False)
            .head(5)[["geography_code", "geography_name", "backlog_pct", "backlog_households_thousand"]]
            .to_dict(orient="records"),
            "top5_by_households": sub_val.sort_values("backlog_households_thousand", ascending=False)
            .head(5)[["geography_code", "geography_name", "backlog_pct", "backlog_households_thousand"]]
            .to_dict(orient="records"),
        }

    return {
        "breakdown_level_year_type": level_year_type,
        "national_aggregate": national,
        "qc_flags": bl["qc_flag"].value_counts().to_dict(),
        "geography_match_status": bl["geography_match_status"].value_counts().to_dict(),
        "province_2026": prov_summary,
        "regency_2026": reg_summary,
    }


def section_condition(dfs: dict[str, pd.DataFrame]) -> dict:
    hc = dfs["gold_housing_condition"]
    breakdown = (
        hc.groupby(["indicator_code", "geography_level", "observation_year"])
        .agg(
            rows=("condition_key", "count"),
            min_val=("value", "min"),
            median_val=("value", "median"),
            max_val=("value", "max"),
            join_eligible=("join_eligible", "sum"),
        )
        .reset_index()
        .to_dict(orient="records")
    )

    hl_prov = hc[
        (hc["indicator_code"] == "hunian_layak")
        & (hc["geography_level"] == "province")
        & (~hc["is_national_aggregate"])
        & (hc["observation_year"] == 2025)
    ]
    ll_reg = hc[
        (hc["indicator_code"] == "luas_lantai_ge7_2")
        & (hc["geography_level"] == "regency")
        & (hc["observation_year"] == 2025)
    ]
    nat_rows = hc[hc["is_national_aggregate"]][
        ["indicator_code", "geography_level", "geography_name", "observation_year", "value"]
    ].to_dict(orient="records")
    settlement_rows = hc[hc["geography_level"] == "settlement_type"][
        ["indicator_code", "settlement_type", "observation_year", "value", "is_outlier_year"]
    ].to_dict(orient="records")

    return {
        "breakdown": breakdown,
        "national_rows": nat_rows,
        "settlement_type_2019_rows": settlement_rows,
        "hunian_layak_province_2025_top5": hl_prov.sort_values("value", ascending=False)
        .head(5)[["geography_code", "geography_name", "value"]]
        .to_dict(orient="records"),
        "hunian_layak_province_2025_bottom5": hl_prov.sort_values("value", ascending=True)
        .head(5)[["geography_code", "geography_name", "value"]]
        .to_dict(orient="records"),
        "luas_lantai_regency_2025_top5": ll_reg.sort_values("value", ascending=False)
        .head(5)[["geography_code", "geography_name", "value"]]
        .to_dict(orient="records"),
        "luas_lantai_regency_2025_bottom5": ll_reg.sort_values("value", ascending=True)
        .head(5)[["geography_code", "geography_name", "value"]]
        .to_dict(orient="records"),
    }


def section_socioeconomic(dfs: dict[str, pd.DataFrame]) -> dict:
    so = dfs["gold_socioeconomic"]
    breakdown = (
        so.groupby(
            ["panel_id", "indicator_code", "indicator_subcategory", "geography_level", "observation_year", "unit"]
        )
        .agg(rows=("socioeconomic_key", "count"), min_val=("value", "min"), median_val=("value", "median"), max_val=("value", "max"))
        .reset_index()
        .to_dict(orient="records")
    )

    exp_prov = so[
        (so["indicator_code"] == "pengeluaran_per_kapita")
        & (so["geography_level"] == "province")
        & (~so["is_national_aggregate"])
    ]
    exp_nat = so[
        (so["indicator_code"] == "pengeluaran_per_kapita") & (so["is_national_aggregate"])
    ][["geography_name", "observation_year", "value", "unit"]].to_dict(orient="records")

    own_prov = so[
        (so["indicator_code"] == "proporsi_milik_dan_sewa")
        & (so["indicator_subcategory"] == "Milik Sendiri")
        & (so["geography_level"] == "province")
        & (~so["is_national_aggregate"])
    ]
    rent_prov = so[
        (so["indicator_code"] == "proporsi_milik_dan_sewa")
        & (so["indicator_subcategory"] == "Sewa/Kontrak")
        & (so["geography_level"] == "province")
        & (~so["is_national_aggregate"])
    ]
    own_nat = so[
        (so["indicator_code"] == "proporsi_milik_dan_sewa") & (so["is_national_aggregate"])
    ][["geography_name", "indicator_subcategory", "observation_year", "value", "unit"]].to_dict(orient="records")

    # Cross-check korelasi provinsi: pengeluaran_per_kapita (2026) vs backlog_1 (2026), backlog_2 (2026), hunian_layak (2025)
    bl = dfs["gold_housing_backlog"]
    hc = dfs["gold_housing_condition"]
    ep = exp_prov[["geography_code", "geography_name", "value"]].rename(columns={"value": "exp_2026"})
    b1 = bl[
        (bl["geography_level"] == "province")
        & (~bl["is_national_aggregate"])
        & (bl["observation_year"] == 2026)
        & (bl["backlog_type"] == "backlog_1")
        & (bl["geography_code"].notna())
    ][["geography_code", "backlog_pct"]].rename(columns={"backlog_pct": "b1_2026"})
    b2 = bl[
        (bl["geography_level"] == "province")
        & (~bl["is_national_aggregate"])
        & (bl["observation_year"] == 2026)
        & (bl["backlog_type"] == "backlog_2")
        & (bl["geography_code"].notna())
    ][["geography_code", "backlog_pct"]].rename(columns={"backlog_pct": "b2_2026"})
    hl = hc[
        (hc["geography_level"] == "province")
        & (~hc["is_national_aggregate"])
        & (hc["observation_year"] == 2025)
        & (hc["indicator_code"] == "hunian_layak")
        & (hc["geography_code"].notna())
    ][["geography_code", "value"]].rename(columns={"value": "hl_2025"})

    merged = ep.merge(b1, on="geography_code", how="inner").merge(b2, on="geography_code", how="inner").merge(hl, on="geography_code", how="inner")
    corrs = {
        "n_provinces_matched": int(len(merged)),
        "corr_exp2026_vs_backlog1_2026": float(merged["exp_2026"].corr(merged["b1_2026"])),
        "corr_exp2026_vs_backlog2_2026": float(merged["exp_2026"].corr(merged["b2_2026"])),
        "corr_exp2026_vs_hunian_layak_2025": float(merged["exp_2026"].corr(merged["hl_2025"])),
    }

    return {
        "breakdown": breakdown,
        "expenditure_national": exp_nat,
        "expenditure_province_top5": exp_prov.sort_values("value", ascending=False)
        .head(5)[["geography_code", "geography_name", "value"]]
        .to_dict(orient="records"),
        "expenditure_province_bottom5": exp_prov.sort_values("value", ascending=True)
        .head(5)[["geography_code", "geography_name", "value"]]
        .to_dict(orient="records"),
        "ownership_national": own_nat,
        "ownership_milik_sendiri_top5": own_prov.sort_values("value", ascending=False)
        .head(5)[["geography_code", "geography_name", "value"]]
        .to_dict(orient="records"),
        "ownership_sewa_kontrak_top5": rent_prov.sort_values("value", ascending=False)
        .head(5)[["geography_code", "geography_name", "value"]]
        .to_dict(orient="records"),
        "province_exploratory_correlations": corrs,
    }


def section_supply(dfs: dict[str, pd.DataFrame]) -> dict:
    sup = dfs["gold_supply_project_latest"]

    by_prov = (
        sup.groupby(["province_code", "provinsi"])
        .agg(
            projects=("supply_project_latest_key", "count"),
            developers=("pengembang", "nunique"),
            latest_state_as_of=("state_as_of", "max"),
            earliest_state_as_of=("state_as_of", "min"),
            stale_projects=("is_stale", "sum"),
        )
        .reset_index()
        .sort_values("projects", ascending=False)
    )

    sup_valid_reg = sup[sup["regency_code"].notna()]
    by_reg = (
        sup_valid_reg.groupby(["regency_code", "kabupaten", "provinsi"])
        .agg(
            projects=("supply_project_latest_key", "count"),
            developers=("pengembang", "nunique"),
            latest_state_as_of=("state_as_of", "max"),
        )
        .reset_index()
        .sort_values("projects", ascending=False)
    )

    by_dev = (
        sup.groupby("pengembang")
        .agg(
            projects=("supply_project_latest_key", "count"),
            provinces=("provinsi", "nunique"),
            latest_state_as_of=("state_as_of", "max"),
        )
        .reset_index()
        .sort_values("projects", ascending=False)
    )

    null_reg = (
        sup[sup["regency_code"].isna()]
        .groupby(["provinsi", "kabupaten"])
        .size()
        .reset_index(name="rows")
        .to_dict(orient="records")
    )

    return {
        "total_projects_recorded": int(len(sup)),
        "unique_developers": int(sup["pengembang"].nunique()),
        "unique_provinces": int(sup["province_code"].nunique()),
        "unique_regencies_with_code": int(sup_valid_reg["regency_code"].nunique()),
        "regency_code_null_rows": int(sup["regency_code"].isna().sum()),
        "regency_code_null_detail": null_reg,
        "regency_code_source": sup["regency_code_source"].value_counts().to_dict(),
        "tipe_rumah": sup["tipe_rumah"].value_counts().to_dict(),
        "asosiasi_null_rows": int(sup["asosiasi"].isna().sum()),
        "asosiasi_top8": sup["asosiasi"].fillna("(NULL)").value_counts().head(8).to_dict(),
        "state_as_of_min": str(sup["state_as_of"].min()),
        "state_as_of_max": str(sup["state_as_of"].max()),
        "state_as_of_distinct_months": int(sup["state_as_of"].nunique()),
        "state_year_distribution": sup["state_year"].value_counts().sort_index().to_dict(),
        "is_stale_distribution": sup["is_stale"].value_counts().to_dict(),
        "age_months_median": float(sup["age_months"].median()),
        "is_duplicate_grain_true": int(sup["is_duplicate_grain"].sum()),
        "top10_provinces_by_projects": by_prov.head(10).to_dict(orient="records"),
        "top10_regencies_by_projects": by_reg.head(10).to_dict(orient="records"),
        "top10_developers_by_projects": by_dev.head(10).to_dict(orient="records"),
    }


def section_join_integrity(dfs: dict[str, pd.DataFrame]) -> dict:
    geo = dfs["dim_geo"]
    geo_official = geo[geo["is_official_code"] & geo["geography_code"].notna()][
        ["geography_code", "geography_level", "geography_name", "province_code", "province_name"]
    ]
    geo_reg = geo_official[geo_official["geography_level"] == "regency"]

    checks = []
    fact_specs = [
        ("gold_price_index", "geography_code", geo_official),
        ("gold_price_growth", "geography_code", geo_official),
        ("gold_housing_backlog", "geography_code", geo_official),
        ("gold_housing_condition", "geography_code", geo_official),
        ("gold_socioeconomic", "geography_code", geo_official),
        ("gold_supply_project_latest", "regency_code", geo_reg),
    ]
    for table, key_col, right_df in fact_specs:
        df = dfs[table]
        eligible = df[df[key_col].notna() & df["is_official_code"]]
        before = len(eligible)
        if key_col == "regency_code":
            merged = eligible.merge(right_df, left_on="regency_code", right_on="geography_code", how="left")
        else:
            merged = eligible.merge(right_df, on="geography_code", how="left")
        after = len(merged)
        unmatched = int(merged["geography_name_y"].isna().sum()) if "geography_name_y" in merged.columns else int(merged["geography_name"].isna().sum())
        checks.append(
            {
                "table": table,
                "join_key": key_col,
                "total_rows": int(len(df)),
                "eligible_rows_before_join": int(before),
                "rows_after_join": int(after),
                "fanout": int(after - before),
                "unmatched_after_join": unmatched,
                "pass": bool(before == after and unmatched == 0),
            }
        )

    # Demonstrasi bahaya fanout bila NULL tidak difilter (aturan #5 handoff)
    sup = dfs["gold_supply_project_latest"]
    naive_fanout_rows = int(len(sup.merge(geo, left_on="regency_code", right_on="geography_code", how="left")))
    return {
        "safe_joins": checks,
        "unsafe_null_join_demo_supply_x_dim_geo": {
            "rows_before": int(len(sup)),
            "rows_after_naive_merge": naive_fanout_rows,
            "extra_fanout_rows": int(naive_fanout_rows - len(sup)),
        },
    }


def main() -> None:
    dfs = load_tables()
    summary = {
        "inventory": section_inventory(dfs),
        "dimensions_and_exceptions": section_dimensions(dfs),
        "price_index_and_growth": section_price(dfs),
        "housing_backlog": section_backlog(dfs),
        "housing_condition": section_condition(dfs),
        "socioeconomic": section_socioeconomic(dfs),
        "supply_tapera": section_supply(dfs),
        "join_integrity": section_join_integrity(dfs),
    }
    clean = to_native(summary)
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(clean, indent=2, ensure_ascii=False), encoding="utf-8")

    # Cetak ringkasan singkat ke stdout
    print("=== EDA GOLD LAYER SELESAI ===")
    print(f"Ringkasan tersimpan di: {OUT_JSON}")
    print("\n1. Inventori 10 Tabel Gold:")
    for item in clean["inventory"]:
        print(
            f"   - {item['table']:28s} | {item['rows']:6d} rows | {item['cols']:2d} cols | "
            f"{item['size_kb']:7.1f} KB | status={item['decision_status']}"
        )
    print("\n2. Integritas Join (Anti-Fanout):")
    for c in clean["join_integrity"]["safe_joins"]:
        print(
            f"   - {c['table']:28s} | eligible={c['eligible_rows_before_join']:5d} -> "
            f"after={c['rows_after_join']:5d} | fanout={c['fanout']} | unmatched={c['unmatched_after_join']} | "
            f"{'PASS' if c['pass'] else 'FAIL'}"
        )
    demo = clean["join_integrity"]["unsafe_null_join_demo_supply_x_dim_geo"]
    print(
        f"   - [Demo Naive NULL Join] supply x dim_geo: {demo['rows_before']} -> "
        f"{demo['rows_after_naive_merge']} (+{demo['extra_fanout_rows']} fanout rows!)"
    )


if __name__ == "__main__":
    main()
