# Indonesia Housing Market Intelligence (IHMI) — Branch Integrasi Dashboard & ML

**Branch:** `feat/integration-dashboard-ml`  
**Status:** Integrasi Lokal 3 Layanan **Terverifikasi (`ALL PASS`)** · Deployment Azure Cloud **Belum Aktif (Ditunda ke `main`)**

Branch ini menggabungkan seluruh pekerjaan **Anggota 1 (Data Layer Gold)**, **Anggota 2 (Analisis Data & Frontend Dashboard)**, dan **Anggota 3 (Pipeline ML & IHPR Prediction API)** menjadi satu platform lokal yang berjalan end-to-end secara bersamaan.

---

## 1. Apa yang Dilakukan di Branch Ini

1. **Penggabungan Branch Tanpa Konflik:**
   - Membuat branch `feat/integration-dashboard-ml` dari `feat/anggota-2-data-analyst-frontend`.
   - Melakukan `git merge feat/anggota-3-ml-prediction-api` (63 file ML pipeline, 3 model champion `.joblib`, FastAPI `prediction_api/`, adapter `azure_prediction_api/`, dan unit tests) dengan **0 merge conflict**.
2. **Penyelarasan Integrasi 3 Layanan (Anggota 1 + Anggota 2 + Anggota 3):**
   - **Layanan 1 — Gold Data API (`scripts/gold_api.py`, port `8080`):** menyajikan 10 tabel Gold Parquet (Bank Indonesia SHPR, BPS StatPer/Kondisi/Sosioekonomi, BP Tapera SUP-001).
   - **Layanan 2 — IHPR Prediction API (`prediction_api/app.py`, port `8081`):** menyajikan prediksi indeks IHPR multi-horizon (`h=1, 2, 4`), metadata evaluasi champion vs Naive Persistence, serta status monitoring drift & retraining.
   - **Layanan 3 — Frontend Dashboard (`frontend/`, port `5173`):** React + TypeScript + Vite + Tailwind CSS + Recharts dengan dual proxy Vite (`/api-gold → :8080` dan `/api-predict → :8081`) sehingga berjalan mulus tanpa error CORS.
3. **Verifikasi Otomatis End-to-End 3 Layanan:**
   - Menulis dan menjalankan skrip [analysis/verify_full_integration_3services.py](analysis/verify_full_integration_3services.py) untuk menguji ketiga layanan secara simultan melalui proxy browser, memeriksa konsistensi lintas-API (Gold vs ML), serta menguji *edge case* (`Samarinda` & `Palembang`).
4. **Pendokumentasian Lengkap:**
   - Seluruh laporan tahap 1–5 Anggota 2 dan laporan integrasi 3 layanan terdokumentasi di [docs/anggota_2/](docs/anggota_2/).

> **Catatan Status Cloud Azure:**  
> Integrasi di branch ini berjalan **100% secara lokal** (Gold API lokal `:8080` + FastAPI Prediction API lokal `:8081` + Frontend Vite `:5173`). Penyambungan ke **Azure Cloud** (Azure Functions + Azure Static Web Apps + CORS produksi) belum diaktifkan di branch ini dan akan disiapkan pada branch `main`.

---

## 2. Cara Menjalankan (Run Guide Lengkap)

### Prasyarat
- **Python 3.10+** (terverifikasi `Python 3.13.13` via Anaconda)
- **Node.js 20+** & **npm** (terverifikasi `Node v22.20.0`, `npm 10.9.3`)

### Langkah 1 — Install Dependensi (Cukup Sekali)
```powershell
# Dependensi Gold API & Analisis Data (Anggota 1 & 2)
pip install -r requirements.txt

# Dependensi IHPR Prediction API (Anggota 3)
pip install -r requirements-api.txt

# Dependensi Frontend Dashboard (Anggota 2)
cd frontend
npm install
cd ..
```

### Langkah 2 — Jalankan 3 Layanan Secara Bersamaan (3 Terminal Terpisah)

**Terminal 1 — Gold Data API (Anggota 1 · Port `8080`):**
```powershell
python scripts/gold_api.py --serve --port 8080
```

**Terminal 2 — IHPR Prediction API (Anggota 3 · Port `8081`):**
```powershell
python -m prediction_api.app --host 127.0.0.1 --port 8081
```

**Terminal 3 — Frontend Dashboard (Anggota 2 · Port `5173`):**
```powershell
cd frontend
npm run dev
```

### Langkah 3 — Akses di Browser
- **Dashboard Utama:** `http://localhost:5173/`
- **Swagger UI Prediction API (opsional):** `http://127.0.0.1:8081/docs`
- **Health Gold API (opsional):** `http://127.0.0.1:8080/health`

Pastikan di pojok kanan atas dashboard muncul dua indikator hijau: **`Gold API: Live`** dan **`ML API: Live`**.

### Langkah 4 — Menjalankan Uji Otomatis (Opsional)
```powershell
# Uji 14 rute Gold API
python scripts/gold_api.py --selftest

# Uji integrasi live 3 layanan sekaligus (otomatis start, uji, lalu stop)
python analysis/verify_full_integration_3services.py

# Build produksi frontend (TypeScript strict + Vite)
cd frontend
npm run build
```

---

## 3. Hasil Integrasi & Verifikasi

### 3.1 Hasil Uji Live 3 Layanan (`analysis/verify_full_integration_3services.py`) — **ALL PASS**

| Pengujian | Endpoint (via Vite Proxy `:5173`) | Hasil Terverifikasi |
|---|---|---|
| Health Gold API | `GET /api-gold/health` | **PASS** — `gold-api-local`, 10 tabel Gold aktif |
| Health Prediction API | `GET /api-predict/health` | **PASS** — `ihpr-prediction-api`, `h1/h2/h4` loaded, 17 kota BI valid |
| Prediksi Bandung (`3273`, `TOTAL`) | `POST /api-predict/forecast/predict` | **PASS** — `h=1 (2026Q4): 111,5097` (`Ridge_a1`), `h=2 (2027Q1): 111,7250` (`Ridge_a10`), `h=4 (2027Q3): 112,1463` (`Ridge_a10`) |
| Konsistensi Gold vs ML | `/api-gold/price-index` vs `/api-predict/forecast/predict` | **PASS** — Bandung `2026Q3 TOTAL = 111,28` identik dengan `baseline_naive_index = 111,28` |
| Edge Case Samarinda (`6472`) | `POST /api-predict/forecast/predict` (`h=4`) | **PASS** — `2027Q3 = 110,9810`, `origin=2026Q3`, `stale=False` *(16 baris anomali rebase dikecualikan saat training)* |
| Edge Case Palembang (`1671`) | `POST /api-predict/forecast/predict` (`h=1`) | **PASS** — `2026Q3 = 108,9705`, `origin=2026Q2`, **`stale=True`** *(memicu banner Stale Origin di UI karena `2026Q3` carried_forward)* |
| Evaluasi Model Champion | `GET /api-predict/forecast/model-info` | **PASS** — `h=1` unggul RMSE vs Naive (`0,7810` vs `0,7877`); `h=2` & `h=4` unggul MAE, RMSE, dan MAPE |
| Monitoring Drift Aktual | `GET /api-predict/forecast/monitoring` | **PASS** — `feature_drift = drift_detected`, `performance_monitoring = warning`, `retraining = keep_champion_no_new_vintage` |

### 3.2 Fitur Dashboard yang Sudah Aktif (`http://localhost:5173/`)
1. **Ringkasan Publik:** 4 KPI makro (Indeks Nasional `111,02`, Backlog 1 `12,39%`, Backlog 2 `24,03%`, Proyek Tapera `34.470`), grafik Indeks Nasional (`2018=100`) dengan filter `vintage` & `building_type`, dan Top 8 kota.
2. **Harga & Tren Regional (17 Kota BI):** grafik komposit Indeks + Pertumbuhan (`YoY`/`QoQ`), penandaan **⚠ Anomali Samarinda** & **`carried_forward`**, perbandingan 5 metrik (tanpa rata-rata indeks), dan scorecard momentum kota.
3. **Kebijakan & Kondisi Hunian (BPS):** Matriks 4 Kuadran 38 Provinsi (`Backlog 1` vs `Backlog 2` tanpa penjumlahan), toggle `%` vs `Ribu RT`, scatter Pengeluaran `2026` vs Backlog/Hunian Layak, panel Kepemilikan/Sewa `2023` terpisah, dan pencarian 514 kab/kota (menampilkan `NULL` secara jujur).
4. **Supply Tapera:** banner *Bukan Stok* (`is_stock_snapshot=False`), stacked bar Top 15 provinsi Segar vs Stale (38/38 provinsi akurat termasuk mitigasi Kep. Riau `461` proyek), distribusi `state_year`, asosiasi/pengembang, serta drilldown proyek live `/supply`.
5. **Prediksi Harga (Live ML Anggota 3):** proyeksi multi-horizon `h=1, 2, 4` untuk 17 kota × 4 tipe bangunan, perbandingan grafik **Aktual BI vs Champion Ridge vs Baseline Naive**, peringatan `is_stale_origin` & Samarinda, tabel evaluasi champion, serta panel Monitoring Drift & Retraining.
6. **Audit Governance & Provenance:** modal audit 124 PASS / 4 WARNING, status 10 tabel Gold, 13 kelompok `gold_geography_exceptions`, pagar 6 KPI terlarang, serta atribusi resmi Bank Indonesia, BPS, dan BP Tapera.

---

## 4. Referensi Dokumentasi Lengkap

| Dokumen | Isi |
|---|---|
| [docs/anggota_2/laporan_integrasi_dashboard_ml.md](docs/anggota_2/laporan_integrasi_dashboard_ml.md) | Laporan detail hasil uji integrasi 3 layanan |
| [docs/anggota_2/README.md](docs/anggota_2/README.md) | Indeks laporan Tahap 1 s.d. Tahap 5 Anggota 2 |
| [docs/anggota_2/kontrak_api_prediksi_anggota_3.md](docs/anggota_2/kontrak_api_prediksi_anggota_3.md) | Kontrak final API Prediksi Anggota 2 ↔ Anggota 3 |
| [azure_prediction_api/README.md](azure_prediction_api/README.md) | Dokumentasi IHPR Prediction API & kesiapan Azure Functions Anggota 3 |
| [docs/anggota_2_data_handoff.md](docs/anggota_2_data_handoff.md) | Kontrak akses & aturan penggunaan 10 tabel Gold (Anggota 1) |
| [docs/anggota_3_ml_handoff.md](docs/anggota_3_ml_handoff.md) | Kontrak data & batasan modeling ML (Anggota 1 → Anggota 3) |
