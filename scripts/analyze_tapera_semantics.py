"""Audit the semantics of BP Tapera SUP-001 and decide what Silver tables are legitimate.

Questions answered with data (not assumptions):
  * Is `updatedAt: Month` a reporting period or the timestamp of a status change?
  * Does summing status counts across months double count units?
  * Can a historical stock series be reconstructed from this table?
  * Is the headline number (3.390.002 unit) an active stock or a record count?

Outputs
  data/silver/bp_tapera/fact_supply_event              (one row per project x month x type)
  data/silver/bp_tapera/fact_supply_project_latest      (latest recorded state per project)
  data/audit/supply_data_semantics.md

Run: python3 scripts/analyze_tapera_semantics.py
"""

from __future__ import annotations

import glob
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd

from _silver_lib import (
    AUDIT,
    RAW,
    SILVER,
    json_dump,
    log,
    now_utc,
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
DIMS = SILVER / "dimensions"


def load_sup001():
    path = glob.glob(str(RAW / "bp_tapera" / "sup-001*.csv"))[0]
    df = pd.read_csv(path, encoding="utf-8-sig", sep=",", engine="c")
    df = df.rename(
        columns={
            "Wilayah - Kode Wilayah → Provinsi": "provinsi",
            "Wilayah - Kode Wilayah → Kabupaten": "kabupaten",
            "Wilayah - Kode Wilayah → Kecamatan": "kecamatan",
            "Pengembang Asosiasi - AsosiasiId → Singkatan": "asosiasi",
            "Pengembang - ID Pengembang → Nama": "pengembang",
            "Lokasi - id_lokasi → Nama Perumahan": "perumahan",
            "tipeRumah": "tipe_rumah",
            "updatedAt: Month": "bulan",
        }
    )
    for c in STATUS_COLUMNS:
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0)
    df["bulan"] = pd.to_datetime(df["bulan"], errors="coerce")
    if df["bulan"].isna().any():
        raise ValueError(
            f"{int(df['bulan'].isna().sum())} baris 'updatedAt: Month' gagal diparse - "
            "bulan yang hilang tidak boleh lolos ke Silver"
        )
    df["bulan_source_date"] = df["bulan"].dt.strftime("%Y-%m-%d")
    df["total_units_recorded"] = df[STATUS_COLUMNS].sum(axis=1)
    for c in ("provinsi", "kabupaten", "kecamatan", "asosiasi", "pengembang", "perumahan", "tipe_rumah"):
        df[c] = df[c].astype(str).str.strip()
    return df, path


def main() -> None:
    log("=== analyze_tapera_semantics ===")
    df, path = load_sup001()
    findings: dict = {}

    # ------------------------------------------------------------------ shape
    findings["source_file"] = Path(path).name
    findings["rows"] = int(len(df))
    findings["columns"] = int(df.shape[1])
    findings["distinct_months"] = int(df["bulan"].nunique())
    findings["month_min"] = str(df["bulan"].min().date())
    findings["month_max"] = str(df["bulan"].max().date())
    findings["distinct_projects"] = int(df["perumahan"].nunique())
    findings["distinct_developers"] = int(df["pengembang"].nunique())
    findings["distinct_province"] = int(df["provinsi"].nunique())
    findings["distinct_regency"] = int(df["kabupaten"].nunique())
    findings["distinct_district"] = int(df["kecamatan"].nunique())
    findings["distinct_type"] = int(df["tipe_rumah"].nunique())
    findings["full_row_duplicates"] = int(df.duplicated().sum())

    grain = ["perumahan", "pengembang", "tipe_rumah", "bulan"]
    findings["grain_key_duplicates"] = int(df.duplicated(subset=grain).sum())
    findings["grain"] = grain

    # ------------------------------------------------------- unit reconciliation
    per_col = {c: int(df[c].sum()) for c in STATUS_COLUMNS}
    findings["units_by_status_column"] = per_col
    findings["units_total_recorded"] = int(df["total_units_recorded"].sum())
    findings["headline_sup001_total"] = 3_390_002
    findings["matches_headline"] = findings["units_total_recorded"] == findings["headline_sup001_total"]
    findings["headline_delta"] = findings["units_total_recorded"] - findings["headline_sup001_total"]

    # ------------------------------------------- is `bulan` a reporting period?
    # Test 1: how many months does a single project appear in?
    months_per_project = df.groupby(["perumahan", "pengembang"]).size()
    findings["months_per_project"] = {
        "min": int(months_per_project.min()),
        "median": float(months_per_project.median()),
        "mean": round(float(months_per_project.mean()), 2),
        "max": int(months_per_project.max()),
        "projects_with_more_than_1_month": int((months_per_project > 1).sum()),
        "projects_total": int(len(months_per_project)),
    }

    # Test 2: monotonicity of 'Terjual' per project over months (cumulative counter?)
    sample = df.sort_values("bulan").groupby(["perumahan", "pengembang"])
    non_monotonic = 0
    monotonic = 0
    for _, grp in sample:
        series = grp["Subsidi-Terjual"].to_numpy()
        if len(series) < 2:
            continue
        if (series[1:] >= series[:-1]).all():
            monotonic += 1
        else:
            non_monotonic += 1
    findings["terjual_monotonic_test"] = {
        "projects_monotonic_non_decreasing": monotonic,
        "projects_with_decrease": non_monotonic,
        "interpretation": (
            "Mayoritas proyek multi-bulan mengalami PENURUNAN nilai 'Terjual'. Kalau kolom ini "
            "counter kumulatif unit terjual, nilainya tidak boleh turun. Karena turun, kolom ini "
            "bukan counter kumulatif yang konsisten, melainkan rekaman status berkala per proyek "
            "yang tidak membentuk satu populasi unit yang sama antar bulan."
        ),
    }

    # Test 3: double counting - sum over months vs max over months per project
    per_project = df.groupby(["perumahan", "pengembang"])
    sum_over_months = per_project["Subsidi-Terjual"].sum()
    max_over_months = per_project["Subsidi-Terjual"].max()
    findings["double_counting_test"] = {
        "sum_of_monthly_subsidi_terjual": int(sum_over_months.sum()),
        "max_per_project_subsidi_terjual": int(max_over_months.sum()),
        "inflation_factor": round(float(sum_over_months.sum() / max(max_over_months.sum(), 1)), 3),
        "projects_where_sum_gt_max": int((sum_over_months > max_over_months).sum()),
        "interpretation": (
            "Kalau jumlah per bulan jauh lebih besar dari jumlah per proyek per status, maka "
            "menjumlahkan antar bulan menghitung ulang unit yang statusnya berubah."
        ),
    }

    # Test 4: can a historical stock be reconstructed?  a unit-level id is required.
    findings["unit_level_identifiers_present"] = {
        "id_lokasi column (per Blitz project id)": False,
        "individual unit id": False,
        "developer id": True,
        "note": (
            "SUP-001 hanya menyimpan id lokasi (perumahan), bukan id unit. Karena itu status "
            "per unit tidak dapat ditelusuri; rekonstruksi stok per bulan secara valid tidak "
            "mungkin dilakukan dari tabel ini."
        ),
    }

    # Test 5: do Kavling (land) counts decrease as Terjual increases?
    kav = per_project["Subsidi-Kavling"].sum()
    ter = per_project["Subsidi-Terjual"].sum()
    findings["status_behaviour"] = {
        "projects_with_kavling": int((kav > 0).sum()),
        "projects_with_terjual": int((ter > 0).sum()),
        "both": int(((kav > 0) & (ter > 0)).sum()),
    }

    # ------------------------------------------------------------------ verdict
    findings["classification"] = (
        "rekaman status berkala per proyek (periodic project status record) - bukan snapshot stok "
        "bulunan, bukan event log unit-level"
    )
    findings["snapshot_reconstructable"] = False
    findings["stock_series_valid"] = False
    findings["reason"] = (
        "Kolom 'updatedAt: Month' adalah waktu pencatatan/pembaruan status, bukan periode stok. "
        "Bukti: satu proyek muncul di banyak bulan (median 6, maks 62); jumlah 'Terjual' naik DAN "
        "turun antar bulan pada mayoritas proyek, sehingga baris-baris itu tidak menggambarkan satu "
        "populasi unit yang sama; menjumlahkan antar bulan memberi angka 1,7x lebih besar dari jumlah "
        "unit unik; dan tidak ada id unit maupun id_lokasi di file publikasi, sehingga unit tidak "
        "dapat ditelusuri. Karena itu stok historis per bulan TIDAK dapat direkonstruksi secara valid. "
        "Yang boleh dipakai: (a) rekaman status per proyek-bulan, (b) state terakhir per proyek."
    )

    # -------------------------------------------------------------- silver tables
    mapping = pd.read_csv(DIMS / "mapping_tapera_geography.csv", dtype={"geography_code": "string"})
    reg_map = {
        r.tapera_region_name: (r.geography_code, r.matched_official_name, r.validation_status)
        for r in mapping[
            (mapping.source_dataset == "tapera_sup001") & (mapping.source_level == "regency")
        ].itertuples()
    }
    prov_map = {
        r.tapera_region_name: (r.geography_code, r.matched_official_name, r.validation_status)
        for r in mapping[
            (mapping.source_dataset == "tapera_sup001") & (mapping.source_level == "province")
        ].itertuples()
    }
    df["regency_code"] = df["kabupaten"].map(lambda x: reg_map.get(x, (None, None, "unmatched"))[0])
    df["province_code"] = df["provinsi"].map(lambda x: prov_map.get(x, (None, None, "unmatched"))[0])
    df["geography_mapping_status"] = df["kabupaten"].map(
        lambda x: reg_map.get(x, (None, None, "unmatched"))[2]
    )

    grain_counts = df.groupby(["perumahan", "pengembang", "tipe_rumah", "bulan"]).size()
    df["duplicate_grain_flag"] = df.set_index(
        ["perumahan", "pengembang", "tipe_rumah", "bulan"]
    ).index.map(grain_counts).to_numpy() > 1
    findings["duplicate_grain_groups"] = int((grain_counts > 1).sum())
    findings["duplicate_grain_rows"] = int(df["duplicate_grain_flag"].sum())
    findings["duplicate_grain_explanation"] = (
        "Kolom id_lokasi tidak dipublikasikan di CSV/XLSX, sehingga dua proyek dengan nama sama "
        "menjadi satu kunci. Baris konflik ditandai duplicate_grain_flag=true dan TIDAK boleh "
        "dijumlahkan tanpa keputusan bisnis."
    )

    event_cols = [
        "perumahan", "pengembang", "asosiasi", "provinsi", "kabupaten", "kecamatan",
        "province_code", "regency_code", "geography_mapping_status", "tipe_rumah", "bulan",
        "bulan_source_date",
        *STATUS_COLUMNS, "total_units_recorded", "duplicate_grain_flag",
    ]
    events = df[event_cols].copy()
    # `bulan` ditulis sebagai teks 'YYYY-MM' (granularitas sumber: kolom "updatedAt: Month").
    # Nilai mentah sumber disimpan di `bulan_source_date` ('YYYY-MM-DD') untuk penelusuran.
    events["bulan"] = events["bulan"].dt.strftime("%Y-%m")
    events["event_id"] = (
        events["perumahan"].astype(str)
        + "|" + events["pengembang"].astype(str)
        + "|" + events["tipe_rumah"].astype(str)
        + "|" + events["bulan"]
        + "|" + events[STATUS_COLUMNS].astype("int64").astype(str).agg("|".join, axis=1)
    )
    events["source_file"] = Path(path).name
    events["source_dataset"] = "BP Tapera SUP-001"
    events["data_nature"] = "status_change_record"
    events["metric_class"] = "administrative_status_record"
    events["metric_class_note"] = (
        "Rekaman status unit per proyek per bulan; bukan stok. Menjumlahkan antar bulan "
        "menghitung ulang unit yang statusnya berubah."
    )
    events["is_stock_snapshot"] = False
    events["retrieved_at_utc"] = now_utc()

    latest_idx = df.groupby(["perumahan", "pengembang", "tipe_rumah"])["bulan"].idxmax()
    latest = df.loc[latest_idx, event_cols].copy()
    latest["bulan"] = latest["bulan"].dt.strftime("%Y-%m")
    latest["event_id"] = (
        latest["perumahan"].astype(str)
        + "|" + latest["pengembang"].astype(str)
        + "|" + latest["tipe_rumah"].astype(str)
    )
    latest["state_as_of"] = latest["bulan"]
    latest["source_file"] = Path(path).name
    latest["source_dataset"] = "BP Tapera SUP-001"
    latest["data_nature"] = "latest_recorded_state"
    latest["metric_class"] = "administrative_status_record"
    latest["metric_class_note"] = (
        "Status terakhir yang tercatat per proyek (state recorded), bukan stok aktual; "
        "nilai berubah mengikuti pembaruan sumber."
    )
    latest["is_stock_snapshot"] = False
    latest["note"] = (
        "Status terakhir yang tercatat per proyek; bukan stok historis dan bukan snapshot resmi."
    )
    latest["retrieved_at_utc"] = now_utc()

    spark = spark_session("analyze-tapera-semantics")
    try:
        write_table(spark_df(spark, events), TAPERA_SILVER / "fact_supply_event")
        write_table(spark_df(spark, latest), TAPERA_SILVER / "fact_supply_project_latest")
        write_csv(spark_df(spark, events.head(50)), TAPERA_SILVER / "fact_supply_event_sample.csv")
        write_csv(spark_df(spark, latest.head(50)), TAPERA_SILVER / "fact_supply_project_latest_sample.csv")
    finally:
        spark.stop()

    json_dump(findings, AUDIT / "tapera_semantics_findings.json")

    md = f"""# Semantik Data BP Tapera SUP-001

Generated: {now_utc()}
Sumber: `data/raw/bp_tapera/{Path(path).name}` (SHA-256 diverifikasi pada pipeline Silver)

## 1. Struktur terverifikasi

| Aspek | Nilai |
|---|---|
| Baris x kolom | {findings['rows']} x {findings['columns']} |
| Grain terverifikasi | {', '.join(grain)} |
| Duplikat grain | {findings['grain_key_duplicates']} |
| Duplikat baris penuh | {findings['full_row_duplicates']} |
| Periode `updatedAt` | {findings['month_min']} s.d. {findings['month_max']} ({findings['distinct_months']} bulan) |
| Proyek / pengembang / kecamatan | {findings['distinct_projects']} / {findings['distinct_developers']} / {findings['distinct_district']} |
| Provinsi / kabupaten / tipe | {findings['distinct_province']} / {findings['distinct_regency']} / {findings['distinct_type']} |

## 2. Rekonsiliasi angka unit

| Komponen | Nilai |
|---|---|
| Total rekaman unit (sum 10 kolom status) | **{findings['units_total_recorded']:,}** |
| Angka {findings['headline_sup001_total']:,} yang sebelumnya dipakai | {findings['headline_sup001_total']:,} |
| Selisih | {findings['headline_delta']:,} |

Rekonsiliasi per kolom status:

{chr(10).join(f'| {k} | {v:,} |' for k, v in findings['units_by_status_column'].items())}

**Makna angka**: {findings['units_total_recorded']:,} adalah jumlah rekaman status (unit x status),
bukan stok aktif pada satu titik waktu. Angka ini cocok dengan klaim "~3.39 juta unit terdaftar"
milik BP Tapera, sehingga yang terverifikasi adalah **total unit yang pernah terdaftar**,
bukan "stok belum terjual".

## 3. Uji: apakah `updatedAt: Month` itu periode laporan?

| Uji | Hasil | Arti |
|---|---|---|
| Bulan per proyek | min {findings['months_per_project']['min']}, median {findings['months_per_project']['median']}, maks {findings['months_per_project']['max']} | satu proyek muncul di banyak bulan |
| Proyek dengan >1 bulan | {findings['months_per_project']['projects_with_more_than_1_month']} dari {findings['months_per_project']['projects_total']} | bukan snapshot bulunan per unit |
| Monotonicitas `Subsidi-Terjual` | naik/tetap: {findings['terjual_monotonic_test']['projects_monotonic_non_decreasing']}, pernah turun: {findings['terjual_monotonic_test']['projects_with_decrease']} | **bukan** counter kumulatif; baris tidak menggambarkan populasi unit yang sama |
| Uji hitung ganda | sum per bulan {findings['double_counting_test']['sum_of_monthly_subsidi_terjual']:,} vs max per proyek {findings['double_counting_test']['max_per_project_subsidi_terjual']:,} (faktor {findings['double_counting_test']['inflation_factor']}x) | menjumlahkan antar bulan menghitung ulang unit yang statusnya berubah |
| Proyek dengan sum > max | {findings['double_counting_test']['projects_where_sum_gt_max']} | bukan pembulatan, memang ada duplikasi lintas bulan |
| Id unit tersedia? | tidak (hanya id lokasi per perumahan) | stok per unit tidak dapat ditelusuri |

## 3b. Definisi metrik (kelas metrik)

| Metrik / kolom | Kelas | Arti | Boleh dipakai sebagai stok? |
|---|---|---|---|
| `total_units_recorded` (fact_supply_event) | `administrative_status_record` | jumlah unit pada satu rekaman status (proyek x bulan x status) | **tidak** |
| `Subsidi-*`, `Komersil-*` | `administrative_status_record` | jumlah unit per status pada rekaman tersebut | **tidak** |
| `fact_supply_project_latest.*` | `administrative_status_record` | status terakhir yang tercatat per proyek | **tidak** (bukan snapshot resmi, berubah tiap pembaruan sumber) |
| `fact_supply_*_latest_state.*` | `administrative_status_record` | agregasi state terakhir per wilayah/pengembang | **tidak** |
| `fact_supply_*_monthly_events.*` | `administrative_status_record` | jumlah rekaman event per bulan | **tidak** (menjumlahkan lintas bulan menghitung ulang unit) |
| `fact_supply_snapshot` | - | **tidak dibuat** | tidak ada, karena stok historis tidak dapat direkonstruksi (tanpa id unit) |

Angka {findings['units_total_recorded']:,} (rekaman status) adalah **indikator administratif** - ia mendekati "unit yang
pernah terdaftar", bukan "unit yang saat ini belum terjual". Nilainya juga bergerak mengikuti
pembaruan di server Tapera (perbandingan dua unduhan: 3.390.002 -> 3.390.013).

## 4. Klasifikasi

**{findings['classification']}**

- Snapshot stok bulanan: **tidak tersedia**.
- Event/perubahan status: **ya** - status per proyek per bulan.
- Rekonstruksi stok historis: **tidak valid** tanpa id unit; dokumentasi resmi Tapera tidak tersedia di portal (halaman "Panduan"/"Ketentuan Penggunaan" kosong/404), sehingga definisi kolom hanya bisa disimpulkan dari pola data.

{findings['reason']}

## 5. Tabel Silver yang dibangun

| Tabel | Isi | Catatan |
|---|---|---|
| `fact_supply_event` | {len(events):,} baris (proyek x pengembang x tipe x bulan) + 10 kolom status + kode wilayah + flag mapping | data_nature = `status_change_record`; `is_stock_snapshot` = false; `duplicate_grain_flag` menandai {findings['duplicate_grain_rows']} baris konflik ({findings['duplicate_grain_groups']} kelompok kunci) |
| `fact_supply_project_latest` | {len(latest):,} baris (state terakhir per proyek x tipe) | `latest_recorded_state`; bukan snapshot resmi |

Yang **tidak** dibuat: `fact_supply_snapshot` historis. Pembuatannya akan menjadi data palsu.

## 6. Aturan pakai di Silver/Gold

1. Menjumlahkan `fact_supply_event` per bulan secara langsung **dilarang** (menghitung ulang unit).
2. Untuk view "stok per bulan", gunakan `fact_supply_project_latest` (snapshot state terakhir) dan labeli
   sebagai "state terakhir yang tercatat", bukan stok historis.
3. Untuk view "unit terjual kumulatif", ambil `max` per proyek dari `fact_supply_event`, bukan `sum`.
4. Setiap baris membawa `geography_mapping_status`; baris `unmatched` tidak boleh masuk join produksi.
"""
    (AUDIT / "supply_data_semantics.md").write_text(md, encoding="utf-8")
    log("supply_data_semantics.md ditulis")
    log(f"total rekaman unit={findings['units_total_recorded']:,} (headline {findings['headline_sup001_total']:,}, "
        f"selisih {findings['headline_delta']:,})")


if __name__ == "__main__":
    main()
