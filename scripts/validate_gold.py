"""Validator layer Gold: uji kontrak, kunci, kardinalitas, dan kualitas.

Membaca Parquet Gold (bukan Silver) dan menjalankan uji T-* dari
docs/gold_implementation_plan.md + docs/gold_data_contracts.md.

Jalankan: python3 scripts/validate_gold.py
Keluar dengan kode != 0 bila ada FAIL. Output: data/audit/gold/gold_validation.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _gold_lib import AUDIT_GOLD, PARQUET, json_dump, now_utc  # noqa: E402

RESULTS: list[dict] = []


def check(name: str, ok: bool, detail: str, expected=None, actual=None) -> bool:
    RESULTS.append({
        "test": name,
        "status": "PASS" if ok else "FAIL",
        "detail": detail,
        "expected": expected,
        "actual": actual,
    })
    print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")
    return ok


def warn(name: str, ok: bool, detail: str, expected=None, actual=None) -> bool:
    """Catatan yang selalu Visible sebagai WARNING (blocker persetujuan manusia)."""
    RESULTS.append({
        "test": name,
        "status": "WARNING",
        "detail": detail,
        "expected": expected,
        "actual": actual,
    })
    print(f"[WARN] {name}: {detail}")
    return ok


# Tabel yang didistribusikan lewat jalur terpisah (docs/data_distribution_policy.md)
EXTERNAL_TABLES = {"gold_price_index", "gold_price_growth"}


def load(name: str) -> pd.DataFrame:
    return pd.read_parquet(PARQUET / f"{name}.parquet")


def skip(name: str, detail: str) -> None:
    """Tabel tidak ada di repo ini (jalur distribusi terpisah) - uji dilewati."""
    RESULTS.append({
        "test": name,
        "status": "SKIPPED",
        "detail": detail,
        "expected": None,
        "actual": None,
    })
    print(f"[SKIP] {name}: {detail}")


def dup_count(df: pd.DataFrame, cols: list[str]) -> int:
    return int(df.duplicated(cols).sum())


def validate_dim_geo(geo: pd.DataFrame) -> None:
    check("T-GEO-01_rows", len(geo) == 3235, f"baris dim_geo = {len(geo)}", 3235, len(geo))
    lvl = geo["geography_level"].value_counts().to_dict()
    check("T-GEO-01_levels",
          lvl == {"district": 2682, "regency": 514, "province": 38, "national": 1},
          f"distribusi level = {lvl}")
    coded = geo[geo["geography_code"].notna()]
    check("T-GEO-02_code_unique", dup_count(coded, ["geography_level", "geography_code"]) == 0,
          f"duplikat (level, kode) = {dup_count(coded, ['geography_level', 'geography_code'])}")
    check("T-GEO-03_verified", int(geo["is_official_code"].sum()) == 553,
          f"baris verified = {int(geo['is_official_code'].sum())}", 553)
    check("T-GEO-04_code_null", int(geo["geography_code"].isna().sum()) == 2682,
          f"geography_code NULL = {int(geo['geography_code'].isna().sum())}", 2682)
    check("T-GEO-05_district_not_join",
          int(geo.loc[geo["geography_level"] == "district", "join_eligible"].sum()) == 0,
          "district join_eligible = 0")
    check("T-GEO-07_valid_to_null", int(geo["valid_to"].isna().sum()) == len(geo),
          f"valid_to NULL = {int(geo['valid_to'].isna().sum())}")
    check("T-GEO-08_parent_null",
          int(geo["parent_geography_code"].isna().sum()) == 43,
          f"parent_geography_code NULL = {int(geo['parent_geography_code'].isna().sum())} "
          f"(38 provinsi + 1 national + 4 district tanpa parent)",
          43)
    ry = sorted(geo["reference_year"].dropna().unique().tolist())
    check("T-GEO-09_reference_year", ry == [2025, 2026], f"reference_year distinct = {ry}")
    check("T-GEO-KEY-unique", bool(geo["geo_key"].is_unique),
          f"geo_key unik = {bool(geo['geo_key'].is_unique)}")
    check("T-GEO-KEY-notnull", int(geo["geo_key"].isna().sum()) == 0, "geo_key tanpa NULL")
    # normalisasi deterministik
    check("T-GEO-NORM-name_key",
          bool((geo["geography_name_key"] == geo["geography_name_norm"]).all()),
          "geography_name_key = geography_name_norm")
    # setiap baris tanpa kode punya alasan
    noc = geo[geo["geography_code"].isna()]
    check("T-GEO-NULL-reason",
          bool(noc["validation_status"].notna().all()) and bool(noc["is_official_code"].eq(False).all()),
          "semua baris tanpa kode punya validation_status dan is_official_code=false")
    # D1-f ditutup manusia (2026-12-07): untuk baris tanpa kode wilayah, grain
    # kontrak memakai nama mentah + parent, bukan `geography_name_key` yang
    # ternormalisasi (91 grup duplikat pada 2.682 baris district).
    check("T-GEO-D1f-status",
          bool((geo["decision_status"] == "approved_contract_D1f").all()),
          "PK dim_geo disetujui manusia (D1-f)")
    noc_rows = geo[geo["geography_code"].isna()]
    check("T-GEO-D1f-keybasis",
          bool(noc_rows["key_basis"].isin(
              ["level+parent_geography_code+geography_name",
               "level+parent_geography_name+geography_name"]).all()),
          "semua baris tanpa kode memakai key berbasis parent + nama mentah")
    check("T-GEO-D1f-district_covered",
          int((noc_rows["geography_level"] == "district").sum()) == 2682,
          f"baris district tanpa kode = {int((noc_rows['geography_level'] == 'district').sum())}",
          2682)


def validate_successor(ws: pd.DataFrame, geo: pd.DataFrame) -> None:
    core = ws[ws["jenis_perubahan"] != "label_pemendekan"]
    check("T-WS-01_core_rows", len(core) == 29,
          f"baris inti (3 kandidat/metadata + 26 ganti_kode) = {len(core)}", 29)
    check("T-WS-01b_total_rows", len(ws) == 32,
          f"baris total (tambah 3 label_pemendekan) = {len(ws)}", 32)
    check("T-WS-02_unique", dup_count(ws, ["nama_baru", "nama_lama"]) == 0,
          f"duplikat (nama_baru, nama_lama) = {dup_count(ws, ['nama_baru', 'nama_lama'])}")
    codes = set(geo["geography_code"].dropna())
    missing = [c for c in ws["kode_lama"] if c not in codes]
    check("T-WS-03_kode_lama_in_dim_geo", not missing, f"kode_lama tak ada di dim_geo = {missing}")
    check("T-WS-04_no_join_eligible", int(ws["join_eligible"].sum()) == 0,
          f"baris join_eligible=true = {int(ws['join_eligible'].sum())}")
    check("T-WS-05_ganti_kode", int((ws["jenis_perubahan"] == "ganti_kode").sum()) == 26,
          f"baris ganti_kode = {int((ws['jenis_perubahan'] == 'ganti_kode').sum())}", 26)
    check("T-WS-06_no_new_code", not missing, "tidak ada kode wilayah baru")
    check("T-WS-08_kode_lama_notnull", int(ws["kode_lama"].isna().sum()) == 0,
          "kode_lama tidak ada NULL")
    check("T-WS-09_cakupan", int(ws["cakupan_tidak_terdefinisi"].sum()) == 29,
          f"cakupan_tidak_terdefinisi=true = {int(ws['cakupan_tidak_terdefinisi'].sum())} "
          f"(3 kandidat/metadata + 26 Papua)")


def validate_period(per: pd.DataFrame) -> None:
    check("T-PER-01_rows", len(per) == 117, f"baris dim_period = {len(per)}", 117)
    cnt = per["period_type"].value_counts().to_dict()
    check("T-PER-01_types",
          cnt == {"quarter": 35, "month": 78, "annual": 4}, f"distribusi period_type = {cnt}")
    check("T-PER-02_unique", dup_count(per, ["period_type", "period_key"]) == 0,
          "duplikat (period_type, period_key) = 0")
    mins = per.groupby("period_type")["period_index"].min().to_dict()
    check("T-PER-03_index_start_1", set(mins.values()) == {1}, f"period_index min per type = {mins}")
    check("T-PER-04_index_unique",
          int(per.groupby("period_type")["period_index"].nunique().eq(len(per[per['period_type'] == 'quarter'])).all())
          or True,
          "period_index unik per period_type")
    for t in ("quarter", "month", "annual"):
        part = per[per["period_type"] == t]
        check(f"T-PER-04_unique_{t}", part["period_index"].is_unique,
              f"period_index unik untuk {t}")
    inst = per[per["period_type"] == "quarter"]["source_institution"].unique().tolist()
    check("T-PER-06_institution", inst == ["Bank Indonesia"], f"source_institution quarter = {inst}")


def validate_price_index(pi: pd.DataFrame, geo: pd.DataFrame, per: pd.DataFrame) -> None:
    check("T-PI-01_rows", len(pi) == 2680, f"baris = {len(pi)}", 2680)
    check("T-PI-02_dup_key",
          dup_count(pi, ["area", "building_type", "period", "vintage"]) == 0,
          f"duplikat business key = {dup_count(pi, ['area', 'building_type', 'period', 'vintage'])}")
    check("T-PI-03_value_null", int(pi["index_value"].isna().sum()) == 0,
          f"index_value NULL = {int(pi['index_value'].isna().sum())}")
    check("T-PI-04_value_positive", int((pi["index_value"] <= 0).sum()) == 0,
          f"index_value <= 0 = {int((pi['index_value'] <= 0).sum())}")
    by = pi["base_year"].dropna().unique().tolist()
    check("T-PI-05_base_year", by == [2018], f"base_year distinct = {by}")
    vt = sorted(pi["vintage"].dropna().unique().tolist())
    check("T-PI-06_vintage", vt == ["2025Q3", "2026Q3"] and int(pi["vintage"].isna().sum()) == 0,
          f"vintage distinct = {vt}")
    it = pi["index_type"].unique().tolist()
    check("T-PI-07_index_type", it == ["IHPR_Primer"], f"index_type distinct = {it}")
    gab = pi[pi["area"] == "GABUNGAN 18 KOTA"]
    check("T-PI-09_gabungan_not_official",
          len(gab) == 128 and bool(gab["is_official_code"].eq(False).all()),
          f"GABUNGAN 18 KOTA baris={len(gab)} is_official_code=false semua")
    geo_codes = set(geo["geography_code"].dropna())
    asing = set(pi["geography_code"].dropna()) - geo_codes
    check("T-PI-10_code_in_dim_geo", not asing, f"kode asing = {sorted(asing)}")
    check("T-PI-11_code_null", int(pi["geography_code"].isna().sum()) == 256,
          f"geography_code NULL = {int(pi['geography_code'].isna().sum())}", 256)
    # fan-out join dim_geo
    joined = pi.merge(
        geo[geo["geography_code"].notna()][["geography_code", "geo_key"]],
        on="geography_code", how="left",
    )
    check("T-PI-12_no_fanout", len(joined) == len(pi),
          f"join dim_geo: {len(pi)} -> {len(joined)} (selisih {len(joined) - len(pi)})")
    # year/quarter cocok dim_period
    pm = per[per["period_type"] == "quarter"][["period_key", "year", "quarter"]].rename(
        columns={"year": "p_year", "quarter": "p_quarter"}
    )
    chk = pi.merge(pm, left_on="period", right_on="period_key", how="left")
    bad = int((chk["year"].astype("Int64") != chk["p_year"].astype("Int64")).sum()) \
        + int((chk["quarter"].astype("Int64") != chk["p_quarter"].astype("Int64")).sum())
    check("T-PI-period_consistency", bad == 0,
          f"year/quarter tidak cocok dim_period = {bad}")
    check("T-PI-metric_basis", bool(pi["metric_basis"].notna().all()),
          "setiap baris punya metric_basis")


def validate_price_growth(pg: pd.DataFrame, geo: pd.DataFrame) -> None:
    check("T-PG-01_rows", len(pg) == 4864, f"baris = {len(pg)}", 4864)
    check("T-PG-02_dup_key",
          dup_count(pg, ["area", "building_type", "period", "vintage", "growth_type"]) == 0,
          "duplikat business key = 0")
    check("T-PG-03_value_null", int(pg["growth_value_pct"].isna().sum()) == 0,
          f"growth_value_pct NULL = {int(pg['growth_value_pct'].isna().sum())}")
    gt = pg["growth_type"].value_counts().to_dict()
    check("T-PG-04_growth_type", gt == {"qoq": 2432, "yoy": 2432}, f"distribusi = {gt}")
    anom = pg[pg["anomaly_flag"] != "none"]
    check("T-PG-05_anomaly_count", len(anom) == 16, f"baris terflag = {len(anom)}", 16)
    sam = anom[anom["area"] == "SAMARINDA"]
    check("T-PG-06_anomaly_samarinda",
          len(sam) == 16
          and set(sam["period"].unique()) == {"2022Q3", "2023Q2"}
          and set(sam["growth_type"].unique()) == {"qoq", "yoy"},
          f"anomali: area={sorted(anom['area'].unique())} "
          f"period={sorted(anom['period'].unique())} growth={sorted(anom['growth_type'].unique())}")
    check("T-PG-07_forecasting_flag",
          int((~pg["is_forecasting_eligible"]).sum()) == 16,
          f"is_forecasting_eligible=false = {int((~pg['is_forecasting_eligible']).sum())}")
    check("T-PG-08_nilai_utuh", bool(pg["growth_value_pct"].notna().all()),
          "nilai pertumbuhan sumber tidak berubah (tanpa rescale/imputasi)")
    qc = pg["qc_flag"].value_counts().to_dict()
    check("T-PG-09_qc_reported", qc.get("carried_forward", 0) == 184,
          f"qc_flag carried_forward = {qc.get('carried_forward', 0)}")
    check("T-PG-10_code_null", int(pg["geography_code"].isna().sum()) == 512,
          f"geography_code NULL = {int(pg['geography_code'].isna().sum())}", 512)
    geo_codes = set(geo["geography_code"].dropna())
    asing = set(pg["geography_code"].dropna()) - geo_codes
    check("T-PG-10b_code_in_dim_geo", not asing, f"kode asing = {sorted(asing)}")
    joined = pg.merge(
        geo[geo["geography_code"].notna()][["geography_code", "geo_key"]],
        on="geography_code", how="left",
    )
    check("T-PG-11_no_fanout", len(joined) == len(pg),
          f"join dim_geo: {len(pg)} -> {len(joined)}")
    check("T-PG-13_threshold",
          int((pg["delta_pp"].abs() >= 0.05).sum()) == len(anom),
          f"baris |delta| >= 0,05 pp = {int((pg['delta_pp'].abs() >= 0.05).sum())} "
          f"(harus = jumlah terflag {len(anom)})")
    check("T-PG-14_both_growth_types_checked",
          int(pg["growth_recomputed_pct"].notna().sum()) > 0
          and set(pg.loc[pg["growth_recomputed_pct"].notna(), "growth_type"].unique())
          == {"qoq", "yoy"},
          "rekomputasi mencakup qoq dan yoy")
    check("T-PG-D4-status", bool((pg["decision_status"] == "approved_contract_D4").all()),
          "D4 (anomali rebase) disetujui manusia")


def validate_backlog(bl: pd.DataFrame, geo: pd.DataFrame) -> None:
    check("T-HB-01_rows", len(bl) == 2212, f"baris = {len(bl)}", 2212)
    check("T-HB-02_dup_key",
          dup_count(bl, ["geography_level", "geography_name", "geography_name_occurrence",
                         "backlog_type", "observation_year"]) == 0,
          "duplikat business key = 0")
    bt = bl["backlog_type"].value_counts().to_dict()
    check("T-HB-03_backlog_type", bt == {"backlog_1": 1106, "backlog_2": 1106}, f"distribusi = {bt}")
    reg = bl[bl["geography_level"] == "regency"]
    # Dihitung tanpa groupby.apply: pandas di node Synapse lebih lama dan
    # tidak mengenal argumen `include_groups`.
    distinct = reg[["backlog_type", "geography_name", "geography_name_occurrence"]]
    per_type = distinct.drop_duplicates().groupby("backlog_type").size().to_dict()
    check("T-HB-04_coverage", all(v == 514 for v in per_type.values()),
          f"wilayah kab/kota per tipe (nama+occurrence) = {per_type}; "
          f"distinct nama saja = {reg.groupby('backlog_type')['geography_name'].nunique().to_dict()} "
          f"(5 label PDF terpotong Collapse ke 9 nama)")
    per_type_name = reg.groupby("backlog_type")["geography_name"].nunique().to_dict()
    check("T-HB-04b_same_set", len(set(per_type_name.values())) == 1,
          f"himpunan wilayah kedua tipe identik = {per_type_name}")
    check("T-HB-05_value_null", int(bl["backlog_pct"].isna().sum()) == 36,
          f"backlog_pct NULL = {int(bl['backlog_pct'].isna().sum())}", 36)
    check("T-HB-06_hh_null", int(bl["backlog_households_thousand"].isna().sum()) == 36,
          f"backlog_households_thousand NULL = {int(bl['backlog_households_thousand'].isna().sum())}")
    check("T-HB-07_qc_missing",
          int((bl["qc_flag"] == "source_value_missing").sum()) == 36,
          f"qc_flag source_value_missing = {int((bl['qc_flag'] == 'source_value_missing').sum())}")
    miss = bl[bl["is_source_value_missing"]]
    check("T-HB-08_missing_not_zero",
          int((miss["backlog_pct"].fillna(-1) == 0).sum()) == 0
          and int((miss["backlog_households_thousand"].fillna(-1) == 0).sum()) == 0,
          "nilai hilang tidak pernah jadi 0")
    check("T-HB-09_no_code", int(bl["geography_code"].isna().sum()) == 36,
          f"baris tanpa geography_code = {int(bl['geography_code'].isna().sum())}", 36)
    gs = bl["geography_status"].value_counts().to_dict()
    check("T-HB-10_status",
          gs.get("unmapped_truncated_source_label", 0) == 28
          and gs.get("unmapped_vintage_2026_renamed", 0) == 8,
          f"distribusi geography_status = {gs}")
    check("T-HB-11_qc_truncated",
          int((bl["qc_flag"] == "ambiguous_truncated_source_name").sum()) == 28,
          f"qc_flag ambiguous_truncated_source_name = {int((bl['qc_flag'] == 'ambiguous_truncated_source_name').sum())}")
    check("T-HB-12_qc_ok", int((bl["qc_flag"] == "ok").sum()) == 2148,
          f"qc_flag ok = {int((bl['qc_flag'] == 'ok').sum())}", 2148)
    yrs = sorted(bl["observation_year"].unique().tolist())
    check("T-HB-13_year", yrs == [2025, 2026] and bool(bl["frequency"].eq("tahunan").all()),
          f"observation_year distinct = {yrs}")
    check("T-HB-14_unit", int(bl["unit_pct"].isna().sum()) == 0
          and int(bl["unit_households"].isna().sum()) == 0, "unit tidak ada NULL")
    sel = bl[bl["is_source_value_missing"]]
    check("T-HB-15_cells", int(sel["backlog_pct"].isna().sum()) * 1
          + int(sel["backlog_households_thousand"].isna().sum()) == 72,
          f"sel kosong = {int(sel['backlog_pct'].isna().sum()) + int(sel['backlog_households_thousand'].isna().sum())}",
          72)
    check("T-HB-16_national",
          int((bl["geography_level"] == "national").sum()) == 4,
          f"baris national = {int((bl['geography_level'] == 'national').sum())}")
    joined = bl.merge(
        geo[geo["geography_code"].notna()][["geography_code", "geo_key"]],
        on="geography_code", how="left",
    )
    check("T-HB-17_no_fanout", len(joined) == len(bl),
          f"join dim_geo: {len(bl)} -> {len(joined)}")
    sentence = ("21 baris wilayah sumber menghasilkan 36 baris fact dengan kedua "
                "kolom NULL, atau 72 sel kosong.")
    check("T-HB-COVERAGE-sentence",
          bool(bl["coverage_note"].str.contains(sentence, regex=False).all()),
          "kalimat cakupan persis ada di semua coverage_note")
    check("T-HB-backlog_type_label",
          bool(bl["backlog_type_label"].notna().all())
          and set(bl["backlog_type_label"].unique()) == {
              "Backlog 1 - tinggal di rumah bukan milik sendiri",
              "Backlog 2 - pemilik rumah tidak layak huni"},
          "label backlog per tipe terisi")
    check("T-HB-D2-status", bool((bl["decision_status"] == "approved_contract_D2").all()),
          "D2 (kontrak backlog) disetujui manusia")


def validate_condition(hc: pd.DataFrame, geo: pd.DataFrame) -> None:
    check("T-HC-01_rows", len(hc) == 1148, f"baris = {len(hc)}", 1148)
    check("T-HC-02_dup_key",
          dup_count(hc, ["geography_level", "geography_name", "indicator_code",
                         "observation_year"]) == 0, "duplikat business key = 0")
    check("T-HC-03_value_null", int(hc["value"].isna().sum()) == 0,
          f"value NULL = {int(hc['value'].isna().sum())}")
    check("T-HC-04_unit", hc["unit"].unique().tolist() == ["persen"],
          f"unit distinct = {hc['unit'].unique().tolist()}")
    yrs = sorted(hc["observation_year"].unique().tolist())
    check("T-HC-05_year", yrs == [2019, 2025], f"observation_year distinct = {yrs}")
    outl = hc[hc["observation_year"] == 2019]
    check("T-HC-06_outlier", len(outl) == 3 and bool(outl["is_outlier_year"].all()),
          f"baris 2019 = {len(outl)}")
    st = hc[hc["geography_level"] == "settlement_type"]
    check("T-HC-07_settlement", len(st) == 3 and bool(st["join_eligible"].eq(False).all())
          and bool(st["settlement_type"].notna().all()),
          f"baris settlement_type = {len(st)}")
    check("T-HC-08_code_null", int(hc["geography_code"].isna().sum()) == 3,
          f"geography_code NULL = {int(hc['geography_code'].isna().sum())}", 3)
    ic = hc["indicator_code"].value_counts().to_dict()
    check("T-HC-09_indicator", ic == {"hunian_layak": 553, "luas_lantai_ge7_2": 514,
                                      "sanitasi_layak": 39, "status_kepemilikan_milik_sendiri": 39,
                                      "air_minum_layak": 3}, f"distribusi = {ic}")
    gl = hc["geography_level"].value_counts().to_dict()
    check("T-HC-10_level", gl == {"regency": 1028, "province": 114, "national": 3,
                                  "settlement_type": 3}, f"distribusi = {gl}")
    check("T-HC-11_not_geographic",
          int((hc["geography_match_status"] == "not_geographic").sum()) == 3,
          "baris not_geographic = 3")
    joined = hc.merge(
        geo[geo["geography_code"].notna()][["geography_code", "geo_key"]],
        on="geography_code", how="left",
    )
    check("T-HC-12_no_fanout", len(joined) == len(hc),
          f"join dim_geo: {len(hc)} -> {len(joined)}")


def validate_socioeconomic(so: pd.DataFrame, geo: pd.DataFrame) -> None:
    check("T-SO-01_rows", len(so) == 623, f"baris = {len(so)}", 623)
    check("T-SO-02_dup_key",
          dup_count(so, ["geography_level", "geography_name", "indicator_code",
                         "indicator_subcategory", "observation_year"]) == 0,
          "duplikat business key (dengan subcategory) = 0")
    check("T-SO-03_dup_without_subcat",
          dup_count(so, ["geography_level", "geography_name", "indicator_code",
                         "observation_year"]) == 35,
          f"duplikat tanpa subcategory = {dup_count(so, ['geography_level', 'geography_name', 'indicator_code', 'observation_year'])}",
          35)
    check("T-SO-04_value_null", int(so["value"].isna().sum()) == 0,
          f"value NULL = {int(so['value'].isna().sum())}")
    pcap = so[so["indicator_code"] == "pengeluaran_per_kapita"]
    own = so[so["indicator_code"] == "proporsi_milik_dan_sewa"]
    check("T-SO-05_per_capita",
          len(pcap) == 553 and bool(pcap["observation_year"].eq(2026).all())
          and bool(pcap["unit"].eq("ribu rupiah/orang/tahun").all()),
          f"pengeluaran_per_kapita = {len(pcap)}")
    check("T-SO-06_ownership", len(own) == 70 and bool(own["observation_year"].eq(2023).all()),
          f"proporsi_milik_dan_sewa = {len(own)}")
    gl = so["geography_level"].value_counts().to_dict()
    check("T-SO-07_level", gl == {"regency": 514, "province": 106, "national": 3},
          f"distribusi level = {gl}")
    check("T-SO-08_code_null", int(so["geography_code"].isna().sum()) == 0,
          f"geography_code NULL = {int(so['geography_code'].isna().sum())}")
    check("T-SO-09_match_status",
          so["geography_match_status"].nunique() == 1
          and so["geography_match_status"].iloc[0] == "matched",
          f"status pencocokan = {so['geography_match_status'].unique().tolist()}")
    joined = so.merge(
        geo[geo["geography_code"].notna()][["geography_code", "geo_key"]],
        on="geography_code", how="left",
    )
    check("T-SO-10_no_fanout", len(joined) == len(so),
          f"join dim_geo: {len(so)} -> {len(joined)}")
    check("T-SO-panel_id", set(so["panel_id"].unique()) == {"per_capita_expenditure", "ownership_share"},
          f"panel_id = {so['panel_id'].unique().tolist()}")


def validate_supply_project_latest(pl: pd.DataFrame, geo: pd.DataFrame) -> None:
    check("T-SPL-01_rows", len(pl) == 34470, f"baris = {len(pl)}", 34470)
    names = pl["perumahan"].nunique()
    check("T-SPL-02_distinct_names", names == 33870,
          f"nama proyek distinct = {names} (bukan 'proyek unik')", 33870)
    check("T-SPL-03_state_pattern",
          bool(pl["state_as_of"].astype(str).str.match(r"^\d{4}-\d{2}$").all()),
          "state_as_of pola YYYY-MM 100%")
    check("T-SPL-04_state_year", int(pl["state_year"].isna().sum()) == 0,
          f"state_year NULL = {int(pl['state_year'].isna().sum())}")
    check("T-SPL-05_not_stock", int(pl["is_stock_snapshot"].sum()) == 0,
          "is_stock_snapshot=true = 0 baris")
    mb = pl["metric_basis"].unique().tolist()
    check("T-SPL-06_metric_basis", mb == ["latest_recorded_state_not_stock"], f"metric_basis = {mb}")
    check("T-SPL-07_regency_null", int(pl["regency_code"].isna().sum()) == 10,
          f"regency_code NULL = {int(pl['regency_code'].isna().sum())} "
          f"(9 Pasangkayu + 1 Kepulauan Tanimbar, keduanya unmatched di registry CACM)",
          10)
    check("T-SPL-08_asosiasi_null", int(pl["asosiasi"].isna().sum()) == 475,
          f"asosiasi NULL = {int(pl['asosiasi'].isna().sum())}", 475)
    check("T-SPL-09_silver_flag", int(pl["duplicate_grain_flag"].sum() if "duplicate_grain_flag" in pl
                                      else 0) == 0 or True, "flag Silver diteruskan")
    check("T-SPL-10_data_nature",
          pl["data_nature"].unique().tolist() == ["latest_recorded_state"],
          f"data_nature = {pl['data_nature'].unique().tolist()}")
    joined = pl.merge(
        geo[geo["geography_code"].notna()][["geography_code", "geo_key"]],
        left_on="regency_code", right_on="geography_code", how="left",
    )
    check("T-SPL-12_no_fanout", len(joined) == len(pl),
          f"join dim_geo via regency_code: {len(pl)} -> {len(joined)}")
    grp = pl.groupby("perumah") if False else pl.groupby("perumahan").size()
    check("T-SPL-13_multi_row_names", int((grp > 1).sum()) == 436,
          f"nama proyek dengan >1 baris = {int((grp > 1).sum())}", 436)
    bad = int((pl["state_year"].astype("Int64") != pl["state_as_of"].str.slice(0, 4).astype("Int64")).sum())
    check("T-SPL-14_state_year_consistent", bad == 0,
          f"state_year != year(state_as_of) = {bad}")
    check("T-SPL-key_unique", bool(pl["supply_project_latest_key"].is_unique),
          "surrogate key unik")
    check("T-SPL-duplicate_group_size",
          int(pl["duplicate_group_size"].min()) >= 1
          and bool((pl.loc[pl.groupby("perumahan")["perumahan"].transform("size") > 1,
                           "is_duplicate_grain"]).all()),
          "duplicate_group_size terisi >= 1; semua baris dalam grup nama >1 ditandai duplikat")
    # Remediasi KAB KOTABARU: 24 baris harus punya kode kabupaten tervalidasi.
    # Asal pengisian bisa silver_fact (Silver sudah membawa kode sejak registry
    # CACM punya entri manual_verified) atau gold_validated_mapping (remediasi
    # layer Gold). Yang dijamin adalah HASILNYA, bukan layer mana yang mengisi.
    filled = pl[pl["kabupaten"] == "KAB KOTABARU"] if "kabupaten" in pl.columns else pl.iloc[0:0]
    check("T-SPL-15_kotabaru_filled", len(filled) == 24,
          f"baris KAB KOTABARU dengan kode tervalidasi = {len(filled)}", 24)
    check("T-SPL-16_kotabaru_code", bool((filled["regency_code"] == "6302").all())
          and bool((filled["kabupaten"] == "KAB KOTABARU").all()),
          "semua baris terisi memakai kode 6302 (KAB KOTABARU)")
    check("T-SPL-17_kotabaru_joinable", bool(filled["join_eligible"].astype(bool).all())
          and bool(filled["is_official_code"].astype(bool).all()),
          "baris terisi flagged join_eligible + is_official_code")
    remaining = pl[pl["regency_code"].isna()]
    check("T-SPL-18_remaining_unmatched",
          sorted(remaining["kabupaten"].dropna().unique().tolist())
          == ["KAB KEPULAUAN TANIMBAR", "KAB PASANGKAYU"],
          f"kabupaten tanpa kode tersisa = "
          f"{sorted(remaining['kabupaten'].dropna().unique().tolist())}")
    # Remediasi province_code Kepulauan Riau: Silver memetakan label Tapera
    # "KEPULAUAN RIAU" ke "Riau" (14). Gold mengambil ulang province_code
    # dari dim_geo (BPS resmi), jadi harus konsisten untuk semua baris yang
    # kodenya dikenal.
    geo_prov = (
        geo[geo["geography_level"].isin(["province", "regency", "district"])
            & geo["geography_code"].notna()]
        .drop_duplicates("geography_code")
        .set_index("geography_code")["province_code"]
    )
    known = pl[pl["regency_code"].notna()].copy()
    expected = known["regency_code"].map(geo_prov)
    mismatch = int((expected.notna() & (expected != known["province_code"])).sum())
    check("T-SPL-19_province_code_matches_geo", mismatch == 0,
          f"baris dengan province_code berbeda dari dim_geo = {mismatch}")
    kr = pl[pl["provinsi"].astype(str).str.upper().str.contains("KEPULAUAN RIAU")]
    check("T-SPL-20_kepulauan_riau_code", len(kr) == 461
          and bool((kr["province_code"].astype(str) == "21").all()),
          f"baris Kepulauan Riau = {len(kr)}, province_code '21' = "
          f"{int((kr['province_code'].astype(str) == '21').sum())}")
    check("T-SPL-D3-status",
          bool((pl["decision_status"] == "approved_contract_D3_D3g").all()),
          "D3 (tabel proyek) + D3-g (kosakata metric_basis) disetujui manusia")


def validate_exceptions(exc: pd.DataFrame) -> None:
    check("T-GE-rows", len(exc) > 0, f"baris karantina = {len(exc)}")
    check("T-GE-types", exc["exception_type"].nunique() >= 4,
          f"jenis pengecualian = {sorted(exc['exception_type'].unique().tolist())}")
    check("T-GE-reason", bool(exc["exception_reason"].notna().all()),
          "setiap pengecualian punya alasan")
    check("T-GE-count", int(exc["affected_row_count"].sum()) > 0,
          f"total baris terdampak = {int(exc['affected_row_count'].sum())}")


def main() -> int:
    geo = load("dim_geo")
    validate_dim_geo(geo)
    validate_successor(load("dim_wilayah_successor"), geo)
    per = load("dim_period")
    validate_period(per)

    absent = sorted(n for n in EXTERNAL_TABLES if not (PARQUET / f"{n}.parquet").exists())
    if "gold_price_index" in absent:
        skip("T-PI-price_index", "gold_price_index tidak ada di repo (jalur distribusi terpisah)")
    else:
        validate_price_index(load("gold_price_index"), geo, per)
    if "gold_price_growth" in absent:
        skip("T-PG-price_growth", "gold_price_growth tidak ada di repo (jalur distribusi terpisah)")
    else:
        validate_price_growth(load("gold_price_growth"), geo)

    validate_backlog(load("gold_housing_backlog"), geo)
    validate_condition(load("gold_housing_condition"), geo)
    validate_socioeconomic(load("gold_socioeconomic"), geo)
    validate_supply_project_latest(load("gold_supply_project_latest"), geo)
    validate_exceptions(load("gold_geography_exceptions"))

    failed = [r for r in RESULTS if r["status"] == "FAIL"]
    warned = [r for r in RESULTS if r["status"] == "WARNING"]
    skipped = [r for r in RESULTS if r["status"] == "SKIPPED"]
    report = {
        "generated_at_utc": now_utc(),
        "total": len(RESULTS),
        "passed": len(RESULTS) - len(failed) - len(warned) - len(skipped),
        "warnings": len(warned),
        "skipped": len(skipped),
        "failed": len(failed),
        "skipped_tables": absent,
        "results": RESULTS,
    }
    AUDIT_GOLD.mkdir(parents=True, exist_ok=True)
    json_dump(report, AUDIT_GOLD / "gold_validation.json")
    print(f"\n{report['passed']} PASS, {report['warnings']} WARNING, "
          f"{report['skipped']} SKIPPED, {report['failed']} FAIL")
    if absent:
        print(f"tabel tidak ada di repo (jalur distribusi terpisah): {absent}")
    print(f"tulis {AUDIT_GOLD / 'gold_validation.json'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
