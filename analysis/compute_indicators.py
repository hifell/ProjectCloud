"""Kalkulasi & Validasi Indikator Harga, Tren, dan Kebijakan Hunian (Tahap 3).

Menghitung indikator turunan yang patuh terhadap seluruh aturan kontrak data
`docs/anggota_2_data_handoff.md`:
1. Market Intelligence (17 kota BI + NASIONAL, vintage 2026Q3):
   - Level indeks 2026Q3 (2018=100), pertumbuhan YoY & QoQ, perubahan kumulatif
     2022Q2-2026Q3, rata-rata YoY 4 triwulan terakhir, akselerasi YoY,
     volatilitas QoQ (tanpa anomali Samarinda), spread tipe KECIL vs BESAR,
     rasio carried_forward, serta klasifikasi arah momentum pasar per kota.
2. Housing Policy Intelligence (38 provinsi + 17 kota BI):
   - Matriks 4 kuadran backlog_1 vs backlog_2 (berbasis median 38 provinsi,
     TANPA menjumlahkan backlog_1 + backlog_2).
   - Profil terpadu 17 kota BI (indeks harga, YoY, backlog_1, backlog_2,
     hunian_layak, pengeluaran_per_kapita, proyek Tapera tercatat & % segar).
3. Supply Activity Indicators (BP Tapera, bukan stok):
   - Jumlah proyek tercatat, % proyek segar (is_stale=False), jumlah pengembang,
     proporsi tapak/susun per provinsi.

Keluaran: `analysis/indicators_tahap_3.json`
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PARQUET = ROOT / "data" / "gold" / "parquet"
OUT_JSON = ROOT / "analysis" / "outputs" / "indicators_tahap_3.json"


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


def classify_momentum(yoy_latest: float, avg_yoy_4q: float, qoq_latest: float) -> str:
    if yoy_latest < 0:
        return "Terkontraksi"
    if yoy_latest >= 1.5 and yoy_latest >= avg_yoy_4q - 0.1:
        return "Menguat (Ekspansif)"
    if yoy_latest < avg_yoy_4q - 0.25 and qoq_latest <= 0.15:
        return "Melambat (Deselerasi)"
    return "Stabil (Moderat)"


def compute_market_indicators() -> dict:
    idx = pd.read_parquet(PARQUET / "gold_price_index.parquet")
    gro = pd.read_parquet(PARQUET / "gold_price_growth.parquet")

    idx26 = idx[(idx["vintage"] == "2026Q3") & (idx["series_type"] == "city")].copy()
    gro26 = gro[(gro["vintage"] == "2026Q3") & (gro["series_type"] == "city")].copy()

    # Urutan kronologis periode
    periods = sorted(idx26["period"].unique())
    p_map = {p: i for i, p in enumerate(periods)}
    idx26["p_idx"] = idx26["period"].map(p_map)
    gro26["p_idx"] = gro26["period"].map(p_map)

    city_rows = []
    for area, grp_idx_all in idx26.groupby("area"):
        code = grp_idx_all["geography_code"].iloc[0]
        geo_name = grp_idx_all["geography_name"].iloc[0]

        tot = grp_idx_all[grp_idx_all["building_type"] == "TOTAL"].sort_values("p_idx")
        first_val = float(tot.iloc[0]["index_value"])
        last_val = float(tot.iloc[-1]["index_value"])
        cum_change_pct = (last_val / first_val - 1.0) * 100.0
        latest_qc = str(tot.iloc[-1]["qc_flag"])

        # Spread tipe KECIL vs BESAR pada 2026Q3
        latest_types = grp_idx_all[grp_idx_all["period"] == "2026Q3"].set_index("building_type")[
            "index_value"
        ]
        idx_kecil = float(latest_types.get("KECIL", np.nan))
        idx_menengah = float(latest_types.get("MENENGAH", np.nan))
        idx_besar = float(latest_types.get("BESAR", np.nan))
        spread_kecil_besar = idx_kecil - idx_besar

        # Rasio carried_forward seluruh 4 tipe bangunan pada vintage 2026Q3
        cf_count = int((grp_idx_all["qc_flag"] == "carried_forward").sum())
        cf_share_pct = cf_count / len(grp_idx_all) * 100.0

        # Pertumbuhan TOTAL (mengecualikan baris anomaly untuk statistik volatilitas)
        g_tot = gro26[(gro26["area"] == area) & (gro26["building_type"] == "TOTAL")].sort_values(
            "p_idx"
        )
        g_yoy = g_tot[g_tot["growth_type"] == "yoy"]
        g_qoq = g_tot[g_tot["growth_type"] == "qoq"]

        yoy_latest = float(g_yoy.iloc[-1]["growth_value_pct"])
        qoq_latest = float(g_qoq.iloc[-1]["growth_value_pct"])

        g_yoy_clean = g_yoy[g_yoy["is_forecasting_eligible"]]
        g_qoq_clean = g_qoq[g_qoq["is_forecasting_eligible"]]

        avg_yoy_4q = float(g_yoy_clean.tail(4)["growth_value_pct"].mean())
        yoy_4q_ago = float(g_yoy_clean.iloc[-5]["growth_value_pct"]) if len(g_yoy_clean) >= 5 else np.nan
        yoy_accel_pp = yoy_latest - avg_yoy_4q
        qoq_volatility_std = float(g_qoq_clean["growth_value_pct"].std(ddof=1))
        has_anomaly = bool((gro26[gro26["area"] == area]["anomaly_flag"] != "none").any())

        regime = classify_momentum(yoy_latest, avg_yoy_4q, qoq_latest)

        city_rows.append(
            {
                "area": area,
                "geography_code": code,
                "geography_name": geo_name,
                "index_2026Q3_total": round(last_val, 2),
                "index_2022Q2_total": round(first_val, 2),
                "cum_change_2022Q2_2026Q3_pct": round(cum_change_pct, 2),
                "yoy_2026Q3_pct": round(yoy_latest, 2),
                "qoq_2026Q3_pct": round(qoq_latest, 2),
                "avg_yoy_4q_pct": round(avg_yoy_4q, 2),
                "yoy_4q_ago_pct": round(yoy_4q_ago, 2) if not np.isnan(yoy_4q_ago) else None,
                "yoy_accel_vs_4q_avg_pp": round(yoy_accel_pp, 2),
                "qoq_volatility_std_pp": round(qoq_volatility_std, 2),
                "index_2026Q3_kecil": round(idx_kecil, 2),
                "index_2026Q3_menengah": round(idx_menengah, 2),
                "index_2026Q3_besar": round(idx_besar, 2),
                "spread_kecil_minus_besar_idx": round(spread_kecil_besar, 2),
                "latest_qc_flag": latest_qc,
                "carried_forward_rows_all_types": cf_count,
                "carried_forward_share_pct": round(cf_share_pct, 1),
                "has_source_anomaly": has_anomaly,
                "momentum_regime": regime,
            }
        )

    city_df = pd.DataFrame(city_rows).sort_values("yoy_2026Q3_pct", ascending=False)
    regime_counts = city_df["momentum_regime"].value_counts().to_dict()

    # Nasional summary (index only)
    nat = idx[
        (idx["vintage"] == "2026Q3") & (idx["area"] == "NASIONAL") & (idx["building_type"] == "TOTAL")
    ].sort_values("period")
    nat_last = float(nat.iloc[-1]["index_value"])
    nat_prev_q = float(nat.iloc[-2]["index_value"])
    nat_prev_y = float(nat.iloc[-5]["index_value"])
    nat_22q2 = float(nat[nat["period"] == "2022Q2"]["index_value"].iloc[0])

    return {
        "national_index_reference": {
            "vintage": "2026Q3",
            "latest_period": str(nat.iloc[-1]["period"]),
            "index_2026Q3_total": round(nat_last, 2),
            "index_2022Q2_total": round(nat_22q2, 2),
            "derived_cum_change_2022Q2_2026Q3_pct": round((nat_last / nat_22q2 - 1) * 100, 2),
            "derived_index_yoy_pct_note": "Dihitung langsung dari rasio index NASIONAL (bukan tabel gold_price_growth yang tidak memiliki seri NASIONAL)",
            "derived_index_yoy_pct": round((nat_last / nat_prev_y - 1) * 100, 2),
            "derived_index_qoq_pct": round((nat_last / nat_prev_q - 1) * 100, 2),
        },
        "city_momentum_regime_distribution": regime_counts,
        "city_indicators_2026Q3": city_df.to_dict(orient="records"),
    }


def compute_policy_quadrants() -> dict:
    bl = pd.read_parquet(PARQUET / "gold_housing_backlog.parquet")
    hc = pd.read_parquet(PARQUET / "gold_housing_condition.parquet")
    so = pd.read_parquet(PARQUET / "gold_socioeconomic.parquet")
    sup = pd.read_parquet(PARQUET / "gold_supply_project_latest.parquet")

    prov_bl = bl[
        (bl["geography_level"] == "province")
        & (~bl["is_national_aggregate"])
        & (bl["observation_year"] == 2026)
        & (bl["geography_code"].notna())
    ]
    b1 = prov_bl[prov_bl["backlog_type"] == "backlog_1"][
        ["geography_code", "geography_name", "backlog_pct", "backlog_households_thousand"]
    ].rename(columns={"backlog_pct": "b1_pct_2026", "backlog_households_thousand": "b1_hh_k_2026"})
    b2 = prov_bl[prov_bl["backlog_type"] == "backlog_2"][
        ["geography_code", "backlog_pct", "backlog_households_thousand"]
    ].rename(columns={"backlog_pct": "b2_pct_2026", "backlog_households_thousand": "b2_hh_k_2026"})

    hl = hc[
        (hc["geography_level"] == "province")
        & (~hc["is_national_aggregate"])
        & (hc["observation_year"] == 2025)
        & (hc["indicator_code"] == "hunian_layak")
    ][["geography_code", "value"]].rename(columns={"value": "hunian_layak_pct_2025"})

    exp = so[
        (so["geography_level"] == "province")
        & (~so["is_national_aggregate"])
        & (so["indicator_code"] == "pengeluaran_per_kapita")
    ][["geography_code", "value"]].rename(columns={"value": "exp_per_capita_k_2026"})

    geo = pd.read_parquet(PARQUET / "dim_geo.parquet")
    geo_reg = geo[
        (geo["geography_level"] == "regency")
        & (geo["is_official_code"])
        & (geo["geography_code"].notna())
    ][["geography_code", "province_code"]].rename(
        columns={"geography_code": "regency_code", "province_code": "official_province_code"}
    )
    sup_joined = sup[sup["regency_code"].notna()].merge(geo_reg, on="regency_code", how="left")
    sup_prov = (
        sup_joined.groupby("official_province_code")
        .agg(
            supply_projects_recorded=("supply_project_latest_key", "count"),
            supply_fresh_projects=("is_stale", lambda s: int((~s).sum())),
            supply_developers=("pengembang", "nunique"),
            supply_latest_state_as_of=("state_as_of", "max"),
        )
        .reset_index()
        .rename(columns={"official_province_code": "geography_code"})
    )
    sup_prov["supply_fresh_share_pct"] = (
        sup_prov["supply_fresh_projects"] / sup_prov["supply_projects_recorded"] * 100.0
    ).round(1)

    df = (
        b1.merge(b2, on="geography_code", how="inner")
        .merge(hl, on="geography_code", how="left")
        .merge(exp, on="geography_code", how="left")
        .merge(sup_prov, on="geography_code", how="left")
    )

    med_b1 = float(df["b1_pct_2026"].median())
    med_b2 = float(df["b2_pct_2026"].median())

    def assign_quadrant(row):
        hi_b1 = row["b1_pct_2026"] >= med_b1
        hi_b2 = row["b2_pct_2026"] >= med_b2
        if hi_b1 and hi_b2:
            return "Q1_Tekanan_Ganda"
        if hi_b1 and not hi_b2:
            return "Q2_Tekanan_Kepemilikan_Urban"
        if not hi_b1 and hi_b2:
            return "Q3_Tekanan_Kualitas_Hunian"
        return "Q4_Relatif_Terkendali"

    df["policy_quadrant"] = df.apply(assign_quadrant, axis=1)

    quad_summary = {}
    for q, grp in df.groupby("policy_quadrant"):
        quad_summary[q] = {
            "count": int(len(grp)),
            "provinces": grp.sort_values("b1_pct_2026", ascending=False)["geography_name"].tolist(),
        }

    return {
        "thresholds_median_38_provinces": {
            "backlog_1_median_pct": round(med_b1, 2),
            "backlog_2_median_pct": round(med_b2, 2),
        },
        "quadrant_summary": quad_summary,
        "province_policy_table": df.sort_values("b1_pct_2026", ascending=False).to_dict(
            orient="records"
        ),
    }


def compute_integrated_17_cities(market_rows: list[dict]) -> list[dict]:
    bl = pd.read_parquet(PARQUET / "gold_housing_backlog.parquet")
    hc = pd.read_parquet(PARQUET / "gold_housing_condition.parquet")
    so = pd.read_parquet(PARQUET / "gold_socioeconomic.parquet")
    sup = pd.read_parquet(PARQUET / "gold_supply_project_latest.parquet")

    base = pd.DataFrame(market_rows)[
        [
            "area",
            "geography_code",
            "geography_name",
            "index_2026Q3_total",
            "yoy_2026Q3_pct",
            "qoq_2026Q3_pct",
            "momentum_regime",
            "has_source_anomaly",
        ]
    ]

    b1 = bl[
        (bl["geography_level"] == "regency")
        & (bl["observation_year"] == 2026)
        & (bl["backlog_type"] == "backlog_1")
        & (bl["geography_code"].notna())
    ][["geography_code", "backlog_pct", "backlog_households_thousand"]].rename(
        columns={"backlog_pct": "b1_pct_2026", "backlog_households_thousand": "b1_hh_k_2026"}
    )
    b2 = bl[
        (bl["geography_level"] == "regency")
        & (bl["observation_year"] == 2026)
        & (bl["backlog_type"] == "backlog_2")
        & (bl["geography_code"].notna())
    ][["geography_code", "backlog_pct", "backlog_households_thousand"]].rename(
        columns={"backlog_pct": "b2_pct_2026", "backlog_households_thousand": "b2_hh_k_2026"}
    )
    hl = hc[
        (hc["geography_level"] == "regency")
        & (hc["observation_year"] == 2025)
        & (hc["indicator_code"] == "hunian_layak")
        & (hc["geography_code"].notna())
    ][["geography_code", "value"]].rename(columns={"value": "hunian_layak_pct_2025"})
    exp = so[
        (so["geography_level"] == "regency")
        & (so["indicator_code"] == "pengeluaran_per_kapita")
        & (so["geography_code"].notna())
    ][["geography_code", "value"]].rename(columns={"value": "exp_per_capita_k_2026"})

    sup_reg = (
        sup[sup["regency_code"].notna()]
        .groupby("regency_code")
        .agg(
            supply_projects_recorded=("supply_project_latest_key", "count"),
            supply_fresh_projects=("is_stale", lambda s: int((~s).sum())),
            supply_latest_state_as_of=("state_as_of", "max"),
        )
        .reset_index()
        .rename(columns={"regency_code": "geography_code"})
    )

    merged = (
        base.merge(b1, on="geography_code", how="left")
        .merge(b2, on="geography_code", how="left")
        .merge(hl, on="geography_code", how="left")
        .merge(exp, on="geography_code", how="left")
        .merge(sup_reg, on="geography_code", how="left")
    )
    assert len(merged) == 17, f"Expected 17 rows after join, got {len(merged)}"
    return merged.sort_values("index_2026Q3_total", ascending=False).to_dict(orient="records")


def main() -> None:
    market = compute_market_indicators()
    policy = compute_policy_quadrants()
    cities_17 = compute_integrated_17_cities(market["city_indicators_2026Q3"])

    out = to_native(
        {
            "market_intelligence": market,
            "policy_quadrants_38_provinces": policy,
            "integrated_17_bi_cities_profile": cities_17,
        }
    )
    OUT_JSON.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    print("=== KALKULASI INDIKATOR TAHAP 3 SELESAI ===")
    print(f"Tersimpan di: {OUT_JSON}")
    print("\n1. Distribusi Rezim Momentum 17 Kota BI (2026Q3):")
    for k, v in out["market_intelligence"]["city_momentum_regime_distribution"].items():
        print(f"   - {k}: {v} kota")
    print("\n2. Kuadran Kebijakan 38 Provinsi (Backlog 1 vs Backlog 2, 2026):")
    thr = out["policy_quadrants_38_provinces"]["thresholds_median_38_provinces"]
    print(f"   Ambang median: backlog_1={thr['backlog_1_median_pct']}%, backlog_2={thr['backlog_2_median_pct']}%")
    for k, v in out["policy_quadrants_38_provinces"]["quadrant_summary"].items():
        print(f"   - {k}: {v['count']} provinsi -> {', '.join(v['provinces'][:5])}{'...' if v['count']>5 else ''}")
    print("\n3. Verifikasi Profil Terpadu 17 Kota BI: 17/17 baris (0 fanout)")


if __name__ == "__main__":
    main()
