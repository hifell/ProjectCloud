# IHPR Prediction API — Dokumentasi & Kesiapan Azure Functions

> **Status saat ini:** Siap secara lokal dan terkemas untuk Azure Functions Python v2. **Belum dideploy ke Azure cloud.**

---

## 1. Tujuan Layanan Prediksi

Menyediakan REST API *read-only* untuk menyajikan hasil forecasting **Indeks Harga Properti Residensial (IHPR, basis `2018=100`)** pada 17 kota cakupan Bank Indonesia dan 4 tipe bangunan (`BESAR`, `KECIL`, `MENENGAH`, `TOTAL`), lengkap dengan metadata model champion, perbandingan baseline *Naive Persistence*, serta status pemantauan drift dan tata kelola data.

## 2. Arsitektur API & Isolasi Azure Functions

- **Inti FastAPI (`prediction_api/`):**
  - `config.py`: konfigurasi environment variable (`IHPR_MODELS_DIR`, `IHPR_ML_DATA_DIR`, `IHPR_LOG_LEVEL`) dan kontrak tepat 8 fitur training.
  - `schemas.py`: validasi input/output Pydantic v2.
  - `model_loader.py`: loader *read-only* dengan cache terisolasi per `(resolved_model_path, horizon)` agar model `h=1`, `h=2`, dan `h=4` tidak tertukar.
  - `service.py`: pemilihan observasi bersih terakhir per `(geography_code, building_type)`, kalkulasi `forecast_period` berbasis kalender kuartalan, serta pemisahan tegas observasi aktual dan simulasi pada monitoring.
  - `app.py`: aplikasi ASGI FastAPI dan server lokal `uvicorn`.
- **Adapter Azure Functions Terisolasi (`azure_prediction_api/`):**
  - `function_app.py`: membungkus `prediction_api` melalui `func.AsgiFunctionApp(app=fastapi_app, http_auth_level=func.AuthLevel.ANONYMOUS)` tanpa menduplikasi logika bisnis.
  - `host.json`: menyetel `"routePrefix": ""` sehingga keempat path endpoint tetap identik tanpa prefiks `/api/`.
  - `requirements.txt`: khusus runtime Azure (`azure-functions==1.24.0` + dependency runtime yang dipin sesuai model; terpisah dari `requirements.txt` root dan bebas paket pengujian).
  - `stage_bundle.py`: menyusun folder bundle mandiri (`build/azure_prediction_api/`) tanpa mengubah artefak sumber.

## 3. Cara Menjalankan Secara Lokal

### A. Server FastAPI Lokal (`uvicorn`)

```bash
pip install -r requirements-api.txt
python -m prediction_api.app --host 127.0.0.1 --port 8081
```

*(Port `8081` digunakan agar tidak bentrok dengan `scripts/gold_api.py` di port `8080`.)*

### B. Azure Functions Local Runtime (`func start` — butuh Azure Functions Core Tools v4)

1. Pastikan **Azure Functions Core Tools v4** dan Python `3.13` terpasang.
2. Siapkan virtual environment khusus di folder `azure_prediction_api/` dan pasang `azure_prediction_api/requirements.txt`.
3. Salin `local.settings.json.example` menjadi `local.settings.json` *(jangan commit `local.settings.json`)*.
4. Jalankan host lokal dari dalam folder `azure_prediction_api/`:

```bash
cd azure_prediction_api
func start --port 7071
```

## 4. Daftar Endpoint

| Method | Path | Fungsi |
|---|---|---|
| `GET` | `/health` | Memeriksa keterbacaan dataset fitur dan validitas loading seluruh 3 model champion (`h1`, `h2`, `h4`) |
| `POST` | `/forecast/predict` | Menghasilkan prediksi indeks IHPR untuk kombinasi `(geography_code, building_type, horizon)` |
| `GET` | `/forecast/model-info` | Menyajikan metadata model champion, metrik CV training, evaluasi final test, dan perbandingan Naive |
| `GET` | `/forecast/monitoring` | Menyajikan status feature drift, performance monitoring, vintage Gold, dan rekomendasi retraining |

## 5. Contoh Request dan Response

### `POST /forecast/predict`

Request:
```json
{
  "geography_code": "3273",
  "building_type": "TOTAL",
  "horizon": 1
}
```

Response (`200 OK`):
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
  "disclaimer": "Output ini adalah prediksi Indeks Harga Properti Residensial (IHPR, basis 2018=100), bukan nominal harga rumah dalam Rupiah. Status tabel pertumbuhan Gold: provisional_pending_D4. Catatan evaluasi: pada horizon h=1, model Ridge_a1 belum mengalahkan Naive Persistence pada MAE/MAPE (unggul tipis pada RMSE), sedangkan pada h=2 dan h=4 model mengungguli Naive Persistence."
}
```

## 6. Validasi Input, Cara Pemuatan Model, & Pemilihan Fitur Terbaru

- **Validasi input:**
  - `horizon` hanya menerima `1`, `2`, atau `4` (`422` jika lain).
  - `geography_code` divalidasi terhadap 17 kode kota BI yang tersedia (`422` jika tidak dikenali).
  - `building_type` divalidasi terhadap `BESAR`, `KECIL`, `MENENGAH`, `TOTAL` (`422` jika tidak dikenali).
  - Fitur inti (`index_value`, `bi_qoq_pct`, `bi_yoy_pct`, `quarter_sin`, `quarter_cos`) wajib tersedia & finite (`422` jika hilang).
  - Model hilang atau korup mengembalikan HTTP `503`.
- **Pemuatan model:** `ChampionModelStore` memuat `model_h1.joblib`, `model_h2.joblib`, dan `model_h4.joblib` dalam mode *read-only*, memvalidasi kecocokan 8 kolom preprocessor tertanam (`ColumnTransformer` + `SimpleImputer` + `StandardScaler` + `OneHotEncoder`), dan melakukan cache per `(resolved_model_path, horizon)`. Tidak ada `fit()` atau training ulang saat inference.
- **Pemilihan fitur terbaru:** Mengambil observasi bersih terakhir (`qc_flag == "ok"`) untuk kombinasi `(geography_code, building_type)` berdasarkan `q_idx`. Seri yang observasi bersih terakhirnya berada sebelum `2026Q3` (`16` dari `68` seri) ditandai `is_stale_origin: true`, dan `forecast_period` dihitung dari `source_period + horizon` pada kalender kuartal.

## 7. Penjelasan Horizon, Satuan Output, Keterbatasan, & Status `provisional_pending_D4`

- **Horizon `1`, `2`, dan `4`:** Prediksi masing-masing 1 kuartal, 2 kuartal, dan 4 kuartal ke depan menggunakan model panel global `Ridge` terpisah (`Ridge_a1` untuk `h=1`; `Ridge_a10` untuk `h=2` dan `h=4`).
- **Satuan Output:** Seluruh angka prediksi adalah **Indeks IHPR basis `2018=100`**, **bukan** harga properti nominal dalam Rupiah.
- **Keterbatasan Model:**
  - Pada `h=1`, `Ridge_a1` belum mengungguli *Naive Persistence* pada MAE (`0.4966` vs `0.4652`) dan MAPE, hanya unggul tipis pada RMSE (`0.7810` vs `0.7877`). Model menunjukkan keunggulan konsisten atas *Naive Persistence* pada `h=2` dan `h=4`.
  - Fitur `rolling_mean_bi_qoq_4q` pada `5` seri memiliki nilai `NaN` yang ditangani oleh imputer median bawaan pipeline (`has_imputed_rolling_feature: true`).
  - Pada monitoring aktual `2026Q3`, terdeteksi *feature drift* (`index_value` naik dan `bi_yoy_pct` melambat) serta status `warning` pada `h=4` terhadap baseline CV.
- **Status `provisional_pending_D4`:** Fitur pertumbuhan `bi_qoq_pct` dan `bi_yoy_pct` berasal dari `gold_price_growth` yang masih menunggu tanda tangan keputusan `D4` terkait anomali rebase Samarinda.

## 8. Cara Menjalankan Pengujian

```bash
python -m unittest discover -s tests -v
```

## 9. Langkah Deployment Azure yang Belum Dilakukan (Manual)

> **Peringatan Keamanan:** `function_app.py` menggunakan `AuthLevel.ANONYMOUS` untuk kemudahan integrasi awal/lokal. **Jangan** menganggapnya aman untuk produksi publik tanpa mengaktifkan **Azure API Management**, **EasyAuth (Entra ID)**, atau mengganti level autentikasi ke `AuthLevel.FUNCTION` / kunci akses.

1. Buat **staging bundle mandiri** (tanpa menyentuh file sumber):
   ```bash
   python -m azure_prediction_api.stage_bundle --output-dir build/azure_prediction_api
   ```
2. Di portal/CLI Azure, buat **Azure Function App** dengan:
   - OS: **Linux**
   - Runtime stack: **Python 3.13** *(disesuaikan dengan environment serialisasi model `scikit-learn==1.9.1` & `numpy==2.4.4`)*
   - Hosting Plan: **Flex Consumption** atau **Premium** *(Python 3.13 tidak tersedia pada classic Linux Consumption)*
3. Atur **Application Settings** pada Function App (tanpa menyimpan secret di Git):
   - `IHPR_MODELS_DIR=./models/ihpr`
   - `IHPR_ML_DATA_DIR=./data/ml`
   - `IHPR_LOG_LEVEL=INFO`
4. Deploy isi folder `build/azure_prediction_api` menggunakan remote build:
   ```bash
   cd build/azure_prediction_api
   func azure functionapp publish <NAMA_FUNCTION_APP_ANDA> --build remote
   ```
5. Ubah `http_auth_level` atau pasang Azure API Management / Autentikasi sebelum dibuka ke publik.
