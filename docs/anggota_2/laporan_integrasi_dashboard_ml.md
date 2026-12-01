# Laporan Integrasi Penuh — Dashboard Frontend + Gold API + IHPR ML Prediction API

- **Branch:** `feat/integration-dashboard-ml`
- **Gabungan:** `feat/anggota-2-data-analyst-frontend` (Anggota 2) + `feat/anggota-3-ml-prediction-api` (Anggota 3) + Layer Gold (Anggota 1)
- **Tanggal:** 2026-12-01
- **Status:** **ALL PASS (Integrasi Live 3 Layanan Terverifikasi)**
- **Skrip & Bukti Uji:** [analysis/verify_full_integration_3services.py](../../analysis/verify_full_integration_3services.py), [analysis/outputs/integration_3services_report.json](../../analysis/outputs/integration_3services_report.json)

---

## 1. Ringkasan Merge & Kesiapan Integrasi

1. **Merge Tanpa Konflik:** Branch `feat/anggota-3-ml-prediction-api` (63 file: `ml/`, `models/ihpr/`, `data/ml/`, `prediction_api/`, `azure_prediction_api/`, `tests/`) berhasil di-merge ke `feat/integration-dashboard-ml` dengan strategi `ort` dan **0 merge conflict**.
2. **Verifikasi Dependency Lokal:** Seluruh paket runtime di `D:\anaconda3\python.exe` terverifikasi aktif (`fastapi 0.135.3`, `uvicorn 0.42.0`, `pydantic 2.12.4`, `scikit-learn 1.9.0`, `joblib 1.5.3`, `pandas 3.0.3`, `pyarrow 24.0.0`, `numpy 2.4.6`).
   - *Catatan minor:* model champion `.joblib` dilatih pada `scikit-learn 1.9.1`, sedangkan environment lokal memakai `1.9.0` (muncul `InconsistentVersionWarning` non-fatal; prediksi berjalan normal dan konsisten). Untuk produksi Azure, `azure_prediction_api/requirements.txt` sudah mem-pin versi tepat `scikit-learn==1.9.1`.

---

## 2. Arsitektur 3 Layanan Lokal Terintegrasi

```text
Browser (http://localhost:5173)
   │
   ▼
Frontend React + Vite (:5173) ── Anggota 2
   ├── /api-gold/*    ──▶  scripts/gold_api.py (:8080)          ── Anggota 1 (10 tabel Gold Parquet)
   └── /api-predict/* ──▶  python -m prediction_api.app (:8081) ── Anggota 3 (3 model champion h1/h2/h4)
```

---

## 3. Hasil Pengujian Live End-to-End 3 Layanan (`ALL PASS`)

Seluruh pengujian dijalankan langsung melalui Vite dev proxy (`http://127.0.0.1:5173`) persis seperti panggilan browser:

### 3.1 Health Check Kedua API
- `GET /api-gold/health` → `200 OK`, `service: gold-api-local`, 10 tabel Gold aktif.
- `GET /api-predict/health` → `200 OK`, `service: ihpr-prediction-api`, `models_loaded: {h1: true, h2: true, h4: true}`, `valid_cities_count: 17`, `errors: []`.

### 3.2 Hasil Prediksi Live Model Champion (`POST /api-predict/forecast/predict`)

| Kasus Uji | Kota (`geography_code`) | Tipe | Horizon | Origin Bersih | Target | Forecast IHPR (`2018=100`) | Baseline Naive | Champion Model | Status `is_stale_origin` |
|---|---|---|---:|---|---|---:|---:|---|---|
| Utama | **Bandung** (`3273`) | `TOTAL` | `h=1` | `2026Q3` | `2026Q4` | **`111,5097`** | `111,28` | `Ridge_a1` | `False` |
| Utama | **Bandung** (`3273`) | `TOTAL` | `h=2` | `2026Q3` | `2027Q1` | **`111,7250`** | `111,28` | `Ridge_a10` | `False` |
| Utama | **Bandung** (`3273`) | `TOTAL` | `h=4` | `2026Q3` | `2027Q3` | **`112,1463`** | `111,28` | `Ridge_a10` | `False` |
| Edge Case 1 | **Samarinda** (`6472`) | `TOTAL` | `h=4` | `2026Q3` | `2027Q3` | **`110,9810`** | `109,85` | `Ridge_a10` | `False` *(anomali rebase dikecualikan)* |
| Edge Case 2 | **Palembang** (`1671`) | `TOTAL` | `h=1` | **`2026Q2`** | `2026Q3` | **`108,9705`** | `108,62` | `Ridge_a1` | **`True`** *(`2026Q3` carried_forward)* |

- **Verifikasi Konsistensi Lintas-API (Gold vs ML):** nilai `index_value` Bandung `2026Q3 TOTAL` dari Gold API (`/api-gold/price-index`) = **`111,28`** identik 100% dengan `baseline_naive_index` dari ML Prediction API (`/api-predict/forecast/predict`).

### 3.3 Hasil Live `GET /api-predict/forecast/model-info` & `GET /api-predict/forecast/monitoring`
- **Model Info:**
  - `h=1` (`Ridge_a1`): Test MAE `0,4966` vs Naive `0,4652` (unggul RMSE `0,7810` vs `0,7877`).
  - `h=2` (`Ridge_a10`): Test MAE `0,7408` — unggul atas Naive pada MAE, RMSE, dan MAPE.
  - `h=4` (`Ridge_a10`): Test MAE `0,9829` — unggul atas Naive pada MAE, RMSE, dan MAPE.
- **Monitoring Aktual (terpisah dari simulasi terkontrol):**
  - Feature Drift: **`drift_detected`**
  - Performance Monitoring: **`warning`**
  - Rekomendasi Retraining: **`keep_champion_no_new_vintage`**

---

## 4. Cara Menjalankan Demo Live 3 Layanan (Untuk Presentasi / Review)

Buka 3 terminal PowerShell dari root repo (`feat/integration-dashboard-ml`):

```powershell
# Terminal 1 — Gold Data API (Anggota 1)
& "D:\anaconda3\python.exe" scripts\gold_api.py --serve --port 8080

# Terminal 2 — IHPR Prediction API (Anggota 3)
& "D:\anaconda3\python.exe" -m prediction_api.app --host 127.0.0.1 --port 8081

# Terminal 3 — Frontend Dashboard (Anggota 2)
cd frontend
npm run dev
```

Lalu buka **`http://localhost:5173`** di browser:
- Pastikan kedua indikator di pojok kanan atas berwarna hijau: **`Gold API: Live`** dan **`ML API: Live`**.
- Coba pilih **Kota Bandung (`3273`)**, **Kota Samarinda (`6472`)**, dan **Kota Palembang (`1671`)** pada tab **Prediksi Harga** untuk melihat prediksi multi-horizon asli, peringatan `Stale Origin`, evaluasi champion vs Naive, dan status monitoring drift secara live.
