# Laporan Tahap 1 — Setup Environment, Verifikasi Data Gold & API Lokal

- **Peran:** Anggota 2 — Data Analyst & Frontend Developer
- **Tanggal:** 2026-12-01
- **Status:** Selesai
- **Acuan:** `docs/anggota_2_data_handoff.md`, `docs/gold_final_data_dictionary.md`, `README.md`

---

## 1. Tujuan Tahap 1

Memastikan lingkungan kerja lokal (Python untuk analisis data + Node.js untuk frontend),
seluruh 10 tabel Gold Parquet dari Anggota 1, serta layanan API lokal (`scripts/gold_api.py`)
berfungsi penuh sebelum masuk ke tahap eksplorasi data dan pembangunan dashboard.

---

## 2. Apa yang Dikerjakan

1. **Identifikasi & verifikasi runtime lokal:**
   - Memeriksa ketersediaan interpreter Python dan paket inti (`pandas`, `pyarrow`, `numpy`).
   - Memeriksa ketersediaan runtime JavaScript (`node`, `npm`) untuk pengembangan frontend di tahap berikutnya.
2. **Verifikasi kelengkapan 10 tabel Gold Parquet:**
   - Memeriksa keberadaan seluruh 10 file `.parquet` di `data/gold/parquet/` (termasuk 2 tabel turunan Bank Indonesia: `gold_price_index` dan `gold_price_growth`).
   - Meninjau hasil validator kontrak Gold di `data/audit/gold/gold_validation.json`.
3. **Verifikasi API lokal (`scripts/gold_api.py`):**
   - Menjalankan `scripts/gold_api.py --selftest` untuk menguji 14 rute internal.
   - Membuat dan menjalankan skrip uji HTTP live [analysis/verify_api_live.py](../../analysis/verify_api_live.py) terhadap `gold_api.Handler` pada 12 endpoint utama untuk memeriksa status HTTP, payload JSON, mekanisme `limit`, serta keberadaan header CORS.
4. **Audit kontrak akses API & dokumentasi handoff:**
   - Menelaah implementasi `scripts/gold_api.py` dan membandingkannya dengan `docs/anggota_2_data_handoff.md` serta `docs/gold_dashboard_mapping.md` untuk mengidentifikasi potensi kendala teknis sebelum membangun frontend.

---

## 3. Hasil Verifikasi

### 3.1 Environment Lokal

| Komponen | Hasil Verifikasi | Lokasi / Catatan |
|---|---|---|
| Python | **Python 3.13.13** | `D:\anaconda3\python.exe` *(perintah `python` default di PATH mengarah ke stub WindowsApps; gunakan Anaconda Python)* |
| Paket Data | `pandas 3.0.3`, `pyarrow 24.0.0`, `numpy 2.4.6` | Seluruh paket inti `requirements.txt` tersedia & kompatibel |
| Node.js & npm | **Node v22.20.0**, **npm 10.9.3** | `D:\nodejs\node.exe` — siap untuk inisialisasi frontend SPA di Tahap 4 |

### 3.2 Kelengkapan 10 Tabel Gold & Status Validator

Seluruh **10 dari 10 tabel Gold** tersedia di `data/gold/parquet/` dan dapat dibaca tanpa error:

| No | Tabel Gold | Baris | Kolom | Ukuran (KB) | `decision_status` |
|---|---|---:|---:|---:|---|
| 1 | `dim_geo` | 3.235 | 21 | 176,7 | `provisional_pending_D1f` |
| 2 | `dim_period` | 117 | 12 | 11,3 | `provisional_pending_D1` |
| 3 | `dim_wilayah_successor` | 32 | 16 | 13,9 | `provisional_pending_D1` |
| 4 | `gold_price_index` | 2.680 | 34 | 125,8 | `approved_contract_A` |
| 5 | `gold_price_growth` | 4.864 | 42 | 270,0 | `provisional_pending_D4` |
| 6 | `gold_housing_backlog` | 2.212 | 44 | 196,9 | `provisional_pending_D2` |
| 7 | `gold_housing_condition` | 1.148 | 30 | 79,3 | `approved_contract_D` |
| 8 | `gold_socioeconomic` | 623 | 33 | 64,9 | `approved_contract_E` |
| 9 | `gold_supply_project_latest` | 34.470 | 45 | 3.967,2 | `provisional_pending_D3_D3g` |
| 10 | `gold_geography_exceptions` | 13 | 10 | 8,8 | *(tabel audit/QA)* |

Hasil validator kontrak Gold (`data/audit/gold/gold_validation.json`, terakhir diperbarui `2026-11-29T08:21:20Z`):
- **124 PASS / 4 WARNING / 0 SKIPPED / 0 FAIL**
- Keempat **WARNING** bersifat administratif (bukan kerusakan data):
  1. `T-GEO-D1f-status`: PK `dim_geo` masih provisional (D1-f belum ditandatangani).
  2. `T-PG-D4-status`: D4 (aturan anomali rebase Samarinda) masih PROPOSED.
  3. `T-HB-D2-status`: D2 (kontrak backlog) masih PROPOSED.
  4. `T-SPL-D3-status`: D3 (tabel proyek) + D3-g (kosakata `metric_basis`) masih PROPOSED.

### 3.3 Hasil Uji API Lokal (`scripts/gold_api.py`)

**A. Selftest Internal (`scripts/gold_api.py --selftest`):** **14/14 OK**

- Seluruh rute mengembalikan HTTP `200` (dan `404` untuk `/tidak-ada` sesuai ekspektasi).
- Kedua endpoint harga BI (`/price-index`, `/price-growth`, `/price-trend`, `/city-comparison`) aktif penuh tanpa error `503`.

**B. Uji HTTP Live (`analysis/verify_api_live.py`):** **12/12 OK**

| Endpoint yang Diuji | HTTP | Total Match (`count`) | Baris Dikembalikan | Header CORS |
|---|---:|---:|---:|---|
| `/health` | 200 | — | — | `None` |
| `/tables` | 200 | — | — | `None` |
| `/price-index?area=BANDUNG&building_type=TOTAL&vintage=2026Q3&limit=5` | 200 | 18 | 5 | `None` |
| `/price-trend?area=BANDUNG&building_type=TOTAL&limit=5` | 200 | — | — | `None` |
| `/city-comparison?building_type=TOTAL&period=2026Q3&vintage=2026Q3&series_type=city` | 200 | 17 | 17 | `None` |
| `/backlog?observation_year=2026&backlog_type=backlog_1&limit=3` | 200 | 553 | 3 | `None` |
| `/housing-condition?indicator_code=hunian_layak&geography_level=province&limit=3` | 200 | 38 | 3 | `None` |
| `/socioeconomic?panel_id=per_capita_expenditure&geography_level=province&limit=3` | 200 | 38 | 3 | `None` |
| `/supply?state_year=2026&limit=3` | 200 | 16.777 | 3 | `None` |
| `/geo?geography_level=province&limit=3` | 200 | 38 | 3 | `None` |
| `/periods?period_type=quarter&limit=3` | 200 | 35 | 3 | `None` |
| `/exceptions` | 200 | 13 | 13 | `None` |

---

## 4. Temuan Teknis Penting untuk Pembangunan Frontend

Verifikasi mendalam menemukan **5 catatan teknis penting** yang wajib diantisipasi pada Tahap 3–5:

1. **Endpoint `/price-trend` belum memfilter parameter `vintage`:**
   - Pada `scripts/gold_api.py` (baris 148–163), `/price-trend` hanya memfilter `area` dan `building_type`, sehingga mengembalikan gabungan `vintage=2025Q3` dan `vintage=2026Q3`.
   - **Solusi frontend:** panggil `/price-index` dan `/price-growth` secara terpisah dengan parameter `vintage=2026Q3` eksplisit, atau lakukan filter `vintage` ketat di sisi client sebelum plotting.
2. **Belum ada header CORS di `scripts/gold_api.py`:**
   - Hasil uji live mengonfirmasi `Access-Control-Allow-Origin: None`.
   - **Solusi:** saat development lokal, gunakan proxy dev server (mis. Vite `server.proxy`) agar browser tidak terkena blokir CORS; saat migrasi ke Azure Functions, pastikan CORS domain frontend diaktifkan.
3. **Batas paginasi API (`default=500`, `max=5000`) vs ukuran `gold_supply_project_latest` (34.470 baris):**
   - Query `/supply?state_year=2026` sendiri menghasilkan 16.777 baris, melampaui batas maksimum 5.000 baris per respons.
   - **Solusi:** konsumsi `/supply` wajib memakai filter spesifik (`province_code`, `regency_code`, `tipe_rumah`, `pengembang`), dan untuk visualisasi ringkasan makro nasional/provinsi perlu diputuskan di Tahap 4/5 apakah dibuatkan agregat ringkas (atau endpoint agregasi supply di layer API/Azure Functions).
4. **Perbedaan dokumen desain lama vs tabel aktual di repo:**
   - `docs/gold_dashboard_mapping.md` (status *DESIGN ONLY*) menyebut tabel `gold_supply_province_monthly`, `gold_supply_province_latest`, `gold_supply_regency_latest`, `gold_supply_developer_latest`, dan `gold_supply_project_event`.
   - Faktanya (sesuai `docs/anggota_2_data_handoff.md` §9), tabel supply yang tersedia saat ini hanyalah **`gold_supply_project_latest`**. Dashboard Anggota 2 akan menghitung ringkasan proyek per provinsi/kabupaten/pengembang langsung dari `gold_supply_project_latest` tanpa membuat klaim deret waktu bulanan stok.
5. **Ketidaksinkronan minor angka di dokumentasi handoff:**
   - `gold_geography_exceptions` berisi **13 baris** aktual (sesuai `README.md` & kamus data), bukan 14 baris seperti tertulis di `docs/anggota_2_data_handoff.md` §2.
   - Jumlah provinsi resmi di `dim_geo` adalah **38 provinsi** (+ 1 baris `national` Indonesia = 39 baris gabungan di beberapa tabel BPS).

---

## 5. Kesimpulan Tahap 1

Lingkungan kerja lokal, 10 tabel Gold Parquet, dan 14 rute API lokal dinyatakan **siap pakai (100% terverifikasi)** untuk lanjut ke Tahap 2 (Eksplorasi & Analisis Data).
