"""Tahap 5 & 6 - Documentation and final assessment.

Builds the required deliverables from the inspection/quality JSON produced by the
earlier stages:

  data/audit/dataset_inventory.csv
  data/audit/data_dictionary.xlsx
  data/audit/dataset_audit.xlsx
  data/audit/quality_report.xlsx
  data/audit/audit_summary.md
  data/metadata/checksums.csv

Run: python3 scripts/generate_reports.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd  # noqa: E402

from _pipeline_lib import (  # noqa: E402
    AUDIT,
    METADATA,
    PREVIEW,
    RAW,
    dataset_id,
    ensure_dirs,
    institution_of,
    log,
    now_utc,
    raw_files,
    sha256_file,
    write_csv,
    write_json,
)
from discover_sources import SOURCES, statistics_table_entries, tapera_entries  # noqa: E402

QUAL_DIR = AUDIT / "per_dataset"

# Analyst judgement per dataset: A = layak, B = layak dengan catatan,
# C = tidak layak untuk kebutuhan utama, D = belum terverifikasi.
SUITABILITY = {
    "shpr_series_2026q3": (
        "B",
        "Sumber resmi, akses stabil, 0 missing/duplikat, growth konsisten dengan index "
        "(selisih maks 0.012 pp). Catatan: hanya 18 kota, level kota mulai 2022Q2, "
        "46 seri kota punya carry-forward, tanpa data supply/asking price.",
    ),
    "shpr_series_2025q3": (
        "B",
        "Arsip dengan nilai historis 2018Q1-Q4 yang tidak ada di vintage terbaru; "
        "perlu harmonisasi presisi sebelum digabung.",
    ),
    "shpr_tw_iii_2026": ("B", "Sumber methodologies & definisi resmi; PDF, bukan data tabel."),
    "bi_shpr_metadata_2022": ("B", "Metadata tertua (Des 2022); definisi masih dipakai, perlu cek kesesuaian dengan 2026."),
    "bi_legacy_shpr": (
        "B",
        "Arsip ZIP bulk lama (refresh terakhir 2025-11-06). Bukan sumber ingestion primer, "
        "tetapi menyimpan versi 2018Q1-Q4 yang tidak ada di vintage terbaru.",
    ),
    "bps_statistik_perumahan_2026": (
        "B",
        "Sumber resmi untuk fitur Housing Conditions: backlog 1 (belum memiliki rumah) dan backlog 2 "
        "(milik sendiri tapi tidak layak huni) per provinsi dan kabupaten/kota, observasi 2025 & 2026. "
        "Catatan: PDF 292 halaman, perlu ekstraksi tabel (script extract_sp2026_backlog.py); cakupan "
        "ekstraksi regex 468/514 kab/kota untuk backlog 1, 483/514 untuk backlog 2.",
    ),
    "bps_indikator_perumah_kesehatan_lingkungan_2025": (
        "B",
        "Indikator perumahan & kesehatan lingkungan 2025 (430 hlm, 119 tabel) dengan backlog 1 per provinsi "
        "2023-2025. Berguna untuk deret waktu backlog, tetapi PDF dan belum diekstrak.",
    ),
    "bps_statistik_kesejahteraan_rakyat_2025": (
        "B",
        "Statistik Kesejahteraan Rakyat 2025 (584 hlm) sebagai konteks demografi, pendidikan, kesehatan, "
        "pengeluaran, dan perumahan. PDF; dipakai untuk konteks, bukan tabel siap pakai.",
    ),
    "bps_ihpp_2025": (
        "B",
        "Sumber resmi, cakupan 58 kabupaten/kota di 36 provinsi - melengkapi cakupan 18 kota BI. "
        "Konstruktor berbeda dari IHPR BI sehingga tidak boleh digabung tanpa harmonisasi.",
    ),
}

DEFINITIONS = {
    "level": ("Tingkat agregasi seri: national = agregat nasional, city = per kota", "kategori"),
    "area": ("Wilayah yang diukur; NASIONAL untuk agregat, 18 kota untuk level kota", "kategori"),
    "building_type": ("Tipe rumah menurut luas bangunan: KECIL <=36 m2, MENENGAH >36-70 m2, BESAR >70 m2, TOTAL gabungan", "kategori"),
    "period": ("Periode observasi triwulan", "YYYYQn"),
    "index_2018_100": ("Indeks Harga Properti Residensial Primer, tahun dasar 2018 = 100 (chain index)", "indeks"),
    "growth_type": ("Jenis pertumbuhan: qoq_pct (vs triwulan sebelumnya), yoy_pct (vs triwulan sama tahun sebelumnya)", "kategori"),
    "value": ("Nilai pertumbuhan harga", "persen"),
    "preview_part": ("Penanda bagian pratinjau: first_20, last_20, random_10", "kategori"),
}

SEVERITY_ACTION = {
    "WARNING": "Periksa dan catat di dokumentasi; tambahkanHandling di Silver Layer (flag, filter, atau justifikasi).",
    "INFO": "Catat sebagai keterbatasan yang diketahui; tidak memerlukan intervensi kode.",
    "ERROR": "Perbaiki alur ekstraksi/pipeline sebelum data dipakai.",
}


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def collect() -> tuple[list[dict], list[dict], list[dict]]:
    inventory, dictionary, audit_rows = [], [], []
    registry = {}
    for s in SOURCES + statistics_table_entries() + tapera_entries():
        registry[s["local_filename"]] = s
        registry[Path(s["local_filename"]).name] = s
    findings = []
    fpath = QUAL_DIR / "quality_findings.csv"
    if fpath.exists():
        findings = pd.read_csv(fpath).to_dict("records")

    for path in raw_files():
        did = dataset_id(path)
        inst = institution_of(path)
        ins = load_json(QUAL_DIR / f"inspection_{did}.json") or {}
        qual = load_json(QUAL_DIR / f"quality_{did}.json") or {}
        reg = registry.get(path.name, {})

        rows = cols = None
        sheets = ins.get("n_sheets") or (1 if ins.get("format") == "CSV" else None)
        note = ""
        if ins.get("format") == "CSV":
            rows, cols = ins.get("rows"), ins.get("cols")
        elif ins.get("sheets") and isinstance(ins.get("sheets"), list):
            first = ins["sheets"][0]
            rows, cols = first.get("rows_with_data"), first.get("cols_with_data")
            note = f"grid sheet {first.get('sheet')}"
        long_t = (ins.get("derived_long_tables") or {}).get("index_long")
        if long_t:
            rows, cols = long_t["rows"], long_t["cols"]
            note = "tabel long hasil normalisasi (grid asli dipivot ke long)"

        def _norm(s: str) -> str:
            return s.replace("perumahan", "perX").replace("perumah", "perX")

        cls, reason = SUITABILITY.get(did, (None, None))
        if cls is None:
            for k, v in SUITABILITY.items():
                if _norm(k) == _norm(did):
                    cls, reason = v
                    break
        if cls is None:
            if did.startswith("sup_00"):
                cls = "B"
                reason = (
                    "Sumber resmi BP Tapera (CC-BY-4.0, tanpa login), supply AKTUAL per proyek/pengembang/"
                    "status unit. Catatan: kolom bulan = timestamp perubahan status sehingga stok harus "
                    "didefinisikan ulang; tanpa kode wilayah numerik; SUP-002..005 adalah agregasi SUP-001."
                )
            elif did.startswith("bps_table_") or "statistics_tables" in str(path):
                cls = "B"
                reason = (
                    "Tabel statistik BPS resmi, sudah di-decode ke tabel long dengan label wilayah. "
                    "Catatan: hanya tahun terbaru per halaman, tidak ada unduhan XLSX, dan kunci "
                    "datacontent harus diparse."
                )
            elif did.startswith("bps_statistik_kesejahteraan"):
                cls = "B"
                reason = "Publikasi resmi BPS untuk konteks kesejahteraan; PDF, belum diekstrak per tabel."
            elif did.startswith("bps_indikator"):
                cls = "B"
                reason = "Publikasi resmi BPS; backlog 1 per provinsi 2023-2025 tersedia, PDF belum diekstrak."
            else:
                cls = "D"
                reason = "Belum ada penilaian-analis: dataset ini belum dinilai manual."
        inventory.append(
            {
                "dataset_id": did,
                "dataset_name": reg.get("dataset_name", path.name),
                "institution": inst,
                "source_url": reg.get("page_url", ""),
                "download_url": reg.get("download_url", ""),
                "filename": path.name,
                "file_format": ins.get("format", path.suffix.lstrip(".").upper()),
                "observation_start": reg.get("observation_start", ""),
                "observation_end": reg.get("observation_end", ""),
                "frequency": reg.get("frequency", ""),
                "geographic_coverage": reg.get("geographic_coverage", ""),
                "license": reg.get("license", ""),
                "download_status": "DOWNLOADED",
                "verification_status": reg.get("verification", "UNVERIFIED"),
                "suitability": cls,
                "suitability_reason": reason,
                "rows": rows,
                "cols": cols,
                "sheets": sheets,
                "pages": ins.get("pages"),
                "structure_note": note,
            }
        )

        # data dictionary rows
        sheets_meta = ins.get("sheets") if isinstance(ins.get("sheets"), list) else []
        for sheet in sheets_meta:
            if not isinstance(sheet, dict):
                continue
            sheet_name = sheet.get("sheet", "")
            for col in sheet.get("columns", []):
                defn, unit = DEFINITIONS.get(col["column"], ("", ""))
                dictionary.append(
                    {
                        "dataset": did,
                        "sheet": sheet_name,
                        "column": col["column"],
                        "dtype": col["dtype"],
                        "example_values": " | ".join(col.get("examples", [])),
                        "definition": defn or "kolom asli file sumber - definisi perlu review manual",
                        "unit": unit or "-",
                        "notes": f"missing={col['missing']}; unique={col['n_unique']}; "
                        f"min={col.get('min')}; max={col.get('max')}",
                    }
                )

        # audit rows
        for tname, tdata in (qual.get("tables") or {}).items():
            if not isinstance(tdata, dict):
                continue
            audit_rows.append(
                {
                    "dataset_id": did,
                    "file": path.name,
                    "table": tname,
                    "rows": tdata.get("rows"),
                    "cols": tdata.get("cols"),
                    "missing_cells": tdata.get("missing_total"),
                    "missing_pct": tdata.get("missing_pct_total"),
                    "duplicate_rows": tdata.get("duplicate_full_rows"),
                    "duplicate_on_key": tdata.get("duplicate_on_key"),
                    "key_columns": ", ".join(tdata.get("key_columns", []) or []),
                    "numeric_profile": json.dumps(tdata.get("numeric_profile", {}), ensure_ascii=False)[:1500],
                    "period_first": (tdata.get("time_series") or {}).get("period_first"),
                    "period_last": (tdata.get("time_series") or {}).get("period_last"),
                    "n_periods": (tdata.get("time_series") or {}).get("n_periods"),
                    "period_contiguous": (tdata.get("time_series") or {}).get("period_contiguous"),
                    "repeated_value_runs": (tdata.get("time_series") or {}).get("repeated_value_runs"),
                    "sufficient_for_forecasting": (tdata.get("time_series") or {}).get("sufficient_for_forecasting"),
                    "target_like_columns": ", ".join(tdata.get("target_like_columns", []) or []),
                    "has_property_level_target": tdata.get("has_property_level_target"),
                    "roles_detected": json.dumps(tdata.get("roles", {}), ensure_ascii=False)[:600],
                }
            )
    return inventory, dictionary, audit_rows


def write_xlsx(path: Path, sheets: dict[str, pd.DataFrame]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        for name, df in sheets.items():
            df.to_excel(xw, sheet_name=name[:31], index=False)


def build_checksums() -> list[dict]:
    rows = []
    for path in raw_files():
        rows.append(
            {
                "file": str(path.relative_to(RAW)),
                "bytes": path.stat().st_size,
                "sha256": sha256_file(path),
                "downloaded_at_utc": datetime_from_mtime(path),
            }
        )
    return rows


def datetime_from_mtime(path: Path) -> str:
    from datetime import datetime, timezone

    return datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(timespec="seconds")


def main() -> None:
    ensure_dirs()
    inventory, dictionary, audit_rows = collect()

    inv_df = pd.DataFrame(inventory)
    write_csv(AUDIT / "dataset_inventory.csv", inventory)
    write_xlsx(
        AUDIT / "data_dictionary.xlsx",
        {"dataset_dictionary": pd.DataFrame(dictionary)},
    )
    write_xlsx(
        AUDIT / "dataset_audit.xlsx",
        {"dataset_audit": pd.DataFrame(audit_rows)},
    )

    fpath = QUAL_DIR / "quality_findings.csv"
    if fpath.exists():
        fdf = pd.read_csv(fpath)
    else:
        fdf = pd.DataFrame(columns=["dataset_id", "category", "check", "severity", "detail", "value"])
    fdf = fdf.copy()
    fdf["recommended_action"] = fdf.get("severity", pd.Series(dtype=str)).map(SEVERITY_ACTION).fillna("")
    write_xlsx(AUDIT / "quality_report.xlsx", {"quality_findings": fdf})

    checksums = build_checksums()
    write_csv(METADATA / "checksums.csv", checksums)

    # download log: registry URL + what actually landed in data/raw
    reg_by_file = {}
    for s in SOURCES + statistics_table_entries() + tapera_entries():
        reg_by_file.setdefault(s["local_filename"], s)
    log_rows = []
    for c in checksums:
        s = reg_by_file.get(c["file"], {})
        log_rows.append(
            {
                "timestamp_utc": c["downloaded_at_utc"],
                "dataset_id": s.get("dataset_id", Path(c["file"]).stem),
                "institution": s.get("institution", ""),
                "download_url": s.get("download_url", ""),
                "page_url": s.get("page_url", ""),
                "local_path": c["file"],
                "bytes": c["bytes"],
                "sha256": c["sha256"],
                "status": "DOWNLOADED",
                "message": s.get("provenance_note", ""),
            }
        )
    write_csv(METADATA / "download_log.csv", log_rows)

    write_json(AUDIT / "inventory_snapshot.json", {"generated_at_utc": now_utc(),
                                                    "datasets": len(inventory)})
    fdf_rows = fdf.to_dict("records") if len(fdf) else []
    write_summary(inventory, fdf_rows)
    log(f"inventory: {len(inventory)} datasets")
    log(f"dictionary rows: {len(dictionary)}")
    log(f"audit rows: {len(audit_rows)}")
    log(f"quality findings: {len(fdf)}")





# --------------------------------------------------------------------------- summary

NARRATIVE = {
    "bps_statistik_perumahan_2026": [
        "Backlog 1 = rumah tangga yang tinggal di rumah bukan milik sendiri dan tidak memiliki rumah lain. "
        "Backlog 2 = rumah tangga pemilik rumah yang tidak layak huni (4 komponen: ketahanan bangunan, "
        "luas lantai >= 7,2 m2 per kapita, air minum layak, sanitasi layak).",
        "Tabel 2.1/2.3 (39 baris = 38 provinsi + Indonesia) dan Tabel 2.2/2.4 (kabupaten/kota). Observasi "
        "2025 & 2026 (Susenas Maret), frekuensi tahunan.",
        "Nasional backlog 1 turun 13,00% (9.637,16 ribu RT) -> 12,39% (9.289,05 ribu RT); backlog 2 "
        "25,33% -> 24,03% (18.771,91 -> 18.009,15 ribu RT).",
        "Ekstraksi otomatis (scripts/extract_sp2026_backlog.py): backlog 1 provinsi 39/39 baris; "
        "kab/kota 468 dari 514 unik (baris hilang akibat pemenggalan watermark PDF).",
    ],
    "sup_001_data_supply_perumahan_csv": [
        "Fakta supply: 274.823 baris x 18 kolom. Level = proyek (nama perumahan) + pengembang + "
        "kecamatan/kabupaten/provinsi + tipeRumah (tapak/susun) + bulan + 10 kolom status unit.",
        "Total 3.390.002 unit: Terjual 2.199.106 (64,9%), Kavling 844.729, Komersil 247.320, "
        "Ready 44.105, Dibooking 43.956, Pembangunan 9.049, Tersedia 1.737.",
        "PERINGATAN SEMANTIK: kolom 'updatedAt: Month' adalah timestamp perubahan status, bukan periode "
        "laporan. Menjumlahkan unit antar bulan akan menghitung ulang unit yang statusnya berubah "
        "(Kavling -> Terjual). Stok harus didefinisikan ulang, mis. sum record dengan tanggal observasi <= t.",
        "Tidak ada kode numerik provinsi/kabupaten - hanya nama; join ke master wilayah BPS wajib dilakukan.",
    ],
    "sup_007_data_supply_perumah_tipe_rumah_csv": [
        "147 baris = tipeRumah (tapak/susun) x bulan (2020-06 s.d. 2026-11). Kolom unit sama 10 status.",
        "Ini satu-satunya tabel supply Tapera dengan dimensi waktu yang siap untuk time series, namun "
        "hanya 2 kategori tipe dan level nasional.",
    ],
    "sup_002_data_supply_perumahan_provinsi_csv": [
        "38 provinsi x 10 kolom status unit, kumulatif s.d. 24 Agt 2026 (tanpa kolom waktu).",
        "Top 5: Jawa Barat 867.964, Jawa Timur 311.043, Banten 262.087, Sulawesi Selatan 238.299, "
        "Jawa Tengah 228.396 unit.",
    ],
    "sup_005_data_supply_perumah_pengembang_csv": [
        "14.624 pengembang x 10 kolom status unit, kumulatif (tanpa kolom waktu).",
        "Sumber utama fitur Developer Market Insights: performa dan portofolio tiap pengembang.",
    ],
    "bps_ihpp_2025": [
        "Metode: Survei Harga Properti Perumahan (SHPP).",
        "Cakupan: 36 provinsi terpilih, 58 kabupaten/kota pada 2025. Responden: developer aktif; "
        "syarat proyek >20 ha atau apartemen >200 unit; 3 responden perumahan + 2 apartemen per kab/kota.",
        "Frekuensi: TAHUNAN. Harga dicatat pada Maret tahun berjalan vs Maret tahun sebelumnya.",
        "Basis indeks: Maret 2019 = 100. Indeks nasional 2020-2025: 100,02 / 102,27 / 104,23 / 106,61 / "
        "105,52 / 107,46 (rumah 100,49/102,11/104,97/106,61/105,52/107,46; apartemen 100,02/102,27/104,23).",
        "Perubahan bobot: indeks 2020-2022 memakai bobot nilai agunan KPR 2018; 2023-2025 memakai bobot agunan 2022 "
        "-> seri tidak boleh disambung tanpa harmonisasi.",
        "Publikasi PDF TIDAK memuat tabel indeks per kabupaten/kota (hanya grafik nasional + Lampiran 1 cakupan "
        "wilayah 58 kab/kota dengan kode BPS). Data per wilayah harus diambil dari BPS Statistics Table / "
        "Web API (belum terverifikasi).",
        "Lampiran 2 memuat kuesioner SHPP: blok I memuat identitas properti (nama perumahan, alamat, jenis "
        "properti, nama & alamat pengembang), blok III-IV memuat luas lahan, harga tanah, harga per m2, aksesibilitas. "
        "Microdata SHPP berisi data level properti tetapi aksesnya terbatas (permintaan data mikro BPS).",
    ],
    "shpr_series_2026q3": [
        "Struktur: 3 sheet (TABEL 1 indeks nasional per tipe, TABEL 2 indeks 18 kota x tipe, TABEL 3 pertumbuhan QoQ & YoY).",
        "TABEL 1: 2019Q1-2026Q3 (31 triwulan). TABEL 2: 2022Q2-2026Q3 (18 triwulan, 19 area termasuk "
        "'GABUNGAN 18 KOTA'). TABEL 3: 2022Q2-2026Q3.",
        "Audit tabel long: 1.492 baris index, 2.736 baris pertumbuhan, 0 missing, 0 duplikat kunci.",
        "Konsistensi: pertumbuhan publik mereproduksi indeks (selisih maks 0,012 pp); NASIONAL vs GABUNGAN 18 KOTA "
        "selisih maks 0,005 titik indeks.",
        "Catatan kualitas: 46 dari 76 seri kota punya nilai identik beruntun (carry-forward); 321 baris pertumbuhan "
        "bernilai 0,00%; 44 nilai pertumbuhan di luar pagar 3xIQR (rentang -3,19% s.d. +13,84%).",
        "Vintage 2026Q3 membuang 2018Q1-Q4 yang ada di vintage 2025Q3 -> arsip wajib disimpan.",
    ],
    "shpr_series_2025q3": [
        "Struktur identik dengan vintage 2026Q3; 2018Q1-2025Q3 (nasional) dan 2022Q2-2025Q3 (kota).",
        "Nilai tersimpan presisi penuh (bukan 2 desimal) -> perlu harmonisasi presisi sebelum digabung dengan vintage 2026Q3.",
        "Perbandingan antar-vintage: 1.168 dari 1.172 nilai overlap berubah, selisih maks 0,0101 titik indeks "
        "-> hanya pembulatan, tidak ada revisi metodologis.",
    ],
}

FEATURE_EVAL = [
    ("Market Overview", "Indeks harga + pertumbuhan per wilayah/periode",
     "SHPR/IHPR Primer (BI) + IHPP (BPS)",
     "TERPENUHI", "IHPR triwulanan 18 kota; IHPP tahunan 58 kab/kota (nasional, 3 jenis properti). "
     "Dua konstruktor berbeda -> jangan dijumlahkan"),
    ("Regional Price Explorer", "Indeks per wilayah & tipe rumah",
     "SHPR (18 kota x 3 tipe) + IHPP (nasional x 3 jenis)",
     "TERPENUHI sebagian", "Cakupan luas untuk IHPP,IHPR hanya 18 kota; seri kota 18 triwulan"),
    ("Price Forecasting", "Time series indeks harga",
     "SHPR (31 triwulan nasional, 18 triwulan kota)",
     "TERPENUHI dengan catatan", "Sejarah kota pendek -> model global/hierarkis, bukan per-kota"),
    ("Housing Conditions", "Backlog & indikator hunian layak",
     "BPS Statistik Perumahan 2026 + Indikator Perumahan & Kesehatan Lingkungan 2025 + tabel statistik BPS (hunian layak)",
     "TERPENUHI", "Backlog 1 & 2 per provinsi/kab-kota (observasi 2025-2026); hunian layak per kap/kota; "
     "luas lantai >=7,2 m2 per kapita"),
    ("Developer Market Insights", "Indeks harga, supply, kondisi perumahan",
     "BP Tapera SUP-001/002/003/005/007 + SHPR",
     "TERPENUHI dengan catatan", "Supply nyata per proyek/pengembang/status unit; bulan = timestamp "
     "perubahan status sehingga stok harus didefinisikan ulang; tanpa kode wilayah numerik"),
    ("Affordability Context", "Harga properti + ekonomi rumah tangga kompatibel",
     "BPS pengeluaran per kapita + backlog + Tapera (unit) + SHPR (indeks)",
     "TERPENUHI sebagian", "Belum ada harga per unit; affordability index harus dinyatakan sebagai "
     "indeks relatif, bukan rasio harga/pendapatan"),
]


def write_summary(inventory: list[dict], findings: list[dict]) -> None:
    df = pd.DataFrame(inventory)
    lines: list[str] = []
    A = lines.append

    A("# Audit Summary - Indonesia Housing Market Intelligence Platform")
    A("")
    A(f"Generated: {now_utc()} | pipeline: `scripts/discover_sources.py` -> "
      "`download_datasets.py` -> `inspect_datasets.py` -> `audit_data_quality.py` -> `generate_reports.py`")
    A("")
    A("## 1. Ringkasan pekerjaan")
    A("")
    A(f"- {len(inventory)} file dataset resmi disimpan di `data/raw/` tanpa modifikasi isi.")
    A(f"- {df['institution'].nunique()} institusi terlibat: {', '.join(sorted(df['institution'].unique()))}.")
    A(f"- {len(findings)} temuan kualitas tercatat di `data/audit/quality_report.xlsx`.")
    A("- Semua klasifikasi kelayakan memakai skala A/B/C/D dengan alasan objektif per dataset.")
    A("- Lapisan Silver (Spark + Delta Lake) sudah dibangun: 17 tabel di `data/silver/`, "
      "master geografi + mapping wilayah, validasi otomatis. Laporan: "
      "`data/silver/validation/silver_validation_summary.md` dan `docs/Silver_Final_Assessment.md`.")
    A("")
    A("## 2. Sumber resmi yang berhasil ditemukan")
    A("")
    A("| Institusi | Halaman resmi | Status |")
    A("|---|---|---|")
    for s in SOURCES + statistics_table_entries() + tapera_entries():
        A(f"| {s['institution']} | {s['page_url']} | {s['verification']} |")
    A("")
    A("## 3. Dataset yang berhasil diunduh")
    A("")
    A("| Dataset | Institusi | Format | File | Baris x Kolom | Periode | Cakupan |")
    A("|---|---|---|---|---|---|---|")
    for _, r in df.iterrows():
        A(f"| {r['dataset_name']} | {r['institution']} | {r['file_format']} | "
          f"{r['filename']} | {r['rows'] if pd.notna(r['rows']) else '-'} x "
          f"{r['cols'] if pd.notna(r['cols']) else '-'} | "
          f"{r['observation_start']}..{r['observation_end']} | {r['geographic_coverage']} |")
    A("")
    A("## 4. Dataset yang gagal diunduh / belum terverifikasi")
    A("")
    failed = df[df["verification_status"] != "VERIFIED"]
    if not failed.empty:
        for _, r in failed.iterrows():
            A(f"- **{r['dataset_name']}** - {r['verification_status']}. {r['suitability_reason']}")
    A("")
    A("Kandidat resmi yang **belum terverifikasi / belum diunduh**:")
    A("")
    A("- **BPS Web API** (`webapi.bps.go.id`) - memerlukan API key; pendaftaran lewat SSO PST BPS belum "
      "dilakukan sehingga tidak bisa diuji otomatis. Tanpa ini seri multi tahun (IHPP, backlog per tahun) "
      "hanya tersedia satu tahun.")
    A("- **BPS FLPP-001..020** (realisasi KPR BP Tapera) - ada di katalog `opendata.tapera.go.id`, belum "
      "diunduh; masuk backlog penugasan berikutnya.")
    A("- **Entri `data.go.id` untuk SUP-007** - situs JS-only dan API publik menolak (HTTP 405); kanal "
      "resmi `opendata.tapera.go.id` sudah lengkap sehingga tidak diperlukan.")
    A("- **Tabel indeks IHPP per kabupaten/kota** - tidak ada di publikasi PDF (hanya grafik nasional) dan "
      "halaman statistik-table hanya mengembalikan tahun terbaru.")
    A("- **Data harga per properti individual** - belum ada sumber resmi yang bisa diunduh; lihat bagian 10.")
    A("")
    A("## 5. Isi dan struktur masing-masing dataset")
    A("")
    for _, r in df.iterrows():
        A(f"### {r['dataset_name']}")
        A("")
        A(f"- Institusi: {r['institution']} | format: {r['file_format']} | "
          f"struktur: {r['structure_note'] if pd.notna(r['structure_note']) else '-'}")
        A(f"- Periode observasi: {r['observation_start']} s.d. {r['observation_end']} | frekuensi: {r['frequency']}")
        A(f"- Cakupan geografis: {r['geographic_coverage']}")
        A(f"- Lisensi/ketentuan: {r['license']}")
        A(f"- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`")
        for line in NARRATIVE.get(r["dataset_id"], []):
            A(f"- {line}")
        A("")
    A("## 6. Hasil audit kualitas")
    A("")
    if findings:
        A("| Dataset | Kategori | Pemeriksaan | Severity | Detail |")
        A("|---|---|---|---|---|")
        for f in findings:
            A(f"| {f['dataset_id']} | {f['category']} | {f['check']} | {f['severity']} | {f['detail']} |")
    else:
        A("Belum ada temuan.")
    A("")
    A("## 7. Kelayakan untuk masing-masing fitur proyek")
    A("")
    A("| Fitur | Kebutuhan data | Dataset | Status | Catatan |")
    A("|---|---|---|---|---|")
    for feat, need, ds, status, note in FEATURE_EVAL:
        A(f"| {feat} | {need} | {ds} | {status} | {note} |")
    A("")
    A("## 8. Keterbatasan data")
    A("")
    A("- SHPR hanya mencakup 18 kota (Jabodebek & Banten, Bandung, Surabaya, Semarang, Yogyakarta, "
      "Manado, Makassar, Denpasar, Pontianak, Banjarmasin, Bandar Lampung, Palembang, Padang, Medan, Batam, "
      "Balikpapan, Pekanbaru, Samarinda). Tidak boleh diklaim mewakili pasar properti Indonesia.")
    A("- Indeks harga bukan harga dalam rupiah; tidak boleh disajikan sebagai harga jual rumah.")
    A("- SHPR tidak memuat data supply: survei BI mengumpulkan unit terbangun/terjual tetapi tidak dipublikasikan.")
    A("- Seri indeks kota hanya 18 triwulan (2022Q2-2026Q3); seri nasional 31 triwulan (2019Q1-2026Q3), "
      "vintage lama menambah 2018Q1-Q4.")
    A("- 46 dari 76 seri kota pada vintage 2026Q3 memiliki nilai indeks identik beruntun (carry-forward).")
    A("- Perubahan tahun dasar indeks (2002=100 -> 2018=100) terjadi di 2022Q3; seri tidak boleh digabung tanpa harmonisasi.")
    A("- Tidak ada dataset harga per properti individual dari sumber resmi, sehingga fitur prediksi harga "
      "individual dan affordability index belum dapat dikerjakan.")
    A("- Outlier pada kolom unit BP Tapera (ribuan nilai di luar pagar 3xIQR) adalah artefak distribusi "
      "banyak nol pada kolom status, bukan kesalahan data. Ambang IQR tidak cocok untuk kolom count "
      "sparse; pakai aturan bisnis (unit > 0, status berurutan) saat validasi Silver.")
    A("- Kode wilayah BP Tapera berupa nama (KAB ACEH BARAT, KOTA PALEMBANG), sedangkan BPS memakai kode "
      "BPS; join wajib lewat master wilayah, dan normalisasi nama (huruf besar, prefiks KAB/KOTA) wajib.")
    A("- Ekstraksi tabel backlog dari PDF Statistik Perumahan 2026 mencapai 39/39 baris provinsi, tetapi "
      "468 dari 514 nama kabupaten/kota unik untuk backlog 1 (483 untuk backlog 2). Sisa baris hilang "
      "karena watermark BPS memotong nilai di dalam sel; tabel hunts layak per kabupaten/kota dari "
      "BPS statistics-table (514 baris) dipakai sebagai pelengkap.")
    A("")
    A("## 9. Rekomendasi dataset utama")
    A("")
    A("- **Indeks harga regional (utama)**: SHPR/IHPR Primer Bank Indonesia - dipakai untuk trend, "
      "perbandingan kota, dan forecasting indeks.")
    A("- **Pendukung cakupan geografis**: IHPP BPS - ditampilkan terpisah (konstruktor berbeda).")
    A("- **Arsip**: `shpr_series_2025Q3.xlsx` untuk memulihkan 2018Q1-Q4.")
    A("")
    A("## 10. Dataset tambahan yang masih dibutuhkan")
    A("")
    A("- Backlog kepemilikan & kelayakan hunian, jumlah rumah tangga, kondisi rummah dan fasilitas (BPS).")
    A("- Data supply perumahan per wilayah dan tipe (BP Tapera SUP-001/002/003/007).")
    A("- Pengeluaran dan pendapatan rumah tangga untuk konteks affordability (BPS).")
    A("- Sumber harga per unit (asking price) yang legal & terlacak bila fitur prediksi harga individual mau dikerjakan.")
    A("")
    A("## 11. Kesimpulan")
    A("")
    A("Data **sudah cukup** untuk membangun dan mendemonstrasikan: dashboard indeks harga regional "
      "(18 kota), perbandingan antarkota dan tipe rumah, pipeline ingestion otomatis (Bronze-Silver-Gold "
      "Delta di ADLS/Spark/ADF), aplikasi web dengan Azure Function API, serta model forecasting indeks harga "
      "dengan 3 siklus retraining walk-forward.")
    A("")
    A("Data **belum cukup** untuk: fitur Housing Conditions (backlog/kelayakan), indikasi supply "
      "Developer Market Insights, affordability index, dan prediksi harga rumah individual. Fitur-fitur ini "
      "bergantung pada dataset BPS dan BP Tapera yang statusnya masih menunggu verifikasi.")
    A("")

    (AUDIT / "audit_summary.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
