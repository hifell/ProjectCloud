# Inventaris Lengkap Infrastruktur & Komponen Azure (`rg-projectcloud`)

**Proyek:** Indonesia Housing Market Intelligence & Decision Support System (IHMI)  
**Subscription:** `Azure for Students`  
**Resource Group:** `rg-projectcloud` (Region utama resource: `francecentral`)  
**Terakhir Diverifikasi:** 8 Desember 2026

---

## 1. Status Keseluruhan
Seluruh komponen Azure untuk memenuhi 9 aspek penilaian **sudah ter-provision dan aktif**:
* **Batch Lakehouse Pipeline:** `adf-projectcloud` (`PL_EndToEnd` 6 tahap) + `ws-projectcloud` (`sparkpc`) + `stgprojectcloud` (ADLS Gen2).
* **Serverless SQL & Delta Lake:** `ihmi_gold_db` (10 External Tables + 4 Views `OPENROWSET` Delta) + `nb_delta_merge_timetravel`.
* **Streaming / Near Real-Time:** `ehns-ihmi-projectcloud` (`eh-housing-events`) + `asa-ihmi-stream` (`TIMESTAMP BY event_time` + watermark).
* **Machine Learning & MLOps:** `aml-projectcloud` + `nb_ml_spark_mlflow` (Feature Table Delta + Spark ML + MLflow).
* **Serving Web & API:** `func-ihmi` (`https://func-ihmi.azurewebsites.net/`).
* **BI Dashboard:** `Dashboard_PowerBI.pbip` (terhubung ke Serverless SQL `ws-projectcloud-ondemand.sql.azuresynapse.net`) + Web Dashboard React di `func-ihmi`.
* **Keamanan, Observabilitas, & Biaya:** `kv-projectcloud`, Managed Identity, RBAC per container, `law-projectcloud` + Diagnostic Settings, App Insights, dan `budget-rg-projectcloud` (\$50/bulan).

---

## 2. Daftar Seluruh Resource di `rg-projectcloud` (17 Resource)

| No | Nama Resource | Tipe Azure | Lokasi | Fungsi Utama |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `stgprojectcloud` | `Microsoft.Storage/storageAccounts` | `francecentral` | ADLS Gen2 (HNS aktif) — Data Lakehouse utama (7 container). |
| 2 | `stgfuncsihmi` | `Microsoft.Storage/storageAccounts` | `francecentral` | Storage standar (non-HNS) untuk Azure Functions & Azure ML (`aml-projectcloud`). |
| 3 | `ws-projectcloud` | `Microsoft.Synapse/workspaces` | `francecentral` | Workspace analitik utama (Spark Notebooks + Serverless SQL `Built-in`). |
| 4 | `ws-projectcloud/sparkpc` | `Microsoft.Synapse/workspaces/bigDataPools` | `francecentral` | Spark Pool 3.4 (3 node Small, 12 vCore, *auto-pause* 5 menit, Delta aktif). |
| 5 | `adf-projectcloud` | `Microsoft.DataFactory/factories` | `francecentral` | Orkestrasi pipeline batch *end-to-end* (`PL_EndToEnd`, `PL_GoldOnly`). |
| 6 | `kv-projectcloud` | `Microsoft.KeyVault/vaults` | `francecentral` | Penyimpanan secret, key, dan sertifikat secara aman. |
| 7 | `func-ihmi` | `Microsoft.Web/sites` | `francecentral` | Azure Functions (Python) yang melayani Web Dashboard React, Gold API, & Prediction API. |
| 8 | `func-ihmi-predict` | `Microsoft.Web/sites` | `francecentral` | Function App cadangan (kosong; API prediksi digabung in-process ke `func-ihmi`). |
| 9 | `FranceCentralLinuxDynamicPlan` | `Microsoft.Web/serverFarms` | `francecentral` | App Service Plan `Consumption (Y1)` Linux (*pay-per-execution*). |
| 10 | `func-ihmi` | `Microsoft.Insights/components` | `francecentral` | Application Insights untuk telemetry & monitoring `func-ihmi` (juga terhubung ke `aml-projectcloud`). |
| 11 | `func-ihmi-predict` | `Microsoft.Insights/components` | `francecentral` | Application Insights untuk `func-ihmi-predict`. |
| 12 | `Failure Anomalies - func-ihmi` | `microsoft.alertsmanagement/smartDetectorAlertRules` | `global` | Alert Rule otomatis untuk anomali kegagalan `func-ihmi`. |
| 13 | `Failure Anomalies - func-ihmi-predict` | `microsoft.alertsmanagement/smartDetectorAlertRules` | `global` | Alert Rule otomatis untuk anomali kegagalan `func-ihmi-predict`. |
| 14 | `ehns-ihmi-projectcloud` | `Microsoft.EventHub/namespaces` | `francecentral` | Event Hubs Namespace (Tier `Basic`) + Event Hub `eh-housing-events` (2 partisi). |
| 15 | `asa-ihmi-stream` | `Microsoft.StreamAnalytics/streamingjobs` | `francecentral` | Job Stream Analytics (1 SU) untuk agregasi *event-time* near real-time. |
| 16 | `aml-projectcloud` | `Microsoft.MachineLearningServices/workspaces` | `francecentral` | Azure ML Workspace (SKU `Basic`) untuk MLflow Experiment Tracking & Model Registry. |
| 17 | `law-projectcloud` | `Microsoft.OperationalInsights/workspaces` | `francecentral` | Log Analytics Workspace (`PerGB2018`, retensi 30 hari) sebagai pusat log diagnostik. |

---

## 3. Data Lake Storage (`stgprojectcloud` — 7 Container)

Storage account ADLS Gen2 (`minimumTlsVersion = TLS1_2`, `https-only = true`, `allow-blob-public-access = false`, versioning aktif).

| Container | Isi & Struktur Folder | Fungsi |
| :--- | :--- | :--- |
| **`bronze`** | • `bank_indonesia/` (6 file)<br>• `bp_tapera/` (14 file)<br>• `bps/` (4 PDF + 10 JSON statistik)<br>• `stream_agg/YYYY/MM/DD/HH/*.json` | Menyimpan 33 file sumber mentah (*immutable*) hasil ingestion batch serta hasil agregasi streaming near real-time dari `asa-ihmi-stream`. |
| **`processed`** | CSV turunan hasil ekstraksi workbook BPS/SP2026 | Menyimpan file CSV perantara hasil parsing workbook. |
| **`metadata`** | • `source_registry` & `checksums.csv`<br>• `repo/projectcloud.tar.gz` | Manifest checksum SHA-256 untuk *gate* validasi Bronze serta bundle kode repo untuk diekstrak oleh Synapse notebook. |
| **`silver`** | • `bank_indonesia/` (`fact_price_index`, `fact_price_growth`)<br>• `bps/` (`fact_housing_backlog`, `fact_housing_condition`, `fact_socioeconomic`)<br>• `bp_tapera/` (`fact_supply_project_latest`, `fact_supply_event`, dll.)<br>• `dimensions/` (`dim_geography`, `dim_period`, dll.)<br>• `demo_ihmi_supply_delta/` *(tabel demo Delta MERGE)* | 18 tabel berformat **Delta Lake** (ACID transactions, schema enforcement, `_delta_log`), hasil pembersihan & standardisasi dari Bronze. |
| **`gold`** | • `parquet/` (10 file `.parquet`: `dim_geo`, `dim_period`, `dim_wilayah_successor`, `gold_geography_exceptions`, `gold_housing_backlog`, `gold_housing_condition`, `gold_price_growth`, `gold_price_index`, `gold_socioeconomic`, `gold_supply_project_latest`)<br>• `feature_store/ihpr_features/` *(Delta Feature Table)* | Layer siap konsumsi (*analytics-ready*) untuk Power BI, Serverless SQL, API, dan Feature Table untuk training ML. |
| **`audit`** | • Laporan validasi Silver & Gold (`gold_validation.json`, `gold_fingerprint.json`)<br>• `ml_spark_mlflow_evidence.json`<br>• Log pipeline | Menyimpan jejak audit kualitas data (132 PASS / 0 WARN / 0 FAIL), SHA-256 fingerprint, dan bukti eksekusi ML. |
| **`synapse`** | File system bawaan workspace Synapse | Digunakan internal oleh `ws-projectcloud`. |

---

## 4. Orkestrasi Pipeline (`adf-projectcloud`)

### A. Pipeline `PL_EndToEnd` (6 Tahap Berurutan)
Didefinisikan di [adf/pipeline/PL_EndToEnd.json](file:///d:/Semester%205/TCBA/ProjectCloud/adf/pipeline/PL_EndToEnd.json), seluruhnya berjalan di Synapse Spark pool `sparkpc`:
1. **`Download_All_Sources`** (`nb_bronze_ingest`) → mengunduh 33 sumber data BI, BPS, dan BP Tapera ke `bronze` + memperbarui `checksums.csv` di `metadata`.
2. **`Verify_Checksum`** (`nb_bronze_verify`) → memverifikasi SHA-256 seluruh file `bronze`; jika gagal, pipeline berhenti sebelum masuk ke Silver.
3. **`Build_Silver`** (`nb_silver_build`) → membangun 18 tabel Delta di `silver` + laporan validasi.
4. **`Build_Gold`** (`nb_gold_build`) → membangun 10 tabel Parquet di `gold` + menjalankan 132 aturan validasi kontrak & fingerprint ke `audit`.
5. **`Delta_Merge_TimeTravel`** (`nb_delta_merge_timetravel`) → mendemonstrasikan ACID `MERGE INTO` (update + insert) dan *Time Travel* (`versionAsOf`) pada tabel Delta `demo_ihmi_supply_delta`.
6. **`Train_SparkML_MLflow`** (`nb_ml_spark_mlflow`) → membangun Delta Feature Table `gold/feature_store/ihpr_features`, melatih model Ridge di Spark MLlib, dan mencatat metrik/model ke MLflow.

### B. Pipeline & Trigger Pendukung
* **`PL_GoldOnly`** ([adf/pipeline/PL_GoldOnly.json](file:///d:/Semester%205/TCBA/ProjectCloud/adf/pipeline/PL_GoldOnly.json)): menjalankan tahap `Build_Gold` saja menggunakan data `silver` yang sudah ada.
* **`TR_Daily_Refresh`** ([adf/trigger/TR_Daily_Refresh.json](file:///d:/Semester%205/TCBA/ProjectCloud/adf/trigger/TR_Daily_Refresh.json)): jadwal harian pukul `02:00` WIB untuk memicu `PL_EndToEnd` *(status: `Stopped` saat tidak demo agar kredit hemat)*.

---

## 5. Synapse Analytics (`ws-projectcloud`)

### A. Notebooks (`Develop → Notebooks`)
* `nb_bronze_ingest`, `nb_bronze_verify`, `nb_silver_build`, `nb_gold_build`: 4 notebook pipeline Medallion utama.
* `nb_delta_merge_timetravel`: demo Delta Lake ACID `MERGE INTO`, `DESCRIBE HISTORY`, dan *Time Travel*.
* `nb_ml_spark_mlflow`: pembuatan Feature Table Delta + training Spark ML (`LinearRegression` Ridge `alpha=1.0` & `10.0`, hasil terbaik `MAE=0.5804`, `R2=0.9823`) + model Spark terbaik disimpan ke `gold/ml_models/spark_ridge_h1` + metrik run MLflow ditulis ke `audit/ml_spark_mlflow_evidence.json`. Model Champion produksi terdaftar di **Azure ML Model Registry** `aml-projectcloud` (`ihpr-champion-h1`, `ihpr-champion-h2`, `ihpr-champion-h4`, versi 1).

### B. Serverless SQL Pool (`Built-in`) — Script `sql_serverless_lakehouse`
* **Endpoint:** `ws-projectcloud-ondemand.sql.azuresynapse.net`
* **Database:** `ihmi_gold_db`
* **External Data Sources:** `ds_gold_adls` (`gold`) & `ds_silver_adls` (`silver`) memakai `SynapseManagedIdentity`.
* **10 External Tables (Gold Parquet):** `ext_dim_geo`, `ext_dim_period`, `ext_dim_wilayah_successor`, `ext_gold_geography_exceptions`, `ext_gold_housing_backlog`, `ext_gold_housing_condition`, `ext_gold_price_growth`, `ext_gold_price_index`, `ext_gold_socioeconomic`, `ext_gold_supply_project_latest`.
* **4 Views Schema-on-Read (`OPENROWSET` Delta):** `vw_silver_bi_shpr_index_delta`, `vw_silver_bi_shpr_growth_delta`, `vw_silver_bps_backlog_delta`, `vw_silver_tapera_supply_delta`.

---

## 6. Streaming / Near Real-Time
* **Event Hubs (`ehns-ihmi-projectcloud` / `eh-housing-events`):** menerima event JSON simulasi dari [streaming/producer_events.py](file:///d:/Semester%205/TCBA/ProjectCloud/streaming/producer_events.py).
* **Stream Analytics (`asa-ihmi-stream`):**
  * Query ([streaming/asa_query.sql](file:///d:/Semester%205/TCBA/ProjectCloud/streaming/asa_query.sql)) memakai **`TIMESTAMP BY event_time`** (*event-time semantics*) dan **`TumblingWindow(minute, 1)`**.
  * Kebijakan *late-arrival / out-of-order* = `Adjust` (60 detik).
  * Output tersimpan di `stgprojectcloud/bronze/stream_agg/...`. *(Status job: `Stopped` setelah verifikasi untuk menghemat kredit.)*

---

## 7. Machine Learning (`aml-projectcloud`) & Serving (`func-ihmi`)
* **Azure ML (`aml-projectcloud`):** workspace untuk MLflow tracking (`azureml://francecentral.api.azureml.ms/mlflow/v1.0/subscriptions/6a6d3716-66d0-4178-a69b-3f8b54e83365/resourceGroups/rg-projectcloud/providers/Microsoft.MachineLearningServices/workspaces/aml-projectcloud`).
* **Azure Functions (`func-ihmi` — `https://func-ihmi.azurewebsites.net/`):**
  Menyatukan 3 layanan dalam satu origin (bebas CORS, hemat App Service Plan):
  1. `/api-gold/{*path}` → Data API Gold (10 tabel Parquet).
  2. `/api-predict/*` → Prediction API (`health`, `forecast/predict`, `forecast/model-info`, `forecast/monitoring`, `forecast/retraining-cycles`) memakai model Champion `scikit-learn` (`Ridge_a1` h=1, `Ridge_a10` h=2 & h=4).
  3. `/{*path}` → Dashboard Web interaktif (React + Vite).

---

## 8. Visualisasi BI, Keamanan, & Observabilitas
* **Power BI ([Dashboard_PowerBI.pbip](file:///d:/Semester%205/TCBA/ProjectCloud/Dashboard_PowerBI.pbip)):** 2 halaman (*Market Intelligence (IHPR)* dan *Housing Policy & Supply*, 16 visual) terhubung ke `ihmi_gold_db` di Synapse Serverless SQL.
* **Keamanan:** System-assigned Managed Identity aktif di `ws-projectcloud`, `adf-projectcloud`, `asa-ihmi-stream`, dan `aml-projectcloud`; RBAC `Storage Blob Data Contributor` dibatasi per container; Key Vault `kv-projectcloud` untuk secrets.
* **Observabilitas & Biaya:** `law-projectcloud` menerima Diagnostic Settings (`diag-adf-to-law`, `diag-synapse-to-law`, `diag-asa-to-law`, `diag-kv-to-law`), ditambah `budget-rg-projectcloud` (\$50/bulan dengan alert 50%, 80%, dan 100%).
