# Source Registry — Property Market Intelligence & Price Prediction System

Status per sumber: **VERIFIED** = Facta sudah diverifikasi lewat file nyata / halaman resmi.
**UNVERIFIED** = masih asumsi, wajib dicek ulang.

Tanggal akses semua URL di bawah: **2026-11-14**.

---

## A. Bank Indonesia — Survei Harga Properti Residensial (SHPR) Pasar Primer

| Atribut | Nilai | Status |
|---|---|---|
| Nama sumber | Survei Harga Properti Residensial di Pasar Primer (SHPR) → indikator: Indeks Harga Properti Residensial (IHPR) Primer | VERIFIED |
| Penyedia | Bank Indonesia, Departemen Statistik | VERIFIED |
| Halaman laporan per triwulan | https://www.bi.go.id/id/publikasi/laporan/Pages/SHPR_Tw_III_2026.aspx | VERIFIED |
| Index semua laporan | https://www.bi.go.id/id/publikasi/laporan/default.aspx?Kategori=survei%20harga%20properti%20residensial%20di%20pasar%20primer&Periode= | VERIFIED |
| Laporan PDF (triwulan terbaru) | https://www.bi.go.id/id/publikasi/laporan/Documents/SHPR_Tw_III_2026.pdf | VERIFIED |
| **Data series (primer, per triwulan)** | https://www.bi.go.id/id/publikasi/laporan/Documents/Data-Series-SHPR_Tw_III_2026.zip | VERIFIED |
| Bulk zip lama (jangan dipakai) | https://www.bi.go.id/id/publikasi/laporan/Documents/shpr.zip | VERIFIED |
| Metadata survei | https://www.bi.go.id/id/statistik/Metadata/Survei/Documents/3-Metadata-SHPR-2022.pdf | VERIFIED |
| Jenis data | Indeks harga (chain index), triwulanan, primer — **bukan harga absolut** | VERIFIED |
| Format | ZIP → XLSX, 3 sheet (TABEL 1 indeks nasional per tipe; TABEL 2 indeks kota × tipe; TABEL 3 pertumbuhan QoQ & YoY) | VERIFIED |
| Lisensi / ketentuan | Tidak ada lisensi data terbuka eksplisit di halaman. Footer: "©2026 Bank Indonesia". Metadata §1.4: "Bank Indonesia menyajikan data agregat dan bersifat publik"; BI wajib merahasiakan sumber data dan data individual (UU 23/1999). | VERIFIED (teks) / UNVERIFIED (hak redistribusi) |
| Periode data (vintage terbaru) | Nasional 2019Q1–2026Q3; kota 2022Q2–2026Q3 | VERIFIED |
| Periode data (vintage sebelumnya) | Nasional 2018Q1–2025Q3; kota 2022Q2–2025Q3 | VERIFIED |
| Frekuensi pembaruan | Triwulanan, rilis ±6 minggu setelah periode survei (metadata §3.2, §5.2); ARC terbit tiap Desember | VERIFIED |
| Cakupan | 18 kota + agregat nasional; 3 tipe bangunan; ~1.700 developer; survei face-to-face | VERIFIED |
| Basis indeks | 2018 = 100. Komposit nasional dibobot bobot kota dari nilai agunan KPR 2018 | VERIFIED |
| Konsistensi metodologi | s.d. 2022Q2 basis indeks 2002=100; sejak 2022Q3 basis 2018=100 (metadata §5.4) | VERIFIED |
| Metode ingestion | Static HTTPS ZIP, URL berpola per triwulan → **siap ADF (Web/Linked Service)**, tanpa API, tanpa autentikasi | VERIFIED |
| Catatan akses | `bi.go.id` **reset koneksi** bila pakai HTTP/2 tanpa browser UA dari jaringan ini. Berhasil dengan `curl --http1.1 -A "<browser UA>"` | VERIFIED |
| Retensi data | ZIP arsip 2025Q3 (nama `Data Series SHPR Primer BI Triwulan III 2025 (2018=100).xlsx`) berisi 2018Q1–Q4 yang **tidak ada** di vintage 2026Q3 | VERIFIED |

---

## B. Badan Pusat Statistik (BPS) — Indeks Harga Properti Perumahan (IHPP)

| Atribut | Nilai | Status |
|---|---|---|
| Nama sumber | Indeks Harga Properti Perumahan (IHPP) | VERIFIED |
| Publikasi tahunan 2025 | https://www.bps.go.id/id/publication/2025/12/30/7f0654d2e93cbdf636093218/indeks-harga-properti-perumahan-2025.html | VERIFIED |
| Nomor katalog / nomor publikasi | 7102059 / 06200.25021 | VERIFIED |
| Format | PDF (68 halaman) via `webapi.bps.go.id/download.php?f=<token>` | VERIFIED |
| Periode | Data 2025, dihitung dari SHPP 58 kabupaten/kota di 36 provinsi | VERIFIED |
| Frekuensi publikasi | Tahunan (halaman publikasi menyebut "Tahunan") | VERIFIED |
| Lisensi | "Hak Cipta © 2023 Badan Pusat Statistik"; halaman publication menautkan ketentuan penggunaan BPS. Tidak ada lisensi data terbuka eksplisit | VERIFIED (teks) / UNVERIFIED (hak redistribusi) |
| API | BPS Web API (`webapi.bps.go.id`) — **memerlukan API key** | UNVERIFIED |
| Metode ingestion | PDF → ekstraksi tabel (pdftotext -layout + regex, sudah ada `scripts/extract_sp2026_backlog.py`); tabel statistik → decode payload JSON (script `scripts/parse_bps_statistics_tables.py`). Token download session-scoped + wajib cookie | VERIFIED |
| Otomasi unduhan | `scripts/download_datasets.py` menangani token + cookie secara otomatis (`scripts/_bps_acquire.py`); tabel statistik diambil dari payload JSON yang disematkan di HTML. Tidak ada langkah manual | VERIFIED |
| Statistik Perumahan 2026 (backlog) | https://www.bps.go.id/id/publication/2026/08/31/777a9ca5c6cfd2a1d8626198/statistik-perumah-2026.html | Katalog 3303002; PDF 292 hlm; observasi 2025-2026 (Susenas Maret); 38 provinsi + 514 kab/kota | VERIFIED |
| Indikator Perumahan & Kesehatan Lingkungan 2025 | https://www.bps.go.id/id/publication/2025/12/12/e73efd3b09f4c257ef30cbef/indikator-perumah-dan-kesehatan-lingkungan-2025.html | Katalog 3301001; PDF 430 hlm; backlog 1 per provinsi 2023-2025 | VERIFIED |
| Statistik Kesejahteraan Rakyat 2025 | https://www.bps.go.id/id/publication/2025/10/10/b37dd4fb6b1727f8cf3c0271/statistik-kesejahteraan-rakyat-2025.html | Katalog 4101002; PDF 584 hlm; konteks demografi, pendidikan, kesehatan, perumahan | VERIFIED |
| Tabel Statistik BPS (10 tabel JSON) | https://www.bps.go.id/id/statistics-table/2/<base64 id>/index.html — slug halaman **tidak berpengaruh**; bentuk kanonik tanpa slug (`/2/<id>/`) mengembalikan 404 | hunian layak per kab/kota (514), luas lantai >=7,2 m2 per kapita (514), sanitasi (39), air minum (3), status kepemilikan (39), proporsi milik vs sewa (70), pengeluaran per kapita (553), IHPP indeks & YoY (3+3) | VERIFIED |
| Web API BPS | https://webapi.bps.go.id | WAJIB API key (pendaftaran via SSO PST BPS) - belum dimiliki | UNVERIFIED |
| Status audit | **Selesai**: Tabel 2.1-2.4 diekstrak ke `data/processed/sp2026_backlog_*.csv`; 10 tabel statistik di-decode ke `data/processed/bps_tables/*.csv` | VERIFIED |

---

## C. BP Tapera — Data Supply Perumahan (SUP-001 s.d. SUP-007)

Portal resmi: **https://opendata.tapera.go.id/datasets** (`data.tapera.go.id` tidak ada DNS). Unduhan lewat Metabase `https://meta.tapera.go.id/public/question/<uuid>.{csv,xlsx}` — tanpa login/API key.

| Kode | Nama | File lokal | Bentuk | Cakupan | Periode | Lisensi |
|---|---|---|---|---|---|---|
| SUP-001 | Data Supply Perumahan | `sup-001_data-supply-perumah{an}.csv/.xlsx` | 274.823 x 18 | 38 prov, 457 kab/kota, 2.571 kec, 33.889 perumahan, 14.624 pengembang | 2020-06..2026-11 bulanan | CC-BY-4.0 |
| SUP-002 | Berdasarkan Provinsi | `..._provinsi.csv/.xlsx` | 38 x 11 | 38 provinsi | kumulatif s.d. 24 Agt 2026 | CC-BY-4.0 |
| SUP-003 | Berdasarkan Kabupaten | `..._kabupaten.csv/.xlsx` | 457 x 11 | 457 kab/kota | kumulatif | CC-BY-4.0 |
| SUP-004 | Berdasarkan Asosiasi | `..._asosiasi.csv/.xlsx` | 22 x 11 | 22 asosiasi | kumulatif | CC-BY-4.0 |
| SUP-005 | Berdasarkan Pengembang | `..._pengembang.csv/.xlsx` | 14.624 x 11 | 14.624 pengembang | kumulatif | CC-BY-4.0 |
| SUP-006 | Berdasarkan Perumahan | `..._perumah.csv/.xlsx` | 273.678 x 12 | 33.889 perumahan | 2020-06..2026-11 | CC-BY-4.0 |
| SUP-007 | Berdasarkan Tipe Rumah | `..._tipe-rumah.csv/.xlsx` | 147 x 12 | nasional, tapak/susun | 2020-06..2026-11 | CC-BY-4.0 |

Isi: supply **aktual** (stok unit terdaftar + status), bukan rencana. Total 3.390.002 unit. Peringatan semantik: kolom `updatedAt: Month` = timestamp perubahan status (bukan periode laporan); penjumlahan antar bulan menghitung ulang unit; tanpa kode numerik wilayah.

---

## D. Dataset properti individual (asking price)

| Atribut | Nilai | Status |
|---|---|---|
| Kandidat awal | Indonesia Affordable Housing Dataset (Hugging Face) | UNVERIFIED |
| Alternatif | Listing rumah Indonesia (BSTI, OLX, data.go.id, Kaggle) | UNVERIFIED |
| Status | **Ditolak sebagai sumber utama** (master prompt): provenance, lisensi, dan definisi harga tidak dapat dipertanggungjawabkan. Yang terbukti ada: kuesioner SHPP BPS memang mengumpulkan data level properti, tetapi data mikronya tidak dipublikasikan gratis (lihat `docs/Dataset_Decision.md` §3) | C / D |

---

## Akses teknis yang terverifikasi

```bash
# BI — butuh HTTP/1.1 + browser UA dari jaringan ini
curl --http1.1 -A "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36" \
  -o shpr_series_2026Q3.zip \
  "https://www.bi.go.id/id/publikasi/laporan/Documents/Data-Series-SHPR_Tw_III_2026.zip"

# BPS — token download berubah per halaman; timeout lama perlu (file ~19 MB)
curl -A "Mozilla/5.0" -o bps_ihpp_2025.pdf "<URL download.php dari halaman publikasi>"
```

Unduhan otomatis (semua 33 entri registry):

```bash
python3 scripts/download_datasets.py --dry-run   # rencana, tanpa mengunduh
python3 scripts/download_datasets.py             # unduh yang belum ada
python3 scripts/download_datasets.py --force     # unduh ulang semuanya
```

Tiga mode pengambilan ada di `scripts/discover_sources.py` (kolom `fetch`):

| Mode | Entri | Cara kerja |
|---|---|---|
| `direct` | 19 (BI + Tapera) | unduh file biasa; Tapera butuh HTTP/1.1 + browser UA |
| `bps_publication` | 4 (PDF BPS) | ambil token + cookie dari halaman publikasi, lalu unduh `download.php?f=<token>` |
| `bps_table` | 10 (tabel statistik BPS) | ambil HTML halaman, ekstrak payload JSON, tulis sebagai `.json` |

Pemisahan sumber immutable vs mutable: BI dan BPS bersifat immutable — unduhan ulang menghasilkan byte identik (sha256 cocok dengan `data/metadata/checksums.csv`). BP Tapera mutable (supply aktual, diperbarui bulanan) — sha256 berubah tiap unduhan, jadi `checksums.csv` diperbarui otomatis oleh `download_datasets.py` setelah unduhan sukses.
