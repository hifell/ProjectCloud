# BAB III & BAB IV — Laporan Implementasi dan Hasil Sistem IHMI (ProjectCloud)

Dokumen ini menyusun **BAB III (Metodologi & Implementasi End-to-End)** dan **BAB IV (Hasil & Pembahasan)** secara berurutan dari persiapan infrastruktur cloud hingga deployment dan hasil terukur di Azure.

---

# BAB III — Metodologi dan Implementasi Sistem

## 3.1 Gambaran Umum Arsitektur End-to-End
Sistem **Indonesia Housing Market Intelligence (IHMI)** dibangun di atas Microsoft Azure pada Resource Group **`rg-projectcloud`** (region utama `francecentral`) menggunakan pola **Medallion Data Lakehouse (Bronze → Silver → Gold)** yang dilengkapi jalur *near real-time streaming*, *Machine Learning & MLflow*, *serverless API & web serving*, *Business Intelligence (Power BI)*, serta *observability & cost control*.

Alur besar sistem terdiri dari 5 tahap berurutan:
1. **Provisioning Cloud & Keamanan (`IAM/RBAC`)**
2. **Data Ingestion (Batch & Streaming)**
3. **Transformasi Lakehouse (`Silver` Delta → `Gold` Parquet → Serverless SQL)**
4. **Machine Learning & MLOps (`Spark ML + MLflow` & `Champion Serving`)**
5. **Deployment Web/API, Visualisasi BI, & Observabilitas**

---

## 3.2 Tahap 1 — Provisioning Infrastruktur Cloud & Keamanan
Seluruh layanan di-provision secara terstruktur di `rg-projectcloud`:
1. **Penyimpanan Data Lake (`stgprojectcloud`):** Azure Data Lake Storage Gen2 (HNS aktif, `TLS 1.2`, `https-only`, `allow-blob-public-access = false`, versioning aktif) dengan 7 container: `bronze`, `processed`, `metadata`, `silver`, `gold`, `audit`, dan `synapse`.
2. **Penyimpanan Standar (`stgfuncsihmi`):** Storage non-HNS untuk kebutuhan Azure Functions dan Azure Machine Learning.
3. **Orkestrasi & Pemrosesan Data:** Azure Data Factory (`adf-projectcloud`) dan Azure Synapse Analytics (`ws-projectcloud` beserta Spark Pool `sparkpc` 3 node Small / 12 vCore dengan *auto-pause* 5 menit).
4. **Keamanan & Governance:**
   * **Key Vault (`kv-projectcloud`):** menyimpan konfigurasi sensitif dan secret.
   * **Managed Identity & Least-Privilege RBAC:** `ws-projectcloud`, `adf-projectcloud`, `asa-ihmi-stream`, dan `aml-projectcloud` menggunakan *System-assigned Managed Identity*. Akses storage pada `ws-projectcloud` dan `adf-projectcloud` dibatasi dengan role `Storage Blob Data Contributor` per container.

> **[SCREENSHOT 1 — Resource Group `rg-projectcloud` & IAM/RBAC]:**  
> Ambil di Azure Portal → Resource Group **`rg-projectcloud` → Overview** (menunjukkan 17 resource aktif) dan tab **Access control (IAM) → Role assignments**.

---

## 3.3 Tahap 2 — Data Ingestion (Batch dan Streaming)

### A. Jalur Batch (`adf-projectcloud` → `PL_EndToEnd`)
Pipeline tunggal **`PL_EndToEnd`** di Azure Data Factory mengorkestrasi pengambilan dan validasi data sumber resmi:
1. **`Download_All_Sources` (`nb_bronze_ingest`):** menjalankan `scripts/download_datasets.py` untuk mengunduh **33 file sumber resmi** (Bank Indonesia SHPR, BPS Susenas/tabel statistik, dan BP Tapera) ke container `bronze`, serta mencatat manifest SHA-256 (`checksums.csv`) di container `metadata`.
2. **`Verify_Checksum` (`nb_bronze_verify`):** memverifikasi integritas seluruh file di `bronze` terhadap `checksums.csv` sebelum data boleh masuk ke tahap transformasi.

### B. Jalur Streaming / Near Real-Time (`Event Hubs` → `Stream Analytics`)
Untuk menangani pembaruan data secara *near real-time*:
1. **Producer (`streaming/producer_events.py`):** mengirim event JSON berisi `event_time`, wilayah, tipe bangunan, estimasi indeks harga, dan unit terjual ke **Azure Event Hubs** (`ehns-ihmi-projectcloud` / `eh-housing-events`).
2. **Azure Stream Analytics (`asa-ihmi-stream`):** membaca stream dengan semantik **event-time** (`TIMESTAMP BY event_time`), kebijakan *late-arrival / out-of-order* 60 detik (`Adjust`), dan agregasi per 1 menit (`TumblingWindow(minute, 1)`), lalu menulis hasilnya ke `stgprojectcloud/bronze/stream_agg/{date}/{time}`.

> **[SCREENSHOT 2 — Pipeline ADF `PL_EndToEnd` & ADLS `stgprojectcloud`]:**  
> 1. Azure Data Factory Studio (`adf-projectcloud`) → **Author → Pipelines → `PL_EndToEnd`** (6 activity tersambung & hijau semua):
>
> ![Bukti Pipeline End-to-End ADF Succeeded](assets/pipeline_endtoend_azure.png)
>
> 2. Azure Portal → **`stgprojectcloud` → Containers** (menunjukkan 7 container: `bronze`, `silver`, `gold`, `metadata`, `processed`, `audit`, `synapse`).

---

## 3.4 Tahap 3 — Transformasi Lakehouse (`Silver` → `Gold` → Serverless SQL)
1. **`Build_Silver` (`nb_silver_build`):** menjalankan `scripts/run_silver_pipeline.py` di `sparkpc` untuk membersihkan, menstandardisasi geografi dan periode, lalu menyimpan **18 tabel Delta Lake** ke container `silver`, CSV turunan ke `processed`, serta laporan validasi ke `audit`.
2. **`Build_Gold` (`nb_gold_build`):** menjalankan `scripts/run_gold_pipeline.py` untuk membentuk **10 tabel Parquet (`snappy`)** di container `gold` dan menjalankan validator kontrak data + SHA-256 fingerprint ke container `audit`.
3. **Delta Lake ACID (`Delta_Merge_TimeTravel` / `nb_delta_merge_timetravel`):** mendemonstrasikan operasi **`MERGE INTO`** (ACID upsert: update baris yang cocok dan insert baris baru) pada tabel Delta `silver/demo_ihmi_supply_delta`, disertai audit `DESCRIBE HISTORY` dan query **Time Travel** (`versionAsOf`).
4. **Schema-on-Read (`sql_serverless_lakehouse`):** pada Synapse Serverless SQL Pool (`Built-in`), dibuat database **`ihmi_gold_db`** dengan `SynapseManagedIdentity`, 2 `EXTERNAL DATA SOURCE` (`ds_gold_adls`, `ds_silver_adls`), **10 External Tables** (membaca 10 file Parquet Gold), serta **4 Views `OPENROWSET(..., FORMAT = 'DELTA')`** (membaca tabel Silver Delta langsung dari ADLS).

---

## 3.5 Tahap 4 — Machine Learning & MLOps
Pemodelan prediksi Indeks Harga Properti Residensial (IHPR) dibagi menjadi dua jalur yang saling melengkapi:
1. **Jalur Lakehouse (`Train_SparkML_MLflow` / `nb_ml_spark_mlflow` + `aml-projectcloud`):**
   * Membangun **Feature Table (Delta)** di `stgprojectcloud/gold/feature_store/ihpr_features` berisi fitur lag (`lag_1_index`, `lag_2_index`, `lag_4_index`), `rolling_mean_4q`, dan `qoq_diff_1`.
   * Melatih model regresi Ridge di **Spark MLlib (`pyspark.ml.regression.LinearRegression`)** dengan *temporal split* (`year < 2025` untuk train, `year >= 2025` untuk test) pada `regParam` `1.0` dan `10.0`.
   * Mencatat parameter, metrik (`MAE`, `RMSE`, `R²`), dan mendaftarkan model terbaik ke **MLflow Model Registry** yang terhubung ke **Azure ML Workspace (`aml-projectcloud`)**.
2. **Jalur Serving & Retraining (`ml/` + `.github/workflows/retraining.yml`):**
   * Model produksi (*Champion*) menggunakan `scikit-learn` Ridge (`Ridge_a1` untuk horizon `h=1`, `Ridge_a10` untuk `h=2` dan `h=4`) agar ringan dijalankan di serverless Python.
   * Evaluasi ulang terjadwal (*walk-forward retraining* mingguan) berjalan di GitHub Actions tanpa auto-promosi; pergantian model Champion wajib melalui Pull Request (*human-in-the-loop*).

---

## 3.6 Tahap 5 — Deployment Web/API, Visualisasi BI, & Observabilitas
1. **Deployment Aplikasi (`func-ihmi`):**
   * Skrip `scripts/deploy_function_app.py` mengemas build produksi **Frontend (`frontend-public/dist`)**, **Gold Data API (`scripts/gold_api.py`)**, **Prediction API (`prediction_api/`)**, 10 tabel Gold Parquet, dan model Champion `.joblib` ke dalam `func_ihmi.zip`, lalu diunggah ke **Azure Functions (`func-ihmi`)** via Kudu `zipdeploy`.
   * Penyatuan dalam 1 origin (`https://func-ihmi.azurewebsites.net/`) menghilangkan kebutuhan konfigurasi CORS dan menghemat App Service Plan (memakai `Consumption Plan Y1`).
2. **Business Intelligence (`Dashboard_PowerBI.pbip`):**
   * Power BI Desktop dihubungkan ke Synapse Serverless SQL (`ws-projectcloud-ondemand.sql.azuresynapse.net`, database `ihmi_gold_db`) untuk menyajikan 2 halaman laporan (*Market Intelligence* dan *Housing Policy & Supply*).
3. **Observabilitas & Kontrol Biaya:**
   * **Log Analytics (`law-projectcloud`):** menerima log & metrik melalui Diagnostic Settings dari `adf-projectcloud`, `ws-projectcloud`, `asa-ihmi-stream`, dan `kv-projectcloud`.
   * **Application Insights & Alert Rules:** memantau error dan latensi pada `func-ihmi`.
   * **Cost Management:** `budget-rg-projectcloud` (\$50/bulan dengan alert 50%, 80%, 100%), *auto-pause* Spark 5 menit, serta penonaktifan trigger harian ADF & job ASA saat tidak demo.

---

# BAB IV — Hasil dan Pembahasan

## 4.1 Hasil Pipeline Data & Kualitas Lakehouse
Pipeline Medallion di `stgprojectcloud` berhasil menghasilkan **18 tabel Delta di `silver`** dan **10 tabel Parquet tervalidasi di `gold`**:

| Nama Tabel Gold | Jumlah Baris | Fungsi Utama |
| :--- | :---: | :--- |
| `dim_geo` | 3.235 | Dimensi wilayah resmi BPS (provinsi & kab/kota). |
| `dim_period` | 117 | Dimensi waktu (triwulan & tahun). |
| `dim_wilayah_successor` | 32 | Pemetaan pemekaran/perubahan nama wilayah. |
| `gold_geography_exceptions` | 13 | Karantina catatan geografi yang belum terpetakan. |
| `gold_price_index` | 2.680 | Indeks Harga Properti Residensial (IHPR, `2018=100`). |
| `gold_price_growth` | 4.864 | Pertumbuhan harga properti (`QoQ` & `YoY`) + flag anomali. |
| `gold_housing_backlog` | 2.212 | Data backlog kepemilikan (`backlog_1`) & kelayakan (`backlog_2`). |
| `gold_housing_condition` | 1.148 | Indikator kualitas hunian layak huni per wilayah. |
| `gold_supply_project_latest` | 34.470 | Status proyek perumahan tercatat dari BP Tapera. |

* **Validasi Kontrak Gold (`validate_gold.py`):** **132 PASS, 0 WARNING, 0 FAIL**.
* **Serverless SQL (`ihmi_gold_db`):** Seluruh **10 External Tables** dan **4 Views Delta** berhasil dibuat dan langsung dapat diakses oleh Power BI.

> **[SCREENSHOT 3 — Bukti Lakehouse (Delta MERGE + Serverless SQL)]:**  
> 1. Synapse Studio (`ws-projectcloud`) → **Develop → Notebooks → `nb_delta_merge_timetravel`** (hasil output `DESCRIBE HISTORY` dan perbandingan `versionAsOf = 0` vs `1`).  
> 2. Synapse Studio → **Develop → SQL scripts → `sql_serverless_lakehouse`** (tabel hasil query jumlah baris 10 External Tables).

---

## 4.2 Hasil Pengujian Streaming / Near Real-Time
* Pengiriman **6 event simulasi** ke `eh-housing-events` berhasil seluruhnya (`HTTP 201`), termasuk **1 *late-arrival event*** dengan `event_time` mundur 30 detik (`09:00:50Z`).
* `asa-ihmi-stream` berhasil memproses dan menulis file hasil ke `stgprojectcloud/bronze/stream_agg/2026/12/08/09/` berukuran **1.798 bytes**.
* Hasil agregasi terbagi tepat ke dalam **2 window *event-time*** (`09:01:00Z` untuk *late-arrival event* dan `09:02:00Z` untuk 5 event lainnya), membuktikan semantik *event-time* dan *watermark* berjalan sesuai rancangan.

> **[SCREENSHOT 4 — Bukti Streaming (Stream Analytics + Output Blob)]:**  
> 1. Azure Portal → **`asa-ihmi-stream` → Monitoring / Metrics** (grafik `Input Events = 6` dan `Output Events`).  
> 2. Azure Portal → **`stgprojectcloud` → Containers → `bronze` → `stream_agg/2026/12/08/09/`** (file `.json` hasil agregasi).

---

## 4.3 Hasil Pemodelan Machine Learning
1. **Spark ML + MLflow (`nb_ml_spark_mlflow` di Synapse Spark):**
   * Dataset fitur di `gold/feature_store/ihpr_features` terbagi menjadi **572 baris latih** dan **432 baris uji**.
   * Hasil evaluasi:
     * `regParam = 1.0`: **`MAE = 0.5804`**, **`RMSE = 0.8101`**, **`R² = 0.9823`** *(bukti lengkap di `audit/ml_spark_mlflow_evidence.json`; model Spark terbaik disimpan ke `gold/ml_models/spark_ridge_h1`)*.
     * `regParam = 10.0`: `MAE = 1.3140`, `RMSE = 1.8700`, `R² = 0.9056`.
   * **Catatan:** Synapse Spark tidak punya MLflow tracking server, jadi model Spark ini **tidak** didaftarkan ke MLflow Model Registry. Model Champion produksi didaftarkan ke **Azure ML Model Registry** `aml-projectcloud` sebagai `ihpr-champion-h1`, `ihpr-champion-h2`, dan `ihpr-champion-h4` (versi 1).
2. **Model Champion Production (`func-ihmi` — `scikit-learn` Ridge untuk 17 Kota BI):**

| Horizon | Model Champion | `n_eval` | MAE Uji | RMSE Uji | MAPE (%) | Perbandingan vs Naive Persistence |
| :---: | :--- | :---: | :---: | :---: | :---: | :--- |
| `h=1` (3 bln) | `Ridge_a1` | 126 | 0,4966 | 0,7810 | 0,44% | Unggul pada RMSE (`0,7810` vs `0,7877`) |
| `h=2` (6 bln) | `Ridge_a10` | 119 | 0,7408 | 1,0735 | 0,65% | Unggul pada MAE, RMSE, dan MAPE |
| `h=4` (12 bln) | `Ridge_a10` | 116 | 0,9829 | 1,3581 | 0,86% | Unggul pada MAE, RMSE, dan MAPE |

> **[SCREENSHOT 5 — Bukti ML (Synapse Spark ML + Azure ML Studio)]:**  
> 1. Synapse Studio → **Develop → Notebooks → `nb_ml_spark_mlflow`** (output metrik `MAE=0.5804`, `R2=0.9823`).  
> 2. Azure ML Studio (**`aml-projectcloud`**) → **Models** (model Champion terdaftar: `ihpr-champion-h1`, `ihpr-champion-h2`, `ihpr-champion-h4`).

---

## 4.4 Hasil Deployment Web, API, & BI
* **Deployment `func-ihmi` (`https://func-ihmi.azurewebsites.net/`):**
  * Paket `func_ihmi.zip` (**5,26 MB**) ter-deploy sukses (`zipdeploy HTTP 200`).
  * `/api-predict/health`: `status: "ok"`, model `h1`, `h2`, `h4` aktif untuk **17 kota BI**.
  * `/api-gold/price-trend?area=BANDUNG&vintage=2026Q3`: filter `vintage` aktif, mengembalikan **18 baris indeks** dan **36 baris pertumbuhan**.
  * Uji mandiri Gold API (`scripts/gold_api.py --selftest`): **14/14 OK**.
* **Frontend Publik (`frontend-public`):** lolos pemeriksaan tipe & build produksi (`tsc --noEmit && vite build`).
* **Dashboard Power BI ([Dashboard_PowerBI.pbip](file:///d:/Semester%205/TCBA/ProjectCloud/Dashboard_PowerBI.pbip)):** tersusun **2 halaman (16 visual)** untuk analisis pasar IHPR dan kebijakan backlog/supply perumahan.

> **[SCREENSHOT 6 — Bukti Deployment Web/API & BI]:**  
> 1. Browser membuka **`https://func-ihmi.azurewebsites.net/`** (tampilan halaman dashboard publik) + **`/api-predict/health`** (JSON `status: ok`).  
> 2. Power BI Desktop (**`Dashboard_PowerBI.pbip`**) menampilkan Halaman 1 (*Market Intelligence*) dan Halaman 2 (*Housing Policy & Supply*).

---

## 4.5 Hasil Keamanan, Observabilitas, & Biaya
* **17 resource aktif** terorganisasi dalam `rg-projectcloud` tanpa penyimpanan kredensial statis di kode sumber.
* **Log Analytics (`law-projectcloud`):** terhubung ke 4 layanan (`adf-projectcloud`, `ws-projectcloud`, `asa-ihmi-stream`, `kv-projectcloud`) untuk audit dan pemantauan terpusat.
* **Kontrol Biaya:** `budget-rg-projectcloud` (\$50/bulan) aktif, Spark `sparkpc` memakai *auto-pause* 5 menit, dan layanan batch/streaming periodik dinonaktifkan saat tidak ada demo sehingga konsumsi kredit tetap terkendali.

> **[SCREENSHOT 7 — Bukti Observabilitas & Cost Management]:**  
> 1. Azure Portal → **`law-projectcloud`** (atau menu **Monitoring → Diagnostic settings** pada `adf-projectcloud`/`ws-projectcloud`).  
> 2. Azure Portal → **Cost Management + Billing → Budgets** (menunjukkan `budget-rg-projectcloud` \$50 beserta aturan alert 50%, 80%, 100%).

---

## Ringkasan Daftar Screenshot yang Perlu Disiapkan

| No | Bagian Laporan | Lokasi Pengambilan Screenshot | Aspek Rubrik |
| :---: | :--- | :--- | :---: |
| 1 | BAB 3.2 | Azure Portal → `rg-projectcloud` Overview & IAM | Aspek 1 & 7 |
| 2 | BAB 3.3 | ADF Studio (`PL_EndToEnd` 6 activity) & `stgprojectcloud` Containers | Aspek 1 & 2 |
| 3 | BAB 4.1 | Synapse Studio (`sql_serverless_lakehouse` & `nb_delta_merge_timetravel`) | Aspek 3 |
| 4 | BAB 4.2 | `asa-ihmi-stream` Metrics & `stgprojectcloud/bronze/stream_agg/` | Aspek 4 |
| 5 | BAB 4.3 | Synapse Studio (`nb_ml_spark_mlflow`) & Azure ML (`aml-projectcloud`) | Aspek 5 |
| 6 | BAB 4.4 | Browser (`https://func-ihmi.azurewebsites.net/`) & Power BI Desktop | Aspek 6 |
| 7 | BAB 4.5 | `law-projectcloud` Diagnostic Settings & `budget-rg-projectcloud` | Aspek 8 |
