"""Silver Layer - BPS (Statistik Perumahan 2026 + tabel statistik BPS).

Builds
  fact_housing_backlog    : backlog 1 (belum memiliki rumah) & backlog 2 (tidak layak huni)
  fact_housing_condition  : indikator kondisi hunian (hunian layak, luas lantai, sanitasi, air minum, kepemilikan)
  fact_socioeconomic      : pengeluaran per kapita + proporsi status kepemilikan

Rules applied
  * Tahun observasi, level geografis, satuan, definisi, dan nama tabel sumber dipertahankan.
  * Data tahunan TIDAK diubah menjadi triwulanan.
  * Level geografis dan kode wilayah DITENTUKAN dari `kode_mentah` (kunci payload BPS),
    bukan dari tebakan nama. Silver v1 memakai heuristik jumlah kata ("nama <= 3 kata =
    provinsi") sehingga 571 dari 668 baris sosioekonomi salah label.
  * Backlog PDF tidak punya kode wilayah: pemetaan lewat nama. Label yang terpotong
    (satu label untuk beberapa wilayah) DIKARANTINA, bukan dipaksa ke satu kode.
  * Label sumber yang rusak (sisa kolom PDF "NA NA") diperbaiki; teks mentahnya disimpan
    di `geography_name_source`.
  * Wilayah yang hilang TIDAK diisi estimasi; hanya dicatat di laporan cakupan.

Run: python3 scripts/build_silver_bps.py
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

BPS_SILVER = SILVER / "bps"
DIMS = SILVER / "dimensions"

# Kategori status kepemilikan pada tabel BPS "Proporsi ... milik dan sewa kontrak".
# Label diambil dari judul tabel resmi BPS; kode var (75/76) diambil dari kunci payload.
SUBCATEGORY_BY_VAR_CODE = {
    "75": "Milik Sendiri",
    "76": "Sewa/Kontrak",
}

INDICATOR_DEFS = {
    "hunian_layak": (
        "Persentase rumah tangga yang memiliki akses terhadap hunian yang layak",
        "persen", "BPS Statistics Table 11.1.1.(a)"),
    "luas_lantai_ge7_2": (
        "Persentase rumah tangga dengan luas lantai per kapita >= 7,2 m2",
        "persen", "BPS Statistics Table"),
    "luas_lantai_ge7_2_per_kapita": (
        "Rata-rata luas lantai per kapita (>= 7,2 m2)",
        "m2 per kapita", "BPS Statistics Table"),
    "sanitasi_layak": (
        "Persentase rumah tangga dengan akses layanan sanitasi layak",
        "persen", "BPS Statistics Table"),
    "air_minum_layak": (
        "Proporsi akses air minum layak dan berkelanjutan (40% bawah)",
        "persen", "BPS Statistics Table"),
    "status_kepemilikan_milik_sendiri": (
        "Persentase rumah tangga dengan status kepemilikan bangunan milik sendiri",
        "persen", "BPS Statistics Table"),
    "proporsi_milik_dan_sewa": (
        "Proporsi rumah tangga menurut status kepemilikan (milik sendiri / sewa kontrak)",
        "persen", "BPS Statistics Table"),
    "pengeluaran_per_kapita": (
        "Pengeluaran per kapita (metode baru)",
        "ribu rupiah/orang/tahun", "BPS Statistics Table"),
}


def load_bps_tables() -> dict[str, pd.DataFrame]:
    out = {}
    folder = PROCESSED / "bps_tables"
    for p in sorted(folder.glob("*.csv")):
        out[p.stem] = pd.read_csv(p)
    return out


def region_mapping() -> dict:
    """Mapping nama wilayah -> baris mapping (kode, nama resmi, status, level)."""
    mapping = pd.read_csv(DIMS / "mapping_tapera_geography.csv", dtype={"geography_code": "string"})
    bps = mapping[mapping["source_dataset"] == "bps_statistik_perumah_2026"]
    return {
        r.tapera_region_name: r
        for r in bps.itertuples()
    }


def dim_names() -> tuple[dict[str, str], dict[str, str]]:
    reg = pd.read_csv(DIMS / "dim_regency.csv", dtype={"regency_code": "string"})
    prov = pd.read_csv(DIMS / "dim_province.csv", dtype={"province_code": "string"})
    return (
        {r.regency_code: r.regency_name for r in reg.itertuples()},
        {p.province_code: p.province_name for p in prov.itertuples()},
    )


def geography_from_kode(kode_mentah, reg_names: dict, prov_names: dict) -> tuple:
    """Level + kode wilayah resmi dari kunci payload BPS `kode_mentah`.

    kunci = [kode provinsi][kode kabupaten][...].  '00' = baris tingkat provinsi,
    '99'+'99' = agregat nasional.
    """
    k = str(kode_mentah or "").strip()
    if len(k) < 4:
        return None, None, None, "unmatched", k
    prov, reg = k[0:2], k[2:4]
    if prov == "99" and reg == "99":
        return "national", "99", "Indonesia (agregat nasional)", "matched", k
    if reg == "00":
        name = prov_names.get(prov)
        if name is None:
            return "province", prov, None, "unmatched_code", k
        return "province", prov, name, "matched", k
    code = prov + reg
    name = reg_names.get(code)
    if name is None:
        return "regency", code, None, "unmatched_code", k
    return "regency", code, name, "matched", k


def main() -> None:
    log("=== build_silver_bps ===")
    reg_map = region_mapping()
    reg_names, prov_names = dim_names()
    tables = load_bps_tables()
    before_counts = {k: int(len(v)) for k, v in tables.items()}

    # ------------------------------------------------------------- backlog
    backlog_frames = []
    backlog_quarantine = []
    for fname in ("sp2026_backlog_provinsi.csv", "sp2026_backlog_kabkota.csv"):
        p = PROCESSED / fname
        if not p.exists():
            continue
        df = pd.read_csv(p)
        df["_name_raw"] = df["wilayah"].astype(str).str.strip()
        # ekstraksi PDF menyisakan kolom kosong sebagai "NA NA" di sel nama
        df["_name"] = df["_name_raw"].str.replace(r"\s+NA\s+NA$", "", regex=True).str.strip()
        df["_repaired"] = df["_name"] != df["_name_raw"]
        # label yang sama beberapa kali dalam satu backlog type = satu label untuk
        # beberapa wilayah (nama terpotong); occurrence dipakai agar baris tidak
        # saling menimpa saat karantina
        df["_occ"] = df.groupby(["backlog", "_name"]).cumcount() + 1
        for _, r in df.iterrows():
            name = r["_name"]
            m = reg_map.get(name)
            if m is None:
                code, official, status = None, None, "unmatched"
                level, candidates = "unknown", ""
            else:
                code = m.geography_code if pd.notna(m.geography_code) else None
                official = m.matched_official_name if pd.notna(m.matched_official_name) else None
                status = m.validation_status
                level = m.geography_level
                candidates = m.candidate_codes if hasattr(m, "candidate_codes") else ""
            base_qc = "ok"
            if r["_repaired"]:
                base_qc = "source_label_repaired"
            if status == "ambiguous_truncated_name":
                base_qc = "ambiguous_truncated_source_name"
                backlog_quarantine.append(
                    {
                        "backlog_type": r["backlog"],
                        "geography_name": name,
                        "geography_name_source": r["_name_raw"],
                        "candidate_codes": candidates,
                        "row_occurrence": int(r["_occ"]),
                    }
                )
            extraction_status = str(r.get("extraction_status", "ok"))
            for year in (2025, 2026):
                # status sel dari ekstraksi v2: nilai / NA / "-" / "..." / kosong.
                # Missing tidak pernah diubah menjadi 0.
                pct_status = str(r.get(f"value_status_persentase_{year}", ""))
                hh_status = str(r.get(f"value_status_jumlah_rt_ribu_{year}", ""))
                qc_flag = base_qc
                if extraction_status != "ok":
                    qc_flag = "extraction_quarantined"
                elif pct_status != "value" or hh_status != "value":
                    qc_flag = "source_value_missing"
                backlog_frames.append(
                    {
                        "geography_level": level,
                        "geography_code": code,
                        "geography_name": name,
                        "geography_name_source": r["_name_raw"],
                        "geography_name_occurrence": int(r["_occ"]),
                        "matched_official_name": official,
                        "geography_match_status": status,
                        "candidate_codes": candidates,
                        "qc_flag": qc_flag,
                        "backlog_type": r["backlog"],
                        "observation_year": year,
                        "value_pct": r.get(f"persentase_{year}"),
                        "households_thousand": r.get(f"jumlah_rt_ribu_{year}"),
                        "value_pct_status": pct_status,
                        "households_thousand_status": hh_status,
                        "unit_pct": "persen",
                        "unit_households": "ribu rumah tangga",
                        "extraction_status": extraction_status,
                        "source_page": r.get("source_page"),
                        "source_line": r.get("source_line"),
                        "source_text": r.get("source_text"),
                        "indicator_definition": (
                            "Backlog 1 = rumah tangga tinggal di rumah bukan milik sendiri dan tidak "
                            "memiliki rumah lain; Backlog 2 = pemilik rumah yang tidak layak huni"
                        ),
                        "source_institution": "BPS",
                        "source_publication": "Statistik Perumahan 2026 (katalog 3303002)",
                        "source_table": r["tabel"],
                        "source_file": "bps_statistik_perumah_2026.pdf",
                        "frequency": "tahunan",
                        "retrieved_at_utc": now_utc(),
                    }
                )
    fact_backlog = pd.DataFrame(backlog_frames)

    # ------------------------------------------------- housing condition
    cond_frames = []
    table_specs = [
        ("hunian_layak_per_kabupaten_kota_persen", "hunian_layak"),
        ("hunian_layak_per_provinsi_persen", "hunian_layak"),
        ("luas_lantai_ge7_2_m2_per_kapita_per_kabupaten_kota", "luas_lantai_ge7_2"),
        ("proporsi_akses_layanan_sanitasi_layak", "sanitasi_layak"),
        ("proporsi_akses_air_minum_layak_bersustainable_40_bawah", "air_minum_layak"),
        ("status_kepemilikan_bangunan_milik_sendiri_per_provinsi", "status_kepemilikan_milik_sendiri"),
    ]
    for table, indicator in table_specs:
        df = tables.get(table)
        if df is None:
            continue
        for _, r in df.iterrows():
            name = str(r["wilayah"]).strip()
            subcategory = ""
            if name in {"nan", "None", ""}:
                # tabel tanpa dimensi wilayah (mis. air minum: Perkotaan/Perdesaan)
                name = str(r.get("jenis", "")).strip()
                subcategory = name
                level, code, official = "settlement_type", None, None
                status = "not_geographic"
            else:
                level, code, official, status, _ = geography_from_kode(
                    r.get("kode_mentah"), reg_names, prov_names
                )
            definition, unit, src = INDICATOR_DEFS[indicator]
            cond_frames.append(
                {
                    "geography_level": level,
                    "geography_code": code,
                    "geography_name": name,
                    "matched_official_name": official,
                    "geography_match_status": status,
                    "source_geography_key": str(r.get("kode_mentah", "")),
                    "indicator_code": indicator,
                    "indicator_subcategory": subcategory,
                    "indicator_definition": definition,
                    "observation_year": int(r["tahun"]) if str(r["tahun"]).isdigit() else None,
                    "value": r["nilai"],
                    "unit": unit,
                    "source_institution": "BPS",
                    "source_publication": "BPS Statistics Table",
                    "source_table": table,
                    "frequency": "tahunan",
                    "retrieved_at_utc": now_utc(),
                }
            )
    fact_condition = pd.DataFrame(cond_frames)

    # ------------------------------------------------------- socioeconomic
    soc_frames = []
    for table, indicator, unit in (
        ("pengeluaran_per_kapita_disesuaikan_metode_baru", "pengeluaran_per_kapita", "ribu rupiah/orang/tahun"),
        ("proporsi_status_kepemilikan_milik_dan_sewa_kontrak_per_provinsi", "proporsi_milik_dan_sewa", "persen"),
    ):
        df = tables.get(table)
        if df is None:
            continue
        for _, r in df.iterrows():
            name = str(r["wilayah"]).strip()
            level, code, official, status, key = geography_from_kode(
                r.get("kode_mentah"), reg_names, prov_names
            )
            definition, _, src = INDICATOR_DEFS[indicator]
            var_code = str(r.get("kode_mentah", ""))[10:12]
            subcategory = SUBCATEGORY_BY_VAR_CODE.get(var_code, "")
            soc_frames.append(
                {
                    "geography_level": level,
                    "geography_code": code,
                    "geography_name": name,
                    "matched_official_name": official,
                    "geography_match_status": status,
                    "source_geography_key": key,
                    "indicator_code": indicator,
                    "indicator_subcategory": subcategory,
                    "subcategory_source": (
                        "kode var dari kunci payload BPS; label mengikuti judul tabel resmi BPS"
                        if subcategory else ""
                    ),
                    "indicator_definition": definition,
                    "observation_year": int(r["tahun"]) if str(r["tahun"]).isdigit() else None,
                    "value": r["nilai"],
                    "unit": unit,
                    "source_institution": "BPS",
                    "source_publication": "BPS Statistics Table",
                    "source_table": table,
                    "frequency": "tahunan",
                    "retrieved_at_utc": now_utc(),
                }
            )
    fact_socio = pd.DataFrame(soc_frames)

    # ------------------------------------------------------------ validation
    after = {
        "fact_housing_backlog_rows": int(len(fact_backlog)),
        "fact_housing_condition_rows": int(len(fact_condition)),
        "fact_socioeconomic_rows": int(len(fact_socio)),
        "backlog_key_duplicates": int(
            fact_backlog.duplicated(
                subset=["geography_level", "geography_name", "backlog_type",
                        "observation_year", "geography_name_occurrence"]
            ).sum()
        ),
        "condition_key_duplicates": int(
            fact_condition.duplicated(
                subset=["geography_level", "geography_name", "indicator_code", "observation_year"]
            ).sum()
        ),
        "socio_key_duplicates": int(
            fact_socio.duplicated(
                subset=["geography_level", "geography_name", "indicator_code",
                        "indicator_subcategory", "observation_year"]
            ).sum()
        ),
        "backlog_unmatched_geography": int(
            (fact_backlog["geography_match_status"] != "matched").sum()
        ),
        "condition_unmatched_geography": int(
            (fact_condition["geography_match_status"] != "matched").sum()
        ),
        "socio_unmatched_geography": int(
            (fact_socio["geography_match_status"] != "matched").sum()
        ),
        "observation_years": sorted(
            set(fact_backlog["observation_year"].dropna().astype(int).tolist())
        ),
        "frequency_values": sorted(set(fact_backlog["frequency"].unique().tolist())),
        "geography_levels_backlog": sorted(set(fact_backlog["geography_level"].unique().tolist())),
        "geography_levels_socio": sorted(set(fact_socio["geography_level"].unique().tolist())),
        "geography_levels_condition": sorted(set(fact_condition["geography_level"].unique().tolist())),
        "socio_rows_by_level": {
            k: int(v) for k, v in fact_socio["geography_level"].value_counts().items()
        },
        "condition_rows_by_level": {
            k: int(v) for k, v in fact_condition["geography_level"].value_counts().items()
        },
        "backlog_rows_quarantined": int(
            (fact_backlog["qc_flag"] == "ambiguous_truncated_source_name").sum()
        ),
        "backlog_rows_label_repaired": int(
            (fact_backlog["qc_flag"] == "source_label_repaired").sum()
        ),
        "backlog_rows_value_missing": int(
            (fact_backlog["qc_flag"] == "source_value_missing").sum()
        ),
        "backlog_rows_extraction_quarantined": int(
            (fact_backlog["qc_flag"] == "extraction_quarantined").sum()
        ),
        "backlog_value_status_counts": {
            f"value_pct_status={k}": int(v)
            for k, v in fact_backlog["value_pct_status"].value_counts().items()
        },
        "backlog_households_status_counts": {
            f"households_thousand_status={k}": int(v)
            for k, v in fact_backlog["households_thousand_status"].value_counts().items()
        },
        "backlog_rows_by_type_and_level": {
            f"{bt}|{lv}": int(n)
            for (bt, lv), n in fact_backlog.groupby(["backlog_type", "geography_level"]).size().items()
        },
        "backlog_quarantine_labels": backlog_quarantine,
    }

    # cakupan backlog: 514 wilayah BPS vs hasil ekstraksi PDF
    ref = tables.get("hunian_layak_per_kabupaten_kota_persen")
    ref_names = set(ref["wilayah"].astype(str).str.strip()) if ref is not None else set()
    kab = fact_backlog[
        (fact_backlog["geography_level"] == "regency")
        & (fact_backlog["backlog_type"] == "backlog_2")
        & (fact_backlog["observation_year"] == 2026)
    ]
    got_names = set()
    for _, r in kab.iterrows():
        official = r["matched_official_name"]
        got_names.add(str(official).strip() if str(official).strip() not in {"None", "nan"}
                      else str(r["geography_name"]).strip())
    missing = sorted(ref_names - got_names)
    after["backlog_regency_expected_from_bps_table"] = len(ref_names)
    after["backlog_regency_present_in_extraction"] = len(got_names)
    after["backlog_regency_missing"] = len(missing)
    after["backlog_missing_examples"] = missing[:15]
    # label terpotong menutupi wilayah yang tidak bisa dipetakan satu-satu
    cand_counts = {
        q["geography_name"]: len([c for c in str(q["candidate_codes"]).split(",") if c])
        for q in backlog_quarantine
    }
    after["backlog_truncated_labels"] = len(cand_counts)
    after["backlog_truncated_candidate_regencies"] = sum(cand_counts.values())

    spark = spark_session("build-silver-bps")
    try:
        write_table(spark_df(spark, fact_backlog), BPS_SILVER / "fact_housing_backlog")
        write_table(spark_df(spark, fact_condition), BPS_SILVER / "fact_housing_condition")
        write_table(spark_df(spark, fact_socio), BPS_SILVER / "fact_socioeconomic")
        write_csv(spark_df(spark, fact_backlog.head(50)), BPS_SILVER / "fact_housing_backlog_sample.csv")
        write_csv(spark_df(spark, fact_condition.head(50)), BPS_SILVER / "fact_housing_condition_sample.csv")
        write_csv(spark_df(spark, fact_socio.head(50)), BPS_SILVER / "fact_socioeconomic_sample.csv")
    finally:
        spark.stop()

    json_dump(
        {
            "built_at_utc": now_utc(),
            "source_table_rows": before_counts,
            "after": after,
            "notes": [
                "Semua indikator bersifat tahunan; tidak ada konversi ke triwulanan.",
                "Level geografis & kode wilayah pada tabel BPS Statistics diturunkan dari "
                "kode_mentah (kunci payload BPS), bukan dari tebakan jumlah kata nama.",
                "Backlog PDF tidak punya kode wilayah; label terpotong dikarantina dengan "
                "kandidat kode, label rusak ('NA NA') diperbaiki dan teks mentah disimpan.",
                "Wilayah yang hilang dari ekstraksi PDF tidak diisi estimasi; daftar di "
                "after.backlog_missing_examples dan laporan silver_validation_summary.md.",
            ],
        },
        AUDIT / "silver_bps_validation.json",
    )
    log(f"backlog rows={after['fact_housing_backlog_rows']} "
        f"condition rows={after['fact_housing_condition_rows']} "
        f"socio rows={after['fact_socioeconomic_rows']}")
    log(f"backlog karantina={after['backlog_rows_quarantined']} baris "
        f"({after['backlog_truncated_labels']} label / {after['backlog_truncated_candidate_regencies']} kandidat wilayah)")
    log(f"cakupan backlog kab/kota: {after['backlog_regency_present_in_extraction']}/"
        f"{after['backlog_regency_expected_from_bps_table']} (hilang {after['backlog_regency_missing']})")
    log(f"sosioekonomi per level: {after['socio_rows_by_level']}")


if __name__ == "__main__":
    main()
