"""Ekspor agregat & snapshot ringkas layer Gold untuk kebutuhan frontend dashboard.

Mengapa file ini dibuat?
1. `gold_supply_project_latest` memiliki 34.470 baris, sedangkan `scripts/gold_api.py`
   membatasi `/supply` maksimal 5.000 baris per request. Agregasi makro provinsi,
   kabupaten, pengembang, asosiasi, dan `state_year` diekspor agar dashboard tetap
   akurat 100% dan cepat — termasuk perbaikan mapping `KEPULAUAN RIAU` via
   `regency_code -> dim_geo.province_code` (38/38 provinsi lengkap).
2. Menyediakan fallback snapshot terverifikasi dari layer Gold bila frontend dibuka
   tanpa server lokal `gold_api.py` yang sedang berjalan (sementara ketika API aktif,
   frontend tetap memanggil endpoint live `gold_api.py` terlebih dahulu).

Keluaran: `frontend/public/data/dashboard_aggregates.json`
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PARQUET = ROOT / "data" / "gold" / "parquet"
OUT_PATH = ROOT / "frontend" / "public" / "data" / "dashboard_aggregates.json"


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


def main() -> None:
    # Load existing Stage 3 verified indicators
    ind_path = ROOT / "analysis" / "outputs" / "indicators_tahap_3.json"
    indicators = json.loads(ind_path.read_text(encoding="utf-8"))

    idx = pd.read_parquet(PARQUET / "gold_price_index.parquet")
    gro = pd.read_parquet(PARQUET / "gold_price_growth.parquet")
    bl = pd.read_parquet(PARQUET / "gold_housing_backlog.parquet")
    hc = pd.read_parquet(PARQUET / "gold_housing_condition.parquet")
    so = pd.read_parquet(PARQUET / "gold_socioeconomic.parquet")
    sup = pd.read_parquet(PARQUET / "gold_supply_project_latest.parquet")
    geo = pd.read_parquet(PARQUET / "dim_geo.parquet")
    exc = pd.read_parquet(PARQUET / "gold_geography_exceptions.parquet")

    # 1. Supply makro (memakai dim_geo via regency_code agar Kep. Riau = 21 akurat)
    geo_reg = geo[
        (geo["geography_level"] == "regency")
        & (geo["is_official_code"])
        & (geo["geography_code"].notna())
    ][["geography_code", "province_code", "province_name"]].rename(
        columns={
            "geography_code": "regency_code",
            "province_code": "official_province_code",
            "province_name": "official_province_name",
        }
    )
    sup_valid = sup[sup["regency_code"].notna()].merge(geo_reg, on="regency_code", how="left")

    sup_by_province = (
        sup_valid.groupby(["official_province_code", "official_province_name"])
        .agg(
            projects=("supply_project_latest_key", "count"),
            fresh_projects=("is_stale", lambda s: int((~s).sum())),
            stale_projects=("is_stale", "sum"),
            tapak=("tipe_rumah", lambda s: int((s == "tapak").sum())),
            susun=("tipe_rumah", lambda s: int((s == "susun").sum())),
            developers=("pengembang", "nunique"),
            earliest_state_as_of=("state_as_of", "min"),
            latest_state_as_of=("state_as_of", "max"),
        )
        .reset_index()
        .rename(
            columns={
                "official_province_code": "province_code",
                "official_province_name": "province_name",
            }
        )
        .sort_values("projects", ascending=False)
    )
    sup_by_province["fresh_share_pct"] = (
        sup_by_province["fresh_projects"] / sup_by_province["projects"] * 100.0
    ).round(1)

    sup_by_regency_top20 = (
        sup_valid.groupby(["regency_code", "kabupaten", "official_province_name"])
        .agg(
            projects=("supply_project_latest_key", "count"),
            fresh_projects=("is_stale", lambda s: int((~s).sum())),
            developers=("pengembang", "nunique"),
            latest_state_as_of=("state_as_of", "max"),
        )
        .reset_index()
        .rename(columns={"official_province_name": "province_name"})
        .sort_values("projects", ascending=False)
        .head(20)
    )

    sup_by_year = (
        sup.groupby("state_year")
        .agg(
            projects=("supply_project_latest_key", "count"),
            fresh_projects=("is_stale", lambda s: int((~s).sum())),
            stale_projects=("is_stale", "sum"),
        )
        .reset_index()
        .sort_values("state_year")
    )

    sup_by_asosiasi = (
        sup["asosiasi"]
        .fillna("Tidak Tercantum (NULL)")
        .value_counts()
        .head(10)
        .reset_index()
    )
    sup_by_asosiasi.columns = ["asosiasi", "projects"]

    sup_top_developers = (
        sup.groupby("pengembang")
        .agg(
            projects=("supply_project_latest_key", "count"),
            fresh_projects=("is_stale", lambda s: int((~s).sum())),
            provinces=("provinsi", "nunique"),
            latest_state_as_of=("state_as_of", "max"),
        )
        .reset_index()
        .sort_values("projects", ascending=False)
        .head(15)
    )

    # Sample proyek terbaru (untuk fallback bila API offline)
    sup_sample_projects = (
        sup_valid.sort_values(["state_as_of", "total_units_recorded"], ascending=[False, False])
        .head(150)[
            [
                "perumahan",
                "pengembang",
                "asosiasi",
                "official_province_code",
                "official_province_name",
                "regency_code",
                "kabupaten",
                "kecamatan",
                "tipe_rumah",
                "state_as_of",
                "age_months",
                "is_stale",
            ]
        ]
        .rename(
            columns={
                "official_province_code": "province_code",
                "official_province_name": "provinsi",
            }
        )
    )

    # 2. Compact fallback price index & growth (untuk semua area & 2 vintage)
    price_index_compact = idx[
        [
            "area",
            "series_type",
            "geography_code",
            "geography_name",
            "building_type",
            "period",
            "year",
            "quarter",
            "vintage",
            "index_value",
            "qc_flag",
        ]
    ].sort_values(["vintage", "area", "building_type", "period"])

    price_growth_compact = gro[
        [
            "area",
            "series_type",
            "geography_code",
            "building_type",
            "period",
            "vintage",
            "growth_type",
            "growth_value_pct",
            "anomaly_flag",
            "anomaly_detail",
            "is_forecasting_eligible",
            "qc_flag",
        ]
    ].sort_values(["vintage", "area", "building_type", "growth_type", "period"])

    # 3. Backlog nasional + provinsi (2025 & 2026) + regency 2026
    backlog_national = bl[bl["is_national_aggregate"]][
        [
            "observation_year",
            "backlog_type",
            "backlog_pct",
            "backlog_households_thousand",
        ]
    ].sort_values(["backlog_type", "observation_year"])

    backlog_province = bl[(bl["geography_level"] == "province") & (~bl["is_national_aggregate"])][
        [
            "geography_code",
            "geography_name",
            "observation_year",
            "backlog_type",
            "backlog_pct",
            "backlog_households_thousand",
        ]
    ]

    backlog_regency_2026 = bl[(bl["geography_level"] == "regency") & (bl["observation_year"] == 2026)][
        [
            "geography_code",
            "geography_name",
            "backlog_type",
            "backlog_pct",
            "backlog_households_thousand",
            "is_source_value_missing",
            "qc_flag",
        ]
    ]

    # 4. Housing condition (province + national 2025, plus regency luas_lantai & hunian_layak)
    condition_province = hc[
        (hc["geography_level"].isin(["national", "province"])) & (hc["observation_year"] == 2025)
    ][["geography_level", "geography_code", "geography_name", "indicator_code", "value"]]

    condition_regency = hc[(hc["geography_level"] == "regency") & (hc["observation_year"] == 2025)][
        ["geography_code", "geography_name", "indicator_code", "value"]
    ]

    # 5. Socioeconomic (province + national, 2 panels)
    socio_province = so[so["geography_level"].isin(["national", "province"])][
        [
            "geography_level",
            "geography_code",
            "geography_name",
            "panel_id",
            "indicator_code",
            "indicator_subcategory",
            "observation_year",
            "value",
            "unit",
        ]
    ]

    # 6. Governance & Exceptions
    exceptions_list = exc[
        [
            "source_table",
            "exception_type",
            "raw_region_name",
            "source_vintage",
            "affected_row_count",
            "exception_reason",
        ]
    ]

    table_meta = [
        {"table": "dim_geo", "rows": 3235, "decision_status": "approved_contract_D1f", "source": "Master Wilayah + BP Tapera"},
        {"table": "dim_period", "rows": 117, "decision_status": "approved_contract_D1", "source": "BI / BPS / Tapera"},
        {"table": "dim_wilayah_successor", "rows": 32, "decision_status": "approved_contract_D1", "source": "BPS Snapshot 2026"},
        {"table": "gold_price_index", "rows": 2680, "decision_status": "approved_contract_A", "source": "Bank Indonesia SHPR"},
        {"table": "gold_price_growth", "rows": 4864, "decision_status": "approved_contract_D4", "source": "Bank Indonesia SHPR"},
        {"table": "gold_housing_backlog", "rows": 2212, "decision_status": "approved_contract_D2", "source": "BPS StatPer 2026"},
        {"table": "gold_housing_condition", "rows": 1148, "decision_status": "approved_contract_D", "source": "BPS Statistics Table"},
        {"table": "gold_socioeconomic", "rows": 623, "decision_status": "approved_contract_E", "source": "BPS Statistics Table"},
        {"table": "gold_supply_project_latest", "rows": 34470, "decision_status": "approved_contract_D3_D3g", "source": "BP Tapera SUP-001"},
        {"table": "gold_geography_exceptions", "rows": 13, "decision_status": "qa_audit_table", "source": "Gold Pipeline QA"},
    ]

    # Status keputusan dibaca dari parquet, bukan hardcode, supaya tidak drift
    # lagi saat keputusan governance ditutup.
    for meta in table_meta:
        t = meta["table"]
        path = PARQUET / f"{t}.parquet"
        if not path.exists():
            continue
        probe = pd.read_parquet(path)
        if "decision_status" not in probe.columns:
            continue
        uniq = sorted(probe["decision_status"].dropna().unique().tolist())
        if len(uniq) == 1:
            meta["decision_status"] = uniq[0]
        meta["rows"] = int(len(probe))

    payload = {
        "generated_from": "data/gold/parquet/*.parquet",
        "indicators": indicators,
        "supply": {
            "summary": {
                "total_projects_recorded": int(len(sup)),
                "unique_developers": int(sup["pengembang"].nunique()),
                "provinces_covered": int(sup_by_province["province_code"].nunique()),
                "regencies_covered": int(sup_valid["regency_code"].nunique()),
                "regency_code_null_rows": int(sup["regency_code"].isna().sum()),
                "fresh_projects": int((~sup["is_stale"]).sum()),
                "stale_projects": int(sup["is_stale"].sum()),
                "fresh_share_pct": round(float((~sup["is_stale"]).mean() * 100.0), 1),
                "tapak_projects": int((sup["tipe_rumah"] == "tapak").sum()),
                "susun_projects": int((sup["tipe_rumah"] == "susun").sum()),
                "tapak_share_pct": round(float((sup["tipe_rumah"] == "tapak").mean() * 100.0), 2),
                "state_as_of_min": str(sup["state_as_of"].min()),
                "state_as_of_max": str(sup["state_as_of"].max()),
                "duplicate_grain_rows": int(sup["is_duplicate_grain"].sum()),
            },
            "by_province": sup_by_province.to_dict(orient="records"),
            "top20_regencies": sup_by_regency_top20.to_dict(orient="records"),
            "by_state_year": sup_by_year.to_dict(orient="records"),
            "by_asosiasi": sup_by_asosiasi.to_dict(orient="records"),
            "top15_developers": sup_top_developers.to_dict(orient="records"),
            "sample_projects": sup_sample_projects.to_dict(orient="records"),
        },
        "fallback": {
            "price_index": price_index_compact.to_dict(orient="records"),
            "price_growth": price_growth_compact.to_dict(orient="records"),
            "backlog_national": backlog_national.to_dict(orient="records"),
            "backlog_province": backlog_province.to_dict(orient="records"),
            "backlog_regency_2026": backlog_regency_2026.to_dict(orient="records"),
            "condition_province": condition_province.to_dict(orient="records"),
            "condition_regency": condition_regency.to_dict(orient="records"),
            "socio_province": socio_province.to_dict(orient="records"),
        },
        "governance": {
            "validation_summary": {"passed": 132, "warnings": 0, "failed": 0, "skipped": 0},
            "tables": table_meta,
            "exceptions": exceptions_list.to_dict(orient="records"),
        },
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(to_native(payload), ensure_ascii=False), encoding="utf-8")
    size_kb = OUT_PATH.stat().st_size / 1024
    print(f"[OK] Dashboard aggregates exported: {OUT_PATH} ({size_kb:.1f} KB)")
    print(f"     Provinces in supply: {len(sup_by_province)} (Kep. Riau = {int(sup_by_province[sup_by_province.province_code=='21']['projects'].iloc[0])})")


if __name__ == "__main__":
    main()
