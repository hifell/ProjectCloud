# Kontrak Integrasi API Prediksi (Anggota 2 ↔ Anggota 3 — Tersinkronisasi)

- **Disusun oleh:** Anggota 2 (Frontend Developer & Data Analyst)
- **Disinkronkan dengan:** Branch `feat/anggota-3-ml-prediction-api` (commit `c81be58` — `prediction_api/app.py`, `prediction_api/schemas.py`, `prediction_api/service.py`, `azure_prediction_api/host.json`)
- **Status:** **Final — 100% Sinkron dengan Implementasi Anggota 3**

---

## 1. Base URL & Routing

Adapter Azure Functions milik Anggota 3 (`azure_prediction_api/host.json`) menyetel `"routePrefix": ""`, sehingga keempat path endpoint **identik** pada FastAPI lokal, Azure Functions lokal (`func start`), maupun Azure Functions cloud:

| Lingkungan | Nilai `VITE_PREDICT_API_URL` | Target Layanan |
|---|---|---|
| Dev lokal (Vite proxy, bebas CORS) | `/api-predict` | `http://127.0.0.1:8081` (`python -m prediction_api.app --port 8081`) |
| Azure Functions lokal | `http://127.0.0.1:7071` | `cd azure_prediction_api && func start --port 7071` |
| Azure Functions cloud | `https://<ihpr-predict-func>.azurewebsites.net` | Azure Functions Python v2 (`AsgiFunctionApp`) |

---

## 2. Daftar 4 Endpoint Terintegrasi di Frontend (`frontend/src/services/api.ts`)

| Method | Path | Pemakaian di Frontend |
|---|---|---|
| `GET` | `/health` | Dipanggil oleh `checkPredictApiHealth()` di `App.tsx` untuk status badge `ML API: Live` vs `ML: Contract Preview` |
| `POST` | `/forecast/predict` | Dipanggil paralel untuk `horizon: 1`, `2`, `4` oleh `fetchMultiHorizonForecast()` di `PredictPage.tsx` |
| `GET` | `/forecast/model-info` | Menampilkan tabel evaluasi champion (`Ridge_a1` h=1, `Ridge_a10` h=2/4) vs *Naive Persistence* & `evaluation_notes` |
| `GET` | `/forecast/monitoring` | Menampilkan panel `actual_observations` (Feature Drift, Performance Monitoring, Retraining Recommendation) terpisah dari simulasi |

---

## 3. Skema Request & Response Utama

### `POST /forecast/predict`

Request JSON:
```json
{
  "geography_code": "3273",
  "building_type": "TOTAL",
  "horizon": 1
}
```
- `geography_code`: kode resmi BPS salah satu dari 17 kota cakupan BI (mis. `"3273"` = Kota Bandung).
- `building_type`: `"TOTAL"`, `"KECIL"`, `"MENENGAH"`, atau `"BESAR"`.
- `horizon`: `1`, `2`, atau `4` (triwulan).

Response (`200 OK`, `PredictResponse`):
```json
{
  "geography_code": "3273",
  "geography_name": "Kota Bandung",
  "area": "BANDUNG",
  "building_type": "TOTAL",
  "horizon": 1,
  "forecast_index": 111.5097,
  "index_base": "2018=100",
  "unit": "IHPR index points (base 2018=100, not IDR)",
  "forecast_period": "2026Q4",
  "source_period": "2026Q3",
  "latest_dataset_period": "2026Q3",
  "is_stale_origin": false,
  "has_imputed_rolling_feature": false,
  "vintage": "2026Q3",
  "model_version": "h1__exp2_compact_broad__direct_level__Ridge_a1",
  "model_name": "Ridge_a1",
  "baseline_naive_index": 111.28,
  "decision_status": "provisional_pending_D4",
  "provenance": "Sumber: Bank Indonesia, Survei Harga Properti Residensial (SHPR), dataset vintage 2026Q3 (observasi seri bersih terakhir: 2026Q3)",
  "disclaimer": "Output ini adalah prediksi Indeks Harga Properti Residensial (IHPR, basis 2018=100), bukan nominal harga rumah dalam Rupiah..."
}
```

---

## 4. Penanganan Kasus Khusus & CORS

1. **`is_stale_origin = true`:** Jika observasi seri bersih terakhir (`qc_flag=ok`) lebih lama dari `latest_dataset_period` (mis. karena baris terbaru `carried_forward`), `PredictPage.tsx` otomatis menampilkan banner peringatan kuning.
2. **Anomali Samarinda (`6472`):** Banner informasi otomatis ditampilkan bahwa 16 baris anomali rebase `2002→2018` dikecualikan dari pelatihan model.
3. **CORS:**
   - Lokal: diselesaikan sepenuhnya oleh Vite proxy `/api-predict → http://127.0.0.1:8081` tanpa perlu memodifikasi kode `prediction_api/app.py`.
   - Cloud Azure: **Koreksi 5 Desember 2026** — dashboard dan API memang akhirnya dilayani satu Azure Functions (https://func-ihmi.azurewebsites.net/), jadi tidak ada origin berbeda dan CORS tidak perlu diaktifkan.
4. **Error Handling (`422` / `503`):** Jika endpoint tidak tersedia, frontend otomatis fallback ke *Contract Preview* tanpa crash dan memberi tanda visual eksplisit.
