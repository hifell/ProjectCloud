Berikut pemetaan kondisi proyek Anda saat ini di **`rg-projectcloud`** terhadap ke-9 aspek penilaian, beserta daftar pekerjaan yang perlu dilakukan agar **100% memenuhi rubrik di Azure**.

---

### 1. Pemetaan Gap (Sudah Ada vs. Belum di Azure)

| No | Aspek Penilaian | Status Saat Ini di Azure (`rg-projectcloud`) | Gap yang Perlu Dikerjakan |
| :--- | :--- | :--- | :--- |
| **1** | **Desain Arsitektur (E2E)** | Sudah ada (`docs/cloud_architecture.md` + diagram). | Perbarui diagram & narasi setelah menambahkan komponen Streaming, Azure ML/MLflow, Serverless SQL, Power BI, dan Azure Monitor. |
| **2** | **Ingestion & Storage** | **Batch** sudah jalan (ADF `PL_EndToEnd` + Synapse → ADLS Gen2 7 container). | Tambahkan jalur **streaming ingestion** (Event Hubs → Stream Analytics → ADLS). |
| **3** | **Query & Transformasi (Lakehouse/Delta)** | Silver sudah berupa 18 tabel **Delta Lake** di `stgprojectcloud/silver`. | Belum ada **External Tables / Schema-on-Read** (Synapse Serverless SQL) dan belum ada demo/implementasi **Delta `MERGE` + Time Travel** (saat ini masih `overwrite`). |
| **4** | **Streaming / Near Real-Time** | **Belum ada.** | Bangun **Event Hubs + Azure Stream Analytics** dengan **event-time (`TIMESTAMP BY`)**, watermark, dan windowing. |
| **5** | **Machine Learning & Analitik** | Masih di **lokal & GitHub Actions** (`scikit-learn`, tanpa Azure ML/MLflow). | Pindah/tambahkan training di **Synapse Spark ML / Azure ML** dengan **MLflow experiment tracking**, Model Registry, & Feature Table. |
| **6** | **Visualisasi & BI** | Sudah ada Web React di `func-ihmi`. | Rubrik meminta **Power BI / Synapse**: hubungkan **Power BI** ke **Synapse Serverless SQL** (Web React tetap dipakai sebagai nilai tambah). |
| **7** | **Keamanan & Governance** | RBAC per container, HTTPS/TLS 1.2, `allow-blob-public-access=false`, Key Vault sudah ada. | Perketat **least-privilege** (misal `func-ihmi` hanya `Blob Data Reader` di `gold`), pastikan semua layanan baru pakai **Managed Identity**, dan dokumentasikan enkripsi Key Vault. |
| **8** | **Observabilitas & Biaya** | App Insights + Alert sudah ada di `func-ihmi`; Spark auto-pause 5 menit aktif; audit fingerprint ada. | Tambah **Log Analytics Workspace + Diagnostic Settings** (ADF, Synapse, ASA, ADLS), **Cost Management Budget/Alert**, dan rangkum lineage E2E. |
| **9** | **Dokumentasi & Presentasi** | Sangat lengkap (`README.md`, `Laporan Akhir.md`, `docs/`). | Update dokumentasi, diagram, dan tambahkan screenshot bukti portal Azure dari poin 3–8. |

---

### 2. Urutan Pekerjaan yang Harus Dilakukan (Prioritas Tinggi → Finishing)

#### Langkah 1: Lengkapi Lakehouse — Schema-on-Read, External Tables, Delta `MERGE` & Time Travel *(Aspek 3)*
* **Di Synapse Studio (`ws-projectcloud`) — Serverless SQL Pool (`Built-in`):**
  1. Buat database SQL serverless (misal `ihmi_gold_db`), `EXTERNAL DATA SOURCE` ke `stgprojectcloud`, dan `EXTERNAL FILE FORMAT` (Parquet & Delta).
  2. Buat **External Tables / Views (`OPENROWSET`)** untuk membaca 10 tabel `gold/*.parquet` dan tabel `silver` Delta langsung dari ADLS (**schema-on-read**).
* **Di Notebook Synapse (`nb_silver_build` atau notebook demo Delta):**
  1. Tambahkan operasi **Delta `MERGE INTO`** (upsert) pada minimal 1 tabel dinamis (misalnya data supply BP Tapera atau SHPR) agar tidak hanya `overwrite`.
  2. Tunjukkan query **Delta Time Travel** (`DESCRIBE HISTORY`, `SELECT ... VERSION AS OF 0` vs versi terbaru) sebagai bukti ACID & versioning.

#### Langkah 2: Bangun Pipeline Streaming / Near Real-Time *(Aspek 2 & 4)*
* **Buat resource baru di `rg-projectcloud`:**
  1. **Azure Event Hubs** (tier Basic/Standard, 1 Event Hub misal `eh-housing-events`).
  2. **Azure Stream Analytics (ASA) Job** (`asa-ihmi-stream`).
* **Implementasi:**
  1. Buat script Python producer (bisa dijalankan dari lokal/Azure Function) yang mengirim event JSON simulasi (misal update transaksi/harga properti atau laporan proyek Tapera) yang memiliki field `event_time`.
  2. Di ASA Query, gunakan **`TIMESTAMP BY event_time`** (semantik *event-time*), atur *out-of-order / late arrival policy* (watermark), dan agregasi window (`TumblingWindow(minute, 1)` atau `HoppingWindow`).
  3. Arahkan output ASA ke **ADLS Gen2 (`stgprojectcloud`)** di container `bronze/stream/` (format Parquet/JSON) dan/atau ke Power BI Streaming Dataset.
  4. Dokumentasikan perbedaan **event-time vs processing-time** pada hasil query Anda.

#### Langkah 3: Pindahkan / Integrasikan ML ke Azure ML + Spark ML / MLflow *(Aspek 5)*
* **Buat resource baru di `rg-projectcloud`:**
  * **Azure Machine Learning Workspace** (`aml-projectcloud`, dihubungkan ke `stgprojectcloud` & `kv-projectcloud`).
* **Implementasi:**
  1. **Feature Store / Feature Table:** Simpan output `dataset_builder.py` (8 fitur IHPR) sebagai tabel Delta terstandarisasi di ADLS (`gold/ml_features` atau Azure ML Feature Set).
  2. **Spark ML + MLflow:** Buat notebook di Synapse Spark (`nb_ml_train_mlflow.ipynb`) yang:
     * Menghubungkan `mlflow.set_tracking_uri(...)` ke Azure ML Workspace.
     * Melatih model regresi (bisa **Spark MLlib `LinearRegression` / Ridge** untuk memenuhi *Spark ML*, atau membandingkan Ridge `scikit-learn` vs Spark MLlib).
     * Melakukan logging parameter (`alpha`, `horizon`), metrik (`MAE`, `RMSE`), dan artefak model ke **MLflow Experiment Tracking** serta mendaftarkannya ke **Model Registry**.
  3. *(Opsional)* Tambahkan activity `nb_ml_train_mlflow` di ujung pipeline ADF `PL_EndToEnd` setelah `Build_Gold` agar alur *Data → ML* benar-benar menyatu di Azure.

#### Langkah 4: Hubungkan Dashboard BI *(Aspek 6)*
* Buka **Power BI Desktop** → **Get Data → Azure Synapse Analytics SQL** → masukkan endpoint **Serverless SQL** `ws-projectcloud-ondemand.sql.azuresynapse.net`.
* Tarik External Tables / Views dari `ihmi_gold_db` (tabel `gold_price_index`, `gold_housing_backlog`, `gold_supply_project_latest`, dll.) dan buat minimal 1–2 halaman dashboard interaktif (filter provinsi/kota, tren IHPR, backlog, supply), lalu publish atau ekspor bukti `.pbix` + screenshot.
* Tetap tunjukkan **Web Dashboard React (`func-ihmi`)** sebagai *custom decision support app* tambahan.

#### Langkah 5: Perketat Keamanan, Observabilitas, & Cost Management *(Aspek 7 & 8)*
* **Keamanan (IAM/RBAC & Managed Identity):**
  * Pastikan Managed Identity untuk **ADF, Synapse, Stream Analytics, Azure ML, dan `func-ihmi`** aktif dan mendapat role **least-privilege** (contoh: `func-ihmi` cukup `Storage Blob Data Reader` di `gold`, bukan `Contributor` di seluruh storage).
  * Simpan secret/connection string (jika ada, misal Event Hubs/API) di **`kv-projectcloud`** dan akses lewat Key Vault reference / Managed Identity.
* **Observabilitas (Azure Monitor):**
  * Buat **Log Analytics Workspace** (`law-projectcloud`) di `rg-projectcloud`.
  * Aktifkan **Diagnostic Settings** pada `adf-projectcloud`, `ws-projectcloud`, `asa-ihmi-stream`, dan `stgprojectcloud` agar semua log & metrik masuk ke `law-projectcloud`.
  * Buat minimal 1 **Alert Rule** (misal gagal pipeline ADF atau error tinggi di Function/ASA).
* **Cost Management:**
  * Di Azure Portal → **Cost Management + Billing → Budgets**, buat budget bulanan untuk `rg-projectcloud` beserta alert email (misal di 50%, 80%, 100%).
  * Catat biaya aktual + langkah optimasi (Spark Pool auto-pause 5 menit, ADF trigger dimatikan saat idle, ASA di-stop setelah demo/pengujian agar kredit Azure for Students tidak habis).

#### Langkah 6: Update Dokumentasi & Bahan Presentasi *(Aspek 1 & 9)*
* Perbarui [docs/cloud_architecture.md](file:///d:/Semester%205/TCBA/ProjectCloud/docs/cloud_architecture.md), diagram arsitektur E2E, dan slide presentasi agar mencakup seluruh komponen baru (Event Hubs, Stream Analytics, Serverless SQL External Tables, Delta MERGE/Time Travel, Azure ML + MLflow, Power BI, Log Analytics, dan Cost Budget).
* Kumpulkan bukti screenshot dari Azure Portal untuk setiap poin rubrik.

---
Jika Anda mau, kita bisa langsung kerjakan **bertahap mulai dari Langkah 1** (menyiapkan script SQL External Tables + notebook Delta `MERGE`/Time Travel, lalu lanjut ke Streaming & MLflow). Mau mulai dari langkah yang mana dulu?