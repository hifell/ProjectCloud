"""Audit pra-freeze Gold (D1-D4) — rekalkulasi independen, read-only.

Sumber: data/processed/sp2026_backlog_*.csv, Delta Silver fact_housing_backlog,
data/audit/backlog_reconciliation.csv, tabel Silver supply & BI.

Keluaran: data/audit/gold_pre_freeze_audit/*.json  (bukti angka)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd  # noqa: E402

from _silver_lib import SILVER, now_utc, spark_session  # noqa: E402

OUT = Path("data/audit/gold_pre_freeze_audit")
PROC = Path("data/processed")
STATUS_COLS = [
    "value_status_persentase_2025",
    "value_status_persentase_2026",
    "value_status_jumlah_rt_ribu_2025",
    "value_status_jumlah_rt_ribu_2026",
]
VALUE_COLS = [
    "persentase_2025",
    "persentase_2026",
    "jumlah_rt_ribu_2025",
    "jumlah_rt_ribu_2026",
]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    res: dict = {"generated_at_utc": now_utc()}

    # ---------------- B1: level sumber (tabel ekstraksi PDF) ----------------
    prov = pd.read_csv(PROC / "sp2026_backlog_provinsi.csv")
    kab = pd.read_csv(PROC / "sp2026_backlog_kabkota.csv")
    src = pd.concat([prov, kab], ignore_index=True)
    src["n_missing_sel"] = (src[STATUS_COLS] != "value").sum(axis=1)
    src["ada_celah"] = src["n_missing_sel"] > 0
    celah = src[src["ada_celah"]].copy()

    res["B1_sumber"] = {
        "total_baris_sumber": int(len(src)),
        "total_sel_sumber": int(len(src) * 4),
        "baris_dengan_celah": int(len(celah)),
        "baris_tanpa_nilai": int((celah["n_missing_sel"] == 4).sum()),
        "baris_parsial": int(((celah["n_missing_sel"] > 0) & (celah["n_missing_sel"] < 4)).sum()),
        "sel_kosong": int(celah["n_missing_sel"].sum()),
        "distribusi_per_backlog_type": {k: int(v) for k, v in celah["backlog"].value_counts().items()},
        "distribusi_per_level": {k: int(v) for k, v in celah["level"].value_counts().items()},
        "distribusi_per_kolom_status": {
            c: {k: int(v) for k, v in celah[c].value_counts().items()} for c in STATUS_COLS
        },
        "daftar_wilayah_tanpa_nilai": sorted(celah[celah["n_missing_sel"] == 4]["wilayah"].tolist()),
        "daftar_wilayah_parsial": sorted(celah[celah["n_missing_sel"] < 4]["wilayah"].tolist()),
        "baris_affected_detail": celah[
            ["backlog", "level", "wilayah", "n_missing_sel"] + STATUS_COLS
        ].to_dict("records"),
    }

    # ---------------- B2: level fact Silver ---------------------------------
    spark = spark_session("gold-pre-freeze-audit")
    try:
        silver = spark.read.format("delta").load(str(SILVER / "bps/fact_housing_backlog")).toPandas()
        supply_latest = spark.read.format("delta").load(
            str(SILVER / "bp_tapera/fact_supply_project_latest")
        ).toPandas()
        supply_event = spark.read.format("delta").load(
            str(SILVER / "bp_tapera/fact_supply_event")
        ).toPandas()
        growth = spark.read.format("delta").load(
            str(SILVER / "bank_indonesia/fact_price_growth")
        ).toPandas()
        index = spark.read.format("delta").load(
            str(SILVER / "bank_indonesia/fact_price_index")
        ).toPandas()
    finally:
        spark.stop()

    miss_mask = silver["value_pct"].isna() | silver["households_thousand"].isna()
    fact_miss = silver[miss_mask].copy()
    fact_miss["kedua_kolom_null"] = (
        fact_miss["value_pct"].isna() & fact_miss["households_thousand"].isna()
    )
    fact_miss["satu_kolom_null"] = (
        fact_miss["value_pct"].isna().astype(int)
        + fact_miss["households_thousand"].isna().astype(int)
    )
    res["B2_fact_silver"] = {
        "total_baris_fact": int(len(silver)),
        "baris_fact_dengan_null": int(len(fact_miss)),
        "baris_kedua_kolom_null": int(fact_miss["kedua_kolom_null"].sum()),
        "baris_hanya_satu_kolom_null": int((fact_miss["satu_kolom_null"] == 1).sum()),
        "sel_null_total": int(fact_miss["value_pct"].isna().sum() + fact_miss["households_thousand"].isna().sum()),
        "distribusi_per_backlog_type": {k: int(v) for k, v in fact_miss["backlog_type"].value_counts().items()},
        "distribusi_per_tahun": {str(k): int(v) for k, v in fact_miss["observation_year"].value_counts().items()},
        "distribusi_per_level": {k: int(v) for k, v in fact_miss["geography_level"].value_counts().items()},
        "distribusi_per_status_pct": {k: int(v) for k, v in fact_miss["value_pct_status"].value_counts().items()},
        "distribusi_per_status_hh": {k: int(v) for k, v in fact_miss["households_thousand_status"].value_counts().items()},
        "qc_flag": {k: int(v) for k, v in fact_miss["qc_flag"].value_counts().items()},
        "wilayah_distinct": int(fact_miss["geography_name_source"].nunique()),
        "nilai_nonnull_di_baris_affected": {
            "value_pct": int(fact_miss["value_pct"].notna().sum()),
            "households_thousand": int(fact_miss["households_thousand"].notna().sum()),
        },
        "baris_affected_detail": fact_miss[
            ["geography_name_source", "backlog_type", "observation_year", "geography_code",
             "value_pct", "value_pct_status", "households_thousand", "households_thousand_status"]
        ].to_dict("records"),
    }

    # ---------------- B3: rekonsiliasi (file audit) -------------------------
    rec = pd.read_csv("data/audit/backlog_reconciliation.csv")
    res["B3_rekonsiliasi"] = {
        "baris_rekonsiliasi": int(len(rec)),
        "kategori": {k: int(v) for k, v in rec["kategori"].value_counts().items()},
        "baris_missing_di_rekonsiliasi": int(
            ((rec["after_value_pct"].isna()) | (rec["after_households_thousand"].isna())).sum()
        ),
        "sisi_baris": {k: int(v) for k, v in rec["sisi_baris"].value_counts().items()},
    }

    # ---------------- B4: ekspansi 21 -> 36 (cek identitas) ----------------
    exp = []
    for r in celah.itertuples():
        for yr in (2025, 2026):
            n = int(r.n_missing_sel)
            # hanya tahun dengan sel kosong yang jadi baris fact NULL
            miss_years = []
            if getattr(r, "value_status_persentase_" + str(yr)) != "value":
                miss_years.append(yr)
            if getattr(r, "value_status_jumlah_rt_ribu_" + str(yr)) != "value":
                miss_years.append(yr)
            exp.append(
                {
                    "wilayah": r.wilayah,
                    "backlog": r.backlog,
                    "tahun": yr,
                    "sel_kosong_di_tahun_ini": len(miss_years),
                    "baris_fact_null": 1 if miss_years else 0,
                }
            )
    expdf = pd.DataFrame(exp)
    exp_null = int(expdf["baris_fact_null"].sum())
    res["B4_ekspansi"] = {
        "baris_wilayah_dengan_celah": int(len(celah)),
        "ekspansi_baris_tahun": int(len(expdf)),
        "baris_fact_null_hasil_ekspansi": exp_null,
        "baris_fact_null_dari_silver": int(len(fact_miss)),
        "cocok": bool(exp_null == len(fact_miss)),
        "baris_dengan_1_kolom_null_per_tahun": int(
            (expdf["sel_kosong_di_tahun_ini"] == 1).sum()
        ),
    }

    # ---------------- D3: supply --------------------------------------------
    proj_key = ["perumahan", "pengembang", "tipe_rumah"]
    key_exists = all(c in supply_latest.columns for c in proj_key)
    per_proj = (
        supply_latest.groupby(proj_key).size() if key_exists else pd.Series(dtype=int)
    )
    ev_key = [c for c in ["perumahan", "pengembang", "tipe_rumah", "bulan"] if c in supply_event.columns]
    ev_per_proj = supply_event.groupby(proj_key).size() if key_exists else pd.Series(dtype=int)
    res["D3_supply"] = {
        "fact_supply_project_latest_baris": int(len(supply_latest)),
        "kolom_kunci_proyek": proj_key if key_exists else None,
        "proyek_distinct": int(len(per_proj)),
        "distribusi_catatan_per_proyek": {
            str(k): int(v) for k, v in per_proj.value_counts().sort_index().items()
        },
        "proyek_dengan_lebih_dari_satu_catatan": int((per_proj > 1).sum()),
        "baris_event": int(len(supply_event)),
        "proyek_distinct_event": int(len(ev_per_proj)),
        "event_per_proyek_distribusi": {
            str(k): int(v) for k, v in ev_per_proj.value_counts().sort_index().head(12).items()
        },
        "duplicate_grain_flag_event": int(supply_event["duplicate_grain_flag"].sum())
        if "duplicate_grain_flag" in supply_event.columns else None,
        "state_as_of_sample": sorted(supply_latest["state_as_of"].astype(str).unique())[:5]
        if "state_as_of" in supply_latest.columns else None,
        "state_as_of_min_max": [str(supply_latest["state_as_of"].min()), str(supply_latest["state_as_of"].max())]
        if "state_as_of" in supply_latest.columns else None,
        "state_year_distribusi": {
            str(k): int(v) for k, v in supply_latest["state_year"].value_counts().sort_index().items()
        } if "state_year" in supply_latest.columns else None,
        "metric_basis": {k: int(v) for k, v in supply_latest["metric_basis"].value_counts().items()}
        if "metric_basis" in supply_latest.columns else None,
        "is_stock_snapshot": {str(k): int(v) for k, v in supply_latest["is_stock_snapshot"].value_counts().items()}
        if "is_stock_snapshot" in supply_latest.columns else None,
        "kolom_tersedia": sorted(supply_latest.columns.tolist()),
    }

    # ---------------- D4: anomali Samarinda --------------------------------
    g = growth.copy()
    g["periode"] = g["period"].astype(str)
    sam = g[(g["area"].astype(str).str.upper() == "SAMARINDA") & (g["periode"] == "2022Q3")]
    idx = index.copy()
    idx["periode"] = idx["period"].astype(str)
    sam_idx = idx[(idx["area"].astype(str).str.upper() == "SAMARINDA") & (idx["periode"] == "2022Q3")]
    res["D4_anomali"] = {
        "sel_samarinda_2022Q3_growth": int(len(sam)),
        "sel_samarinda_2022Q3_index": int(len(sam_idx)),
        "vintage": {str(k): int(v) for k, v in sam["vintage"].value_counts().items()},
        "building_type": {str(k): int(v) for k, v in sam["building_type"].value_counts().items()},
        "qc_flag_sekarang": {str(k): int(v) for k, v in sam["qc_flag"].value_counts().items()},
        "kolom_anomali_ada_di_silver": [c for c in growth.columns if "anomaly" in c or "forecast" in c],
        "nilai_growth": sam[
            ["building_type", "vintage", "growth_type", "growth_value_pct", "qc_flag"]
        ].to_dict("records"),
        "nilai_index": sam_idx[["building_type", "vintage", "index_value"]].to_dict("records"),
    }

    (OUT / "audit_evidence.json").write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
    print(json.dumps({k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in list(v.items())[:6]})
                      for k, v in res.items()}, indent=2, default=str)[:4000])
    print("\ntulis", OUT / "audit_evidence.json")


if __name__ == "__main__":
    main()
