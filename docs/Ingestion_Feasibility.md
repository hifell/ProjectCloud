# Ingestion Feasibility — Indonesia Housing Market Intelligence Platform

Dasar: fakta yang sudah diverifikasi lewat unduhan nyata pada 2026-11-14/15. Yang belum terverifikasi ditandai.

---

## 1. Ringkasan per sumber

| Sumber | Metode pengambilan | Frekuensi ingestion | Otomatisasi | Kendala teknis | Rekomendasi teknologi |
|---|---|---|---|---|---|
| **BI SHPR (indeks harga)** | Static HTTPS ZIP, pola URL per triwulan: `https://www.bi.go.id/id/publikasi/laporan/Documents/Data-Series-SHPR_Tw_{I\|II\|III\|IV}_{YYYY}.zip` | Triwulanan, ingest ~1-2 hari setelah rilis (rilis ±6 minggu setelah periode survei) | **Tinggi** — tanpa API, tanpa autentikasi, URL deterministik | `bi.go.id` **reset koneksi** bila HTTP/2 tanpa browser UA; butuh `curl --http1.1 -A "<UA>"`. ZIP berisi 1 workbook XLSX (3 sheet, grid lebar, header di baris 6-7, baris kosong berformat sampai baris 104) | ADF **Web/Linked Service (HTTP)** → ADLS Gen2 Bronze (raw) → Databricks/Spark Structured Streaming (Auto Loader, readFiles) → Delta Silver |
| **BI SHPR arsip 2025Q3** | `shpr.zip` (bulk legacy) | Tidak terjadwal — hanya untuk arsip 2018Q1-Q4 | Rendah | Link bulk **tidak diperbarui sejak 2025-11-06** (tertinggal 4 triwulan) — jangan dipakai sebagai sumber primer | Unduh sekali manual, simpan sebagai Bronze statis |
| **BPS IHPP (publikasi PDF)** | `webapi.bps.go.id/download.php?f=<token>`; token diambil dari `href` di halaman publikasi, **wajib membawa cookie session** dari halaman yang sama | Tahunan (rilis 30 Des 2025 untuk data 2025) | Sedang — token session-scoped, berubah tiap halaman | Tanpa cookie → HTTP 400; token berubah → pipeline harus ambil token + cookie saat runtime; PDF terenkripsi (AES; izin baca/print ada, perubahan tidak). **Token + cookie sudah diotomatisasi** di `scripts/_bps_acquire.py` (dipakai `download_datasets.py`), jadi tidak ada langkah manual | ADF Web (grab token+cookie, unduh) → Bronze PDF; ekstraksi tabel via Spark PDF/`tabula`/pdfplumber; **uji ekstraksi dulu**: Tabel 5-6 (indeks per kab/kota) TIDAK ada sebagai teks di PDF ini |
| **BPS Tabel Statistik (JSON)** | `https://www.bps.go.id/id/statistics-table/2/<base64 id>/index.html` — payload JSON disematkan di HTML. **Slug halaman tidak berpengaruh**; bentuk kanonik tanpa slug (`/2/<id>/`) mengembalikan 404 | Tahunan; halaman hanya mengembalikan **tahun terbaru** | Sedang — tapi slug tidak perlu didaftarkan manual: `scripts/discover_sources.py` menyimpan manifest statis 10 tabel, `download_datasets.py` mengambil payload-nya otomatis | Tidak ada tombol XLSX; parameter tahun diabaikan; payload perlu di-decode (kunci `datacontent` = gabungan kode dimensi). Catatan mojibake: `unicode_escape` merusak UTF-8 (`m²`→`mÂ²`) — dipakai `repair_mojibake()` | ADF Web + parser (`scripts/parse_bps_statistics_tables.py`) → Delta Silver per tabel |
| **BPS Web API** | `https://webapi.bps.go.id/v1/api/list/model/publication/domain/0000/key/{KEY}` | Sesuai endpoint | **Tinggi bila key ada** | WAJIB API key; pendaftaran lewat SSO PST BPS (`sso-pst.bps.go.id`), 2-3 key per pengguna, wajib menerima Terms of Use baru; key tidak boleh ada di source code publik | ADF Web dengan **Key Vault secret** + stored procedure ADF; saat ini **belum terverifikasi** (butuh akun email BPS) |
| **BPS Statistik Perumahan 2026 (PDF)** | Sama seperti IHPP: token + cookie session | Tahunan (rilis 31 Agu 2026 untuk observasi 2025-2026) | Sedang | PDF 292 hlm terenkripsi; tabel terputus watermark sehingga ekstraksi regex hanya menjangkau 468/514 kab/kota untuk backlog 1 | Bronze PDF + ekstraksi tabel (`scripts/extract_sp2026_backlog.py`), hasil CSV ke Silver; atau manual QA 46 baris hilang |
| **BP Tapera SUP-001…007** | `https://meta.tapera.go.id/public/question/<uuid>.{csv\|xlsx}` — tanpa login, tanpa API key | Bulanan (data per bulan 2020-06 … 2026-11) | **Tinggi** | Nama file CSV ≠ XLSX (header dan nama file berbeda, bahkan untuk SUP-006); **tanpa kode numerik wilayah** (hanya nama) → perlu join master wilayah BPS; kolom `updatedAt: Month` = timestamp *perubahan status*, bukan periode laporan | ADF Web/Linked Service → Bronze (CSV) → Spark parse header → Silver; snapshot bulanan untuk deteksi perubahan |
| **BP Tapera FLPP-001…020** | Katalog `opendata.tapera.go.id/datasets` | Bulanan | Tinggi | Belum diunduh — di luar cakupan Task 1 | Same as above (nanti) |

## 2. Pola Bronze yang dipakai

```
data/raw/<institusi>/<file>          ← file asli, tidak diubah (verifikasi sha256 di data/metadata/checksums.csv)
data/raw/<institusi>/manifest.json    ← url, retrieved_at, vintage, sha256, catatan
data/processed/                       ← Silver: long table + hasil ekstraksi PDF/JSON
data/preview/<institusi>/             ← pratinjau 20 pertama / 20 terakhir / 10 acak per sheet
data/audit/                           ← laporan audit (xlsx/csv/md) + JSON per dataset
```

## 3. Pemetaan ke Medallion (rencana, belum dieksekusi)

| Layer | Isi | Sumber |
|---|---|---|
| Bronze | File asli + manifest + checksum | Semua file di `data/raw/` |
| Silver | `shpr_index` / `shpr_growth` (long, per triwulan), `bps_backlog`, `bps_hunian_layak`, `bps_ihpp`, `tapera_supply_project`, `tapera_supply_monthly` | Normalisasi `scripts/*.py` |
| Gold | `fact_price_index`, `fact_supply_status`, `fact_backlog`, `dim_wilayah`, `dim_periode` | Join wilayah (kode BPS) + agregasi |

## 4. Utang teknis yang harus diselesaikan sebelum pipeline cloud

1. **Kode wilayah**: SUP-* hanya punya nama wilayah; BPS punya kode. Butuh master wilayah BPS (tahun sesuai) sebagai dimensi `dim_wilayah` untuk join lintas sumber.
2. **Semantik stok Tapera**: tentukan dulu definisi "stok per bulan" (mis. jumlah record dengan `updatedAt` ≤ t dan status terakhir), lalu validasi terhadap total 3.390.002 unit. Tanpa ini, time series supply akan salah.
3. **Kolom `updatedAt: Month`**: perlakukan sebagai timestamp event, bukan dimensi waktu laporan.
4. **Pencatatan versi** (2018Q2 vs 2025Q3) & pembulatan indeks SHPR: harmonisasi presisi 2 desimal + flag `vintage` sebelum digabung.
5. **API key BPS**: belum ada. Selama belum ada, ingestion bergantung scraping halaman BPS (dengan token+cookie) — fragile tapi bisa jalan;mengganti adapter ke Web API cukup.
6. **Streaming**: tidak ada sumber event-stream. Yang realistis: File Watcher/ADF trigger pada file baru di landing zone (event per rilis), Spark Auto Loader untuk ingest inkremental. Klaim harus ditulis sebagai "streaming berbasis rilis file", bukan CDC.
7. **Verifikasi checksum**: unduhan BPS/BI bisa berubah di tengah (Tapera jelas berubah: ukuran file berbeda 299 B antara dua unduhan 10 menit apart). Wajib re-download + re-hash per periode, bukan mengandalkan file lama.
