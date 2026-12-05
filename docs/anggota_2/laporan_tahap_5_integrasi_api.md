# Laporan Tahap 5 — Integrasi API Data & API Prediksi Azure Functions

- **Peran:** Anggota 2 — Data Analyst & Frontend Developer
- **Tanggal:** 2026-12-01
- **Status:** Selesai
- **Artefak Integrasi:**
  - [frontend/vite.config.ts](../../frontend/vite.config.ts) (dual proxy `/api-gold` + `/api-predict`)
  - [frontend/src/services/api.ts](../../frontend/src/services/api.ts) (API client terpadu Gold + Prediction API Anggota 3)
  - [frontend/src/pages/PredictPage.tsx](../../frontend/src/pages/PredictPage.tsx) (UI multi-horizon, evaluasi champion vs Naive, & panel monitoring drift)
  - [frontend/public/staticwebapp.config.json](../../frontend/public/staticwebapp.config.json) (konfigurasi Azure Static Web Apps)
  - [analysis/verify_stage5_integration.py](../../analysis/verify_stage5_integration.py) (uji integrasi end-to-end otomatis)
  - [kontrak_api_prediksi_anggota_3.md](kontrak_api_prediksi_anggota_3.md) (kontrak final tersinkronisasi)

---

## 1. Tujuan Tahap 5

Menyelesaikan integrasi penuh dashboard frontend dengan:
1. **API Data Gold (Anggota 1):** `scripts/gold_api.py` (lokal port `8080`, portabel 1:1 ke Azure Functions).
2. **API Prediksi IHPR (Anggota 3):** menyelaraskan 100% skema TypeScript, endpoint HTTP, dan komponen UI dengan implementasi nyata di branch `feat/anggota-3-ml-prediction-api` (`prediction_api/` & `azure_prediction_api/`).
3. **Kesiapan Deployment Azure:** menyusun konfigurasi Azure Static Web Apps (`staticwebapp.config.json`), pemisahan environment variable (`VITE_DATA_API_URL`, `VITE_PREDICT_API_URL`), serta panduan CORS Azure Functions.

---

## 2. Apa yang Dikerjakan

### 2.1 Penyelarasan 100% dengan Kontrak Nyata Anggota 3 (`feat/anggota-3-ml-prediction-api`)
Berdasarkan inspeksi langsung `prediction_api/app.py`, `prediction_api/schemas.py`, `prediction_api/service.py`, `azure_prediction_api/host.json`, dan `models/ihpr/registry.json`, dilakukan penyelarasan menyeluruh pada frontend:
- **Dual Proxy di [frontend/vite.config.ts](../../frontend/vite.config.ts):**
  - `/api-gold` → `http://127.0.0.1:8080` (`scripts/gold_api.py`)
  - `/api-predict` → `http://127.0.0.1:8081` (`python -m prediction_api.app --port 8081`)
- **Pembaruan Skema & API Client ([housing.ts](../../frontend/src/types/housing.ts), [api.ts](../../frontend/src/services/api.ts)):**
  - `checkPredictApiHealth()` → memanggil `GET /health` pada API prediksi.
  - `fetchMultiHorizonForecast()` → memanggil `POST /forecast/predict` secara paralel untuk `horizon: 1, 2, 4` dengan body `{ geography_code, building_type, horizon }`, sekaligus mengambil `GET /forecast/model-info` dan `GET /forecast/monitoring`.
  - Fallback *Contract Preview* kini menggunakan metrik nyata dari `models/ihpr/registry.json` (`Ridge_a1` untuk `h=1`, `Ridge_a10` untuk `h=2` & `h=4`) agar tampilan konsisten baik saat server ML aktif maupun offline.
- **Pembaruan UI [PredictPage.tsx](../../frontend/src/pages/PredictPage.tsx) & [App.tsx](../../frontend/src/App.tsx):**
  - Topbar menampilkan 2 status koneksi independen: **`Gold API: Live` / `Gold Snapshot`** dan **`ML API: Live` / `ML: Contract Preview`**.
  - Grafik proyeksi membandingkan 3 garis: **Aktual BI**, **Forecast Model Champion (Ridge)**, dan **Baseline Naive Persistence**.
  - Menampilkan tabel output multi-horizon (`h=1, 2, 4`), banner otomatis `is_stale_origin` & anomali Samarinda, disclaimer resmi API, tabel evaluasi champion vs Naive (`GET /forecast/model-info`), serta panel **Pemantauan Drift & Rekomendasi Retraining (`GET /forecast/monitoring`)**.

### 2.2 Konfigurasi Siap Deploy Azure Static Web Apps
- Menambahkan [frontend/public/staticwebapp.config.json](../../frontend/public/staticwebapp.config.json) dengan aturan *SPA navigation fallback* (`/index.html`, mengecualikan `/assets/*` dan `/data/*`) serta header keamanan standar (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`).
- Memperbarui [frontend/.env.example](../../frontend/.env.example) untuk mendukung perpindahan tanpa ubah kode antara lokal (`/api-gold`, `/api-predict`) dan Azure Functions cloud.

### 2.3 Pengujian Integrasi End-to-End & Build Produksi
- Menulis dan menjalankan skrip pengujian otomatis [analysis/verify_stage5_integration.py](../../analysis/verify_stage5_integration.py) yang menyalakan `scripts/gold_api.py --port 8080` dan Vite dev server (`:5173`) bersamaan lalu memverifikasi seluruh jalur proxy & konsistensi angka.

---

## 3. Hasil Pengujian & Verifikasi

### 3.1 Uji Integrasi End-to-End (`analysis/verify_stage5_integration.py`) — **7/7 PASS**

| # | Skenario Uji | Hasil |
|---|---|---|
| 1 | `GET http://127.0.0.1:5173/` (HTML SPA Frontend) | **PASS** (HTTP 200, title IHMI tervalidasi) |
| 2 | `GET /data/dashboard_aggregates.json` | **PASS** (38/38 provinsi supply terverifikasi) |
| 3 | `GET /api-gold/health` melalui Vite Proxy | **PASS** (`gold-api-local`, 10 tabel aktif) |
| 4 | Konsistensi angka Live API vs EDA/Tahap 3 (`BANDUNG 2026Q3 TOTAL`) | **PASS** (`111,28` identik 100%) |
| 5 | Deteksi anomali `SAMARINDA` via `/api-gold/price-growth` | **PASS** (`2023Q2` `anomaly_rebase_2002_2018` terbaca) |
| 6 | Live drilldown `/api-gold/supply?province_code=32&limit=5` | **PASS** (`count=5005`, Jawa Barat) |
| 7 | Mitigasi live Kep. Riau (`province_code=14` → filter `regency_code` `21xx`) | **PASS** (`461` proyek, cocok 100% dengan `dim_geo`) |

### 3.2 Verifikasi Build Produksi (`npm run build`)
- `tsc -b && vite build`: **PASS (exit code 0, 0 error TypeScript)** dalam `10,59s`.
- Output `frontend/dist/` terpisah rapi (`index.js` `95,06 kB` / `22,89 kB` gzip + vendor chunk `charts` & `icons` + `staticwebapp.config.json`).

---

## 4. Panduan Menjalankan Integrasi Penuh (Setelah Merge Branch Anggota 2 + Anggota 3)

Setelah branch ini di-commit dan digabungkan dengan `feat/anggota-3-ml-prediction-api` pada branch integrasi, jalankan **3 layanan bersamaan**:

```powershell
# Terminal 1 — Gold Data API (Anggota 1) di port 8080
& "D:\anaconda3\python.exe" scripts\gold_api.py --serve --port 8080

# Terminal 2 — IHPR Prediction API (Anggota 3) di port 8081
# (pastikan dependency FastAPI/uvicorn/scikit-learn dari requirements-api.txt sudah terpasang)
& "D:\anaconda3\python.exe" -m prediction_api.app --host 127.0.0.1 --port 8081

# Terminal 3 — Frontend Dashboard (Anggota 2) di port 5173
cd frontend
npm run dev
```

Buka `http://localhost:5173`:
- Topbar akan otomatis menampilkan **`Gold API: Live`** (hijau) dan **`ML API: Live`** (hijau).
- Tab **Prediksi Harga** akan memanggil model champion asli (`model_h1.joblib`, `model_h2.joblib`, `model_h4.joblib`) beserta metrik evaluasi dan laporan monitoring drift aktual.

---

## 5. Checklist Deployment Azure (Koordinasi Tim)

Rencana awal (1 Desember 2026) adalah tiga layanan terpisah: dashboard di Azure Static Web Apps,
Gold API dan Prediction API di dua Azure Functions berbeda, dengan CORS diaktifkan untuk origin
Static Web Apps.

| Layanan | Platform Azure | Konfigurasi Wajib |
|---|---|---|
| Frontend Dashboard (Anggota 2) | **Azure Static Web Apps** | App location: `frontend`, Output location: `dist`; set build env `VITE_DATA_API_URL` & `VITE_PREDICT_API_URL` |
| Data API Gold (Anggota 1) | **Azure Functions (Python)** | Aktifkan **CORS** untuk domain Azure Static Web Apps |
| Prediction API IHPR (Anggota 3) | **Azure Functions Python v2** (`azure_prediction_api/`, `routePrefix: ""`) | Aktifkan **CORS** untuk domain Azure Static Web Apps (karena `prediction_api/app.py` belum menyertakan `CORSMiddleware`) |

**Koreksi 5 Desember 2026.** Rencana di atas tidak dijalankan apa adanya. Policy subscription
tidak mengizinkan region Azure Static Web Apps, jadi dashboard tidak bisa berdiri sendiri.
Dashboard, Gold API, dan Prediction API kini dilayani satu Azure Functions
(https://func-ihmi.azurewebsites.net/) dari satu origin, sehingga CORS tidak diperlukan sama
sekali. Endpoint prediksi tersedia di `/api-predict/*`, endpoint Gold di `/api-gold/*`.

---

## 6. Rekap Akhir Seluruh Tanggung Jawab Anggota 2

- [x] **Tahap 1:** Verifikasi environment, 10 tabel Gold Parquet, & uji 14 rute `gold_api.py`.
- [x] **Tahap 2:** Eksplorasi & analisis data menyeluruh (`analysis/eda_gold_layer.py`, uji anti-fanout 6/6 PASS).
- [x] **Tahap 3:** Spesifikasi 25 indikator/KPI (3 pilar), klasifikasi momentum 17 kota, 4 kuadran kebijakan 38 provinsi, & deteksi temuan QA `province_code` Kep. Riau.
- [x] **Tahap 4:** Website dashboard interaktif 5 modul + modal Audit Governance (`frontend/`).
- [x] **Tahap 5:** Integrasi live Gold API (7/7 PASS), penyelarasan 100% kontrak nyata Prediction API Anggota 3, dan kesiapan deploy Azure Static Web Apps.
