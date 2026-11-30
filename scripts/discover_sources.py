"""Tahap 1 - Source discovery.

Holds the registry of OFFICIAL sources for the Indonesia Housing Market
Intelligence Platform and verifies that each source page/file is reachable.

Every entry must point at the publishing institution's own domain. Third-party
mirrors (Kaggle, GitHub, blogs) are deliberately absent.

Run: python3 scripts/discover_sources.py [--check]
"""

from __future__ import annotations

import argparse
import subprocess

from _pipeline_lib import (
    METADATA,
    UA,
    ensure_dirs,
    log,
    now_utc,
    write_csv,
)

# --------------------------------------------------------------------------- registry
# verification: VERIFIED  = file already downloaded and opened locally
#               REACHABLE = URL responded when checked
#               UNVERIFIED = not yet accessed / blocked
SOURCES = [
    {
        "dataset_id": "bi_shpr_series_2026q3",
        "institution": "Bank Indonesia",
        "dataset_name": "Data Series Survei Harga Properti Residensial di Pasar Primer Triwulan III 2026",
        "page_url": "https://www.bi.go.id/id/publikasi/laporan/Pages/SHPR_Tw_III_2026.aspx",
        "download_url": "https://www.bi.go.id/id/publikasi/laporan/Documents/Data-Series-SHPR_Tw_III_2026.zip",
        "fetch": "direct",
        "local_filename": "shpr_series_2026Q3.xlsx",
        "extract_from_zip": True,
        "file_format": "XLSX (in ZIP)",
        "observation_start": "2019Q1 (nasional); 2022Q2 (kota)",
        "observation_end": "2026Q3",
        "frequency": "Triwulanan",
        "geographic_coverage": "18 kota + agregat nasional",
        "license": "Tidak ada lisensi data terbuka eksplisit; footer '© Bank Indonesia'; metadata SHPR §1.4: data agregat bersifat publik, sumber & data individual dirahasiakan (UU 23/1999)",
        "provenance_note": "Disediakan sebagai Lampiran 2 pada halaman laporan SHPR triwulan III 2026; ZIP member mtime 2026-11-06",
        "verification": "VERIFIED",
    },
    {
        "dataset_id": "bi_shpr_series_2025q3",
        "institution": "Bank Indonesia",
        "dataset_name": "Data Series SHPR Primer BI Triwulan III 2025 (2018=100) - arsip bulk lama",
        "page_url": "https://www.bi.go.id/id/publikasi/laporan/default.aspx?Kategori=survei%20harga%20properti%20residensial%20di%20pasar%20primer&Periode=",
        "download_url": "https://www.bi.go.id/id/publikasi/laporan/Documents/shpr.zip",
        "fetch": "direct",
        "local_filename": "shpr_series_2025Q3.xlsx",
        "extract_from_zip": True,
        "file_format": "XLSX (in ZIP)",
        "observation_start": "2018Q1 (nasional); 2022Q2 (kota)",
        "observation_end": "2025Q3",
        "frequency": "Triwulanan",
        "geographic_coverage": "18 kota + agregat nasional",
        "license": "sama dengan shpr_series_2026q3",
        "provenance_note": "Satu-satunya arsip yang memuat 2018Q1-Q4 (tahun dasar); bulk legacy tidak diperbarui sejak 2025-11-06",
        "verification": "VERIFIED",
    },
    {
        "dataset_id": "bi_legacy_shpr_zip",
        "institution": "Bank Indonesia",
        "dataset_name": "Bulk ZIP SHPR (tautan legacy di halaman laporan) - arsip",
        "page_url": "https://www.bi.go.id/id/publikasi/laporan/default.aspx?Kategori=survei%20harga%20properti%20residensial%20di%20pasar%20primer&Periode=",
        "download_url": "https://www.bi.go.id/id/publikasi/laporan/Documents/shpr.zip",
        "fetch": "direct",
        "local_filename": "bi_legacy_shpr.zip",
        "extract_from_zip": False,
        "file_format": "ZIP",
        "observation_start": "2018Q1 (nasional); 2022Q2 (kota)",
        "observation_end": "2025Q3",
        "frequency": "Triwulanan",
        "geographic_coverage": "18 kota + agregat nasional",
        "license": "sama dengan shpr_series_2026q3",
        "provenance_note": "Bulk link legacy; refresh terakhir 2026-11-06 (isi 2025Q3). Disimpan sebagai arsip, bukan sumber ingestion primer.",
        "verification": "VERIFIED",
    },
    {
        "dataset_id": "bi_shpr_report_2026q3",
        "institution": "Bank Indonesia",
        "dataset_name": "Survei Harga Properti Residensial di Pasar Primer Triwulan III 2026 (laporan)",
        "page_url": "https://www.bi.go.id/id/publikasi/laporan/Pages/SHPR_Tw_III_2026.aspx",
        "download_url": "https://www.bi.go.id/id/publikasi/laporan/Documents/SHPR_Tw_III_2026.pdf",
        "fetch": "direct",
        "local_filename": "SHPR_Tw_III_2026.pdf",
        "extract_from_zip": False,
        "file_format": "PDF",
        "observation_start": "2026Q3",
        "observation_end": "2026Q3",
        "frequency": "Triwulanan",
        "geographic_coverage": "Nasional + 18 kota",
        "license": "Tidak ada lisensi data terbuka eksplisit; footer '© Bank Indonesia'",
        "provenance_note": "Memo metodologi resmi (16 kota awal + 2 kota tambahan 2018Q1; base year 2002->2018 di 2022Q3)",
        "verification": "VERIFIED",
    },
    {
        "dataset_id": "bi_shpr_metadata_2022",
        "institution": "Bank Indonesia",
        "dataset_name": "Metadata Survei Harga Properti Residensial (SHPR)",
        "page_url": "https://www.bi.go.id/id/statistik/Metadata/Survei/Documents/3-Metadata-SHPR-2022.pdf",
        "download_url": "https://www.bi.go.id/id/statistik/Metadata/Survei/Documents/3-Metadata-SHPR-2022.pdf",
        "fetch": "direct",
        "local_filename": "bi_shpr_metadata_2022.pdf",
        "extract_from_zip": False,
        "file_format": "PDF",
        "observation_start": "-",
        "observation_end": "Desember 2022 (status update metadata)",
        "frequency": "Tidak berlaku",
        "geographic_coverage": "18 kota",
        "license": "Tidak ada lisensi data terbuka eksplisit",
        "provenance_note": "Definisi indeks, cakupan, metode chain index, bobot KPR 2018, kebijakan diseminasi",
        "verification": "VERIFIED",
    },
    {
        "dataset_id": "bps_statistik_perumahan_2026",
        "institution": "BPS",
        "dataset_name": "Statistik Perumahan 2026 (backlog kepemilikan & backlog kelayakhunian)",
        "page_url": "https://www.bps.go.id/id/publication/2026/08/31/777a9ca5c6cfd2a1d8626198/statistik-perumah-2026.html",
        "download_url": "https://webapi.bps.go.id/download.php?f=<token-dari-page_url>",
        "fetch": "bps_publication",
        "local_filename": "bps_statistik_perumah_2026.pdf",
        "extract_from_zip": False,
        "file_format": "PDF",
        "observation_start": "2025",
        "observation_end": "2026",
        "frequency": "Tahunan (Susenas Maret)",
        "geographic_coverage": "Nasional, 38 provinsi, 514 kabupaten/kota",
        "license": "Hak Cipta BPS;-commercial reproduction prohibited without written permission; wajib mengutip BPS",
        "provenance_note": "Katalog 3303002, nomor publikasi 04200.26010, rilis 2026-08-31, 292 halaman, 38 tabel. Backlog 1 = belum memiliki rumah; backlog 2 = milik sendiri tapi tidak layak huni (ambang luas lantai 7,2 m2 per kapita)",
        "verification": "VERIFIED",
    },
    {
        "dataset_id": "bps_indikator_perumahan_kesehatan_lingkungan_2025",
        "institution": "BPS",
        "dataset_name": "Indikator Perumahan dan Kesehatan Lingkungan 2025",
        "page_url": "https://www.bps.go.id/id/publication/2025/12/12/e73efd3b09f4c257ef30cbef/indikator-perumah-dan-kesehatan-lingkungan-2025.html",
        "download_url": "https://webapi.bps.go.id/download.php?f=<token-dari-page_url>",
        "fetch": "bps_publication",
        "local_filename": "bps_indikator_perumahan_kesehatan_lingkungan_2025.pdf",
        "extract_from_zip": False,
        "file_format": "PDF",
        "observation_start": "2023",
        "observation_end": "2025",
        "frequency": "Tahunan (Susenas Maret)",
        "geographic_coverage": "Nasional dan provinsi",
        "license": "Hak Cipta BPS; wajib mengutip BPS",
        "provenance_note": "Katalog 3301001, nomor publikasi 04200.25024, ISSN 2302-5905, 430 halaman, 119 tabel; tabel backlog 1 per provinsi 2023-2025",
        "verification": "VERIFIED",
    },
    {
        "dataset_id": "bps_statistik_kesejahteraan_rakyat_2025",
        "institution": "BPS",
        "dataset_name": "Statistik Kesejahteraan Rakyat 2025",
        "page_url": "https://www.bps.go.id/id/publication/2025/10/10/b37dd4fb6b1727f8cf3c0271/statistik-kesejahteraan-rakyat-2025.html",
        "download_url": "https://webapi.bps.go.id/download.php?f=<token-dari-page_url>",
        "fetch": "bps_publication",
        "local_filename": "bps_statistik_kesejahteraan_rakyat_2025.pdf",
        "extract_from_zip": False,
        "file_format": "PDF",
        "observation_start": "2025",
        "observation_end": "2025",
        "frequency": "Tahunan",
        "geographic_coverage": "Nasional, provinsi, kabupaten/kota",
        "license": "Hak Cipta BPS; wajib mengutip BPS",
        "provenance_note": "Katalog 4101002, nomor publikasi 04200.25015, 584 halaman; mencakup demografi, pendidikan, kesehatan, fertilitas, perumahan, TIK",
        "verification": "VERIFIED",
    },
    {
        "dataset_id": "bps_ihpp_2025",
        "institution": "BPS",
        "dataset_name": "Indeks Harga Properti Perumahan 2025",
        "page_url": "https://www.bps.go.id/id/publication/2025/12/30/7f0654d2e93cbdf636093218/indeks-harga-properti-perumahan-2025.html",
        "download_url": "https://webapi.bps.go.id/download.php?f=<token-dari-page_url>",
        "fetch": "bps_publication",
        "local_filename": "bps_ihpp_2025.pdf",
        "extract_from_zip": False,
        "file_format": "PDF",
        "observation_start": "2025",
        "observation_end": "2025",
        "frequency": "Tahunan (publikasi); underlying SHPP bulanan",
        "geographic_coverage": "58 kabupaten/kota, 36 provinsi",
        "license": "'Hak Cipta © 2023 Badan Pusat Statistik'; tautan ketentuan penggunaan di halaman publikasi",
        "provenance_note": "Nomor katalog 7102059, nomor publikasi 06200.25021; token download session-scoped sehingga URL tidak stabil",
        "verification": "VERIFIED",
    },
]



TAPERA_DATASETS = [
    ("sup-001", "SUP-001 Data Supply Perumahan",
     "https://opendata.tapera.go.id/dataset/sup-001-data-supply-perumahan-fe08",
     "https://meta.tapera.go.id/public/question/1d0f4f48-2e13-43c0-8af7-6ed71b1a364d",
     "Nasional (38 provinsi, 457 kab/kota, 2.571 kecamatan, 33.889 perumahan, 14.624 pengembang)",
     "2020-06 s.d. 2026-11 (bulanan, updatedAt: Month)"),
    ("sup-002", "SUP-002 Data Supply Perumahan Berdasarkan Provinsi",
     "https://opendata.tapera.go.id/dataset/sup-002-data-supply-perumahan-berdasarkan-provinsi-13dc",
     "https://meta.tapera.go.id/public/question/e2df697e-fb46-40c3-a418-a6dfad06cb9f",
     "38 provinsi", "Kumulatif s.d. 24 Agt 2026 (tanpa kolom waktu)"),
    ("sup-003", "SUP-003 Data Supply Perumahan Berdasarkan Kabupaten",
     "https://opendata.tapera.go.id/dataset/sup-003-data-supply-perumahan-berdasarkan-kabupaten-d439",
     "https://meta.tapera.go.id/public/question/f1082962-58a3-4811-9e5b-db9d836b6fe3",
     "457 kabupaten/kota", "Kumulatif s.d. 24 Agt 2026 (tanpa kolom waktu)"),
    ("sup-004", "SUP-004 Data Supply Perumahan Berdasarkan Asosiasi",
     "https://opendata.tapera.go.id/dataset/sup-004-data-supply-per abrieron-berdasarkan-asosiasi-f300",
     "https://meta.tapera.go.id/public/question/5c3fff75-c21d-4d40-9369-27360295e658",
     "22 asosiasi pengembang", "Kumulatif s.d. 24 Agt 2026 (tanpa kolom waktu)"),
    ("sup-005", "SUP-005 Data Supply Perumahan Berdasarkan Pengembang",
     "https://opendata.tapera.go.id/dataset/sup-005-data-supply-perumahan-berdasarkan-pengembang-0104",
     "https://meta.tapera.go.id/public/question/68c9d64f-cbd0-4f9c-a436-cdfedab95247",
     "14.624 pengembang", "Kumulatif s.d. 24 Agt 2026 (tanpa kolom waktu)"),
    ("sup-006", "SUP-006 Data Supply Perumahan Berdasarkan Perumahan",
     "https://opendata.tapera.go.id/dataset/sup-006-data-supply-perumahan-berdasarkan-perumahan-f57b",
     "https://meta.tapera.go.id/public/question/d17cdba9-107d-49eb-b821-ef2e36d55a74",
     "33.889 nama perumahan", "2020-06 s.d. 2026-11 (bulanan, updatedAt: Month)"),
    ("sup-007", "SUP-007 Data Supply Perumahan Berdasarkan Tipe Rumah",
     "https://opendata.tapera.go.id/dataset/sup-007-data-supupply-perumah-berdasarkan-tipe-rumah-4c4a",
     "https://meta.tapera.go.id/public/question/2d716a44-f178-4a77-8d16-2f6a41b95d86",
     "Nasional, tipeRumah: tapak & susun", "2020-06 s.d. 2026-11 (bulanan, updatedAt: Month)"),
]


# Local file names as served by BP Tapera (CSV and XLSX naming is not identical
# for SUP-006 - both variants exist upstream).
LOCAL_SUFFIX = {
    "sup-001": {"csv": "_data-supply-perumahan", "xlsx": "_data-supply-perumahan"},
    "sup-002": {"csv": "_data-supply-perumahan-provinsi", "xlsx": "_data-supply-perumahan-provinsi"},
    "sup-003": {"csv": "_data-supply-perumahan-kabupaten", "xlsx": "_data-supply-perumahan-kabupaten"},
    "sup-004": {"csv": "_data-supply-perumahan-asosiasi", "xlsx": "_data-supply-perumahan-asosiasi"},
    "sup-005": {"csv": "_data-supply-perumah-pengembang", "xlsx": "_data-supply-perumah-pengembang"},
    "sup-006": {"csv": "_data-supply-perumah-perumah", "xlsx": "_data-supply-perumah-perumahan"},
    "sup-007": {"csv": "_data-supply-perumah-tipe-rumah", "xlsx": "_data-supply-perumah-tipe-rumah"},
}


def tapera_entries() -> list[dict]:
    """BP Tapera open data (SUP-001..SUP-007), CSV + XLSX per dataset."""
    out = []
    for code, name, page, question, coverage, period in TAPERA_DATASETS:
        for ext, desc in (("csv", "CSV"), ("xlsx", "XLSX")):
            local = f"{code}{LOCAL_SUFFIX[code][ext]}.{ext}"
            out.append(
                {
                    "dataset_id": f"tapera_{code}_{ext}",
                    "institution": "BP Tapera",
                    "dataset_name": name,
                    "page_url": page,
                    "download_url": f"{question}.{ext}",
                    "local_filename": local,
                    "extract_from_zip": False,
                    "file_format": desc,
                    "observation_start": period.split(" s.d. ")[0],
                    "observation_end": period.split(" s.d. ")[-1].split(" (")[0],
                    "frequency": "Bulanan" if "bulanan" in period else "Kumulatif",
                    "geographic_coverage": coverage,
                    "license": "CC-BY-4.0 (Visibilitas Publik, Akses File Mentah)",
                    "provenance_note": "Portal Data Terintegrasi BP Tapera (opendata.tapera.go.id); file di-host Metabase; data supply AKTUAL (stok unit terdaftar + status), bukan rencana pembangunan",
                    "verification": "VERIFIED",
                    "fetch": "direct",
                }
            )
    return out


# --------------------------------------------------------------------------- BPS Statistics Table
# Tabel Statistik BPS: halaman HTML menyematkan payload JSON. Yang disimpan
# di data/raw adalah rekonstruksi payload itu, bukan HTML-nya.
# Manifest ini statis (bukan hasil membaca data/raw) supaya tabel tetap bisa
# diunduh di clone baru, sebelum file raw ada.
# Kolom: stem, table_id_encoded, title, unit, subject, observation_start,
#        observation_end, geographic_coverage, last_update
BPS_STATISTICS_TABLES = [
    ("hunian_layak_per_kabupaten_kota_persen", "MjY5OSMy",
     "11.1.1.(a) Persentase Rumah Tangga yang Memiliki Akses Terhadap Hunian Yang Layak Menurut Kabupaten/Kota",
     "Persen", "Tujuan Pembangunan Berkelanjutan 2025", "2025", "2025",
     "514 kabupaten/kota", "2026-04-30 11:16:15"),
    ("hunian_layak_per_provinsi_persen", "MTI0MSMy",
     "11.1.1.(a) Persentase Rumah Tangga yang Memiliki Akses Terhadap Hunian Yang Layak Menurut Provinsi",
     "Persen", "Tujuan Pembangunan Berkelanjutan 2025", "2025", "2025",
     "39 provinsi", "2026-04-15 03:08:40"),
    ("ihpp_indeks_harga_properti_perumah_2019_100_jenis_properti", "MjU0NyMy",
     "Indeks Harga Properti Perumahan (IHPP) (Maret 2019=100) Menurut Jenis Properti",
     None, "Harga Perdagangan Besar", "2019", "2025",
     "3 jenis properti (indeks, bukan harga rupiah)", "2026-01-09 08:45:37"),
    ("ihpp_pertumbuhan_yoy_2019_100_jenis_properti", "MjU0OSMy",
     "Pertumbuhan Indeks Harga Properti Perumahan (IHPP) (Tahun ke Tahun) (Maret 2019=100) Menurut Jenis Properti",
     "Persen", "Harga Perdagangan Besar", "2019", "2025",
     "3 jenis properti (pertumbuhan YoY)", "2026-01-09 08:46:11"),
    ("luas_lantai_ge7_2_m2_per_kapita_per_kabupaten_kota", "MjgzMSMy",
     "Persentase Rumah Tangga yang Tinggal di Bangunan Tempat Tinggal dengan luas lantai lebih dari sama dengan 7.2 m2 per kapita menurut Kabupaten/Kota",
     "Persen", None, "2025", "2025",
     "514 kabupaten/kota", "2026-08-29 07:00:49"),
    ("pengeluaran_per_kapita_disesuaikan_metode_baru", "NDE2IzI=",
     "[Metode Baru] Pengeluaran per Kapita Disesuaikan",
     "Ribu Rupiah/Orang/Tahun", "Tujuan Pembangunan Berkelanjutan Edisi I", "2026", "2026",
     "553 observasi lintas 579 kategori wilayah", "2026-11-05 16:57:26"),
    ("proporsi_akses_air_minum_layak_bersustainable_40_bawah", "MTU1NiMy",
     "Persentase Rumah Tangga Yang Memiliki Akses Terhadap Layanan Sumber Air Minum Layak Dan Berkelanjutan (40% Bawah), Menurut Daerah Tempat Tinggal",
     "Persen", "Tujuan Pembangunan Berkelanjutan Edisi I", "2019", "2019",
     "3 daerah tempat tinggal", "2019-10-04 00:00:00"),
    ("proporsi_akses_layanan_sanitasi_layak", "MTI2NyMy",
     "Proporsi Rumah Tangga Yang Memiliki Akses Terhadap Layanan Sanitasi Layak",
     "Persen", "Tujuan Pembangunan Berkelanjutan Edisi I", "2025", "2025",
     "39 provinsi", "2026-07-06 15:06:12"),
    ("proporsi_status_kepemilikan_milik_dan_sewa_kontrak_per_provinsi", "MjAxOCMy",
     "Proporsi rumah tangga dengan status kepemilikan rumah milik dan sewa/kontrak menurut provinsi",
     None, "Tujuan Pembangunan Berkelanjutan Edisi I", "2023", "2023",
     "39 provinsi x 2 status kepemilikan", "2024-05-22 07:27:59"),
    ("status_kepemilikan_bangunan_milik_sendiri_per_provinsi", "ODQ5IzI=",
     "Persentase Rumah Tangga menurut Provinsi dan Status Kepemilikan Bangunan Tempat Tinggal yang Ditempati Milik Sendiri",
     "Persen", "Perumahan", "2025", "2025",
     "39 provinsi", "2025-12-16 14:31:27"),
]


def statistics_table_entries() -> list[dict]:
    """BPS Statistics Table payloads (10 tabel JSON) di data/raw/bps/statistics_tables/.

    `source_url` adalah URL kanonik tabel tanpa slug; `download_url` memakai
    varian `index.html` yang bisa diambil tanpa slug. Both point to the same
    table, but only the latter is fetchable.
    """
    out = []
    for stem, enc, title, unit, subject, obs_start, obs_end, coverage, last_update in BPS_STATISTICS_TABLES:
        canonical = f"https://www.bps.go.id/id/statistics-table/2/{enc}/"
        out.append(
            {
                "dataset_id": f"bps_table_{stem}",
                "institution": "BPS",
                "dataset_name": title,
                "page_url": canonical,
                "download_url": f"https://www.bps.go.id/id/statistics-table/2/{enc}/index.html",
                "local_filename": f"statistics_tables/{stem}.json",
                "extract_from_zip": False,
                "file_format": "JSON (BPS Statistics Table payload)",
                "observation_start": obs_start,
                "observation_end": obs_end,
                "frequency": "Tahunan (halaman statistik-table hanya mengembalikan tahun terbaru)",
                "geographic_coverage": coverage,
                "license": "BPS Terms of Use: wajib mengutip BPS (judul, tanggal akses, tautan)",
                "provenance_note": (
                    f"last_update {last_update}; unit {unit or 'tidak dinyatakan'}; "
                    f"subject {subject or 'tidak dinyatakan'}; tidak ada tombol XLSX di halaman "
                    f"statistik-table; payload JSON disematkan di HTML"
                ),
                "verification": "VERIFIED",
                "fetch": "bps_table",
            }
        )
    return out


def check_url(url: str, timeout: int = 150) -> tuple[str, str]:
    """Return (status, http_code_or_error). No file is downloaded.

    Pakai GET dengan `--max-filesize`, bukan HEAD: server BPS statistics-table
    dan Tapera menjawab 404 untuk HEAD padahal GET-nya normal.
    `--max-filesize` membuat probe berhenti begitu 100 KB pertama masuk, jadi
    kode HTTP tetap terbaca tanpa mengunduh seluruh file.
    Timeout longgar: Metabase membuat file XLSX SUP-001 on-the-fly, butuh
    lebih dari 45 detik sebelum byte pertama keluar.
    """
    if "<" in url:
        return ("TOKEN_REQUIRED", "n/a")
    cmd = [
        "curl", "-sS", "-L", "--http1.1", "-A", UA,
        "--max-filesize", "100000", "--max-time", str(timeout),
        "-o", "/dev/null", "-w", "%{http_code}", url,
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 15)
    except subprocess.TimeoutExpired:
        return ("TIMEOUT", "n/a")
    code = (proc.stdout or "").strip()
    # exit 63 = file lebih besar dari --max-filesize; responsnya tetap valid.
    if code and (proc.returncode == 0 or proc.returncode == 63):
        return ("REACHABLE", code)
    err = (proc.stderr or "").strip().splitlines()
    return ("ERROR", err[-1] if err else f"exit {proc.returncode}")


def main(run_check: bool) -> None:
    ensure_dirs()
    rows = []
    for s in SOURCES + statistics_table_entries() + tapera_entries():
        row = dict(s)
        row["accessed_at"] = now_utc()
        if run_check:
            # Untuk publikasi BPS, URL unduhan berisi token session. Yang dicek
            # adalah halaman publikasinya - token diambil saat runtime.
            probe = s["page_url"] if s.get("fetch") == "bps_publication" else s["download_url"]
            status, code = check_url(probe)
            row["url_check"] = f"{status} ({code})"
        rows.append(row)

    fieldnames = [
        "dataset_id", "institution", "dataset_name", "page_url", "download_url",
        "local_filename", "file_format", "observation_start", "observation_end",
        "frequency", "geographic_coverage", "license", "provenance_note",
        "verification", "fetch", "accessed_at", "url_check",
    ]
    out = METADATA / "source_registry.csv"
    write_csv(out, rows, fieldnames)
    log(f"source registry: {len(rows)} entries -> {out}")
    for r in rows:
        log(f"  [{r['verification']:10s}] {r['institution']:15s} {r['dataset_id']}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="probe URL tiap entri registry")
    a = ap.parse_args()
    main(a.check)
