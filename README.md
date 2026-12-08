# Indonesia Housing Market Intelligence (IHMI) — ProjectCloud

Platform intelijen pasar perumahan Indonesia berbasis **Microsoft Azure** (`rg-projectcloud`) yang mengintegrasikan **Medallion Data Lakehouse (Bronze → Silver → Gold)**, **Near Real-Time Streaming**, **Spark ML & MLflow**, **Serverless SQL + Power BI**, serta **Web Dashboard & API** di `https://func-ihmi.azurewebsites.net/`.

---

## 1. Tujuan & Fokus Utama
1. **Market Intelligence:** Memantau pergerakan Indeks Harga Properti Residensial (IHPR Bank Indonesia, basis `2018=100`) dan pertumbuhannya (`QoQ`/`YoY`) di 17 kota cakupan BI.
2. **Housing Policy Intelligence:** Memetakan kebutuhan rumah (`backlog_1` & `backlog_2`), kelayakan hunian (BPS Susenas), dan proyek perumahan tercatat (BP Tapera) di 38 provinsi dan 514 kabupaten/kota.
3. **Predictive Analytics:** Memproyeksikan perkembangan indeks harga properti multi-horizon (`h=1, 2, 4` triwulan).

---

## 2. Pemetaan 9 Aspek Penilaian: Apa yang Dilakukan & Hasilnya

| No | Aspek Penilaian | Apa yang Dilakukan di Azure (`rg-projectcloud`) | Hasil Terukur |
| :---: | :--- | :--- | :--- |
| **1** | **Desain Arsitektur (E2E)** | Merancang arsitektur terpadu *Batch Lakehouse + Streaming + MLflow + Serverless SQL + Web/API + Observability* di `rg-projectcloud` (`francecentral`). | **17 resource Azure aktif** terdokumentasi di [inventaris_azure_projectcloud.md](docs/inventaris_azure_projectcloud.md) & [cloud_architecture.md](docs/cloud_architecture.md). |
| **2** | **Ingestion & Storage** | **Batch:** ADF `PL_EndToEnd` mengunduh 33 sumber resmi (BI, BPS, Tapera) + gate SHA-256.<br>**Streaming:** Event Hubs (`ehns-ihmi-projectcloud`) → ASA → ADLS. | **ADLS Gen2 (`stgprojectcloud`)** terisi 7 container (`bronze`, `silver`, `gold`, `processed`, `metadata`, `audit`, `synapse`). |
| **3** | **Query & Transformasi (Lakehouse/Delta)** | **18 tabel Delta** di `silver`, **10 tabel Parquet** di `gold`, demo ACID `MERGE INTO` & *Time Travel* (`nb_delta_merge_timetravel`), serta **Serverless SQL** (`sql_serverless_lakehouse`). | Validasi Gold **132 PASS / 0 WARN / 0 FAIL**; `ihmi_gold_db` memiliki **10 External Tables** & **4 Views `OPENROWSET` Delta**. |
| **4** | **Streaming / Near Real-Time** | **Event Hubs (`eh-housing-events`)** + **Azure Stream Analytics (`asa-ihmi-stream`)** dengan semantik `TIMESTAMP BY event_time`, *late-arrival policy* 60s, & `TumblingWindow(minute, 1)`. | **6 event simulasi** (termasuk 1 *late-arrival*) terkirim (`HTTP 201`), menghasilkan output JSON (`1.798 bytes`) di `bronze/stream_agg/` terpisah sesuai 2 window *event-time*. |
| **5** | **Machine Learning & Analitik** | **Azure ML (`aml-projectcloud`)** + *Model Registry* (3 Champion terdaftar) + **Feature Table Delta** (`gold/feature_store/ihpr_features`) + **Spark ML Ridge** (`nb_ml_spark_mlflow`) + **Champion Serving** (`scikit-learn`). | Spark ML (`572` train / `432` test): `MAE = 0,5804`, `R² = 0,9823`, bukti di `audit/ml_spark_mlflow_evidence.json`. Champion `func-ihmi` aktif untuk 17 kota (`h=1, 2, 4`) dan terdaftar di Azure ML Model Registry (`ihpr-champion-h1/h2/h4`). |
| **6** | **Visualisasi & BI** | **Power BI (`PowerBI/Dashboard_PowerBI.pbip`)** terhubung ke `ihmi_gold_db` (Synapse Serverless SQL) + **Web Dashboard Publik** (`deployment/`) di `func-ihmi`. | Dashboard Power BI **2 halaman (16 visual)** + Web Dashboard live di `https://func-ihmi.azurewebsites.net/` (`HTTP 200`). |
| **7** | **Keamanan & Governance** | *System-assigned Managed Identity* di ADF, Synapse, ASA, & Azure ML; RBAC per container; **Key Vault (`kv-projectcloud`)**; `TLS 1.2`, `https-only`, & `allow-blob-public-access=false`. | Akses antar layanan berjalan tanpa kredensial hardcoded; seluruh *blob container* tertutup dari akses publik langsung. |
| **8** | **Observabilitas & Biaya** | **Log Analytics (`law-projectcloud`)** + Diagnostic Settings (ADF, Synapse, ASA, Key Vault); App Insights; *auto-pause* Spark 5 menit; & **Cost Budget (`budget-rg-projectcloud`)**. | Log terpusat aktif; budget **€50/bulan** dengan alert 50%, 80%, 100%; unit test `pytest` **72 passed** & `gold_api --selftest` **14/14 OK**. |
| **9** | **Dokumentasi & Presentasi** | Menyusun laporan implementasi, hasil terukur, dan panduan tangkapan layar bukti Azure. | Tersedia di [bab3_dan_bab4_laporan.md](docs/bab3_dan_bab4_laporan.md) & [docs/penyajian_tim/](docs/penyajian_tim). |

---

## 2.5 Bukti Eksekusi Pipeline End-to-End (`PL_EndToEnd` — Succeeded)

![Bukti Pipeline End-to-End ADF Succeeded](docs/assets/pipeline_endtoend_azure.png)

---

## 3. Struktur Folder Repository

```text
ProjectCloud/
├── azure/                     # Artefak infrastruktur Azure (ADF, Synapse SQL/Notebooks, Stream Analytics)
│   ├── adf/                   #   Pipeline PL_EndToEnd (6 tahap), PL_GoldOnly, dataset, & trigger
│   ├── synapse/               #   Notebooks Spark (Medallion, Delta MERGE, Spark ML) & SQL Serverless
│   └── streaming/             #   Query ASA (event-time), template ARM, & Python Event Hubs producer
├── PowerBI/                   # Dashboard Power BI Desktop (.pbip / .pbix) terhubung ke Serverless SQL
├── deployment/                # Frontend web publik (React + TypeScript + Vite + Tailwind)
├── azure_gold_api/            # Entry point Azure Functions (menyatukan Web + Gold API + Predict API)
├── azure_prediction_api/      # Adapter ASGI Azure Functions untuk Prediction API
├── prediction_api/            # Service FastAPI & loader model Champion (.joblib)
├── ml/                        # Pipeline ML (dataset_builder, train, evaluate, drift, retraining, ARM AML)
├── models/                    # Model Champion terlatih (model_h1/h2/h4.joblib) & registry.json
├── scripts/                   # Pipeline Raw->Silver->Gold, validator, Gold API, & deploy_function_app.py
├── data/                      # Dataset Gold Parquet (10 tabel), metadata checksum, & laporan audit
├── analysis/                  # Skrip EDA, kalkulasi 25 KPI, & generator diagram arsitektur
├── tests/                     # Suite unit & integration test (pytest)
├── config/                    # Konfigurasi non-secret (cloud.json)
├── libs/                      # JAR Delta Lake untuk eksekusi PySpark lokal
├── docs/                      # Dokumentasi aktif (BAB 3-4, inventaris Azure, arsitektur, & _archive/)
└── .github/workflows/         # GitHub Actions CI (ci.yml) & Retraining mingguan (retraining.yml)
```

---

## 4. Cara Menjalankan Secara Lokal

### Prasyarat
* **Python 3.10+** & **Node.js 20+**

### Menjalankan 3 Layanan Lokal
```powershell
# Terminal 1 - Gold Data API (port 8080)
python scripts/gold_api.py --serve --port 8080

# Terminal 2 - Prediction API (port 8081)
python -m prediction_api.app --host 127.0.0.1 --port 8081

# Terminal 3 - Web Dashboard (port 5174)
cd deployment
npm install
npm run dev
```

### Pengujian & Build
```powershell
# Unit & integration test
python -m pytest tests/ -q

# Selftest Gold API
python scripts/gold_api.py --selftest

# Verifikasi 9 poin penilaian RPS terhadap state Azure live (read-only)
python scripts/verify_rps_points.py

# Build produksi Web Dashboard
cd deployment; npm run build
```

Panduan tampil per poin penilaian (buka apa di portal Azure, angka yang harus
muncul, dan klaim yang tidak boleh ditulis):
[docs/penyajian_tim/PANDUAN_TAMPIL_PER_POIN.md](docs/penyajian_tim/PANDUAN_TAMPIL_PER_POIN.md)

Deck 9 slide per poin penilaian RPS (HTML + PNG 2560x1440):
[docs/penyajian_tim/README_DECK_RPS.md](docs/penyajian_tim/README_DECK_RPS.md)

---

## 4.1 Alur Kerja Pengembangan Lokal dengan VS Code

Folder `.vscode/` berisi konfigurasi tim yang bisa langsung dipakai:

| File | Isi |
|---|---|
| `.vscode/extensions.json` | Ekstensi yang direkomendasikan: Azure Account, Azure Storage, Azure Functions, Azure Resource Groups, Python + Pylance, Docker, GitHub Actions, Remote Containers |
| `.vscode/tasks.json` | Task siap pakai untuk pipeline Silver/Gold, validator, stream Delta, retraining, drift, 3 layanan lokal, pytest, verifikasi 9 poin RPS |
| `.vscode/settings.json` | Interpreter Python, pytest ter-discovery, Black format-on-save, exclude folder data besar |
| `.vscode/launch.json` | Debug konfigurasi untuk Gold API, Prediction API, pytest |

Cara pakai:
1. Buka folder repo ini di VS Code. Ekstensi yang direkomendasikan muncul di banner kanan atas, klik **Install All**.
2. Masuk lewat **Azure: Sign in** (pakai akun yang punya akses ke subscription `Azure for Students`). Ekstensi Azure Storage/Functions memakainya untuk melihat container ADLS dan Function App tanpa memakai kredensial di dalam repo.
3. Tekan `Ctrl+Shift+B` untuk task default (**Pipeline: Silver**), atau **Terminal → Run Task** untuk pilihan lain.
4. `Ctrl+Shift+P` → **Tasks: Run Test Task** untuk menjalankan pytest, atau pakai ikon **Run and Debug** untuk debug API.

Ekstensi Azure dipakai lewat login Azure CLI (`az login`) yang sudah ada di mesin — tidak ada secret yang disimpan di dalam repo.

## 5. Aturan Wajib Penggunaan Data (Data Governance)

Seluruh analisis, model ML, dan visualisasi di platform ini mematuhi aturan kontrak [docs/anggota_2_data_handoff.md](docs/anggota_2_data_handoff.md):
- **Indeks Harga (`gold_price_index`):** basis `2018=100` (bukan harga nominal Rupiah), **tidak additive** (dilarang `sum`/`avg` antar kota), dan selalu filter 1 `vintage` (jangan gabung `2025Q3` & `2026Q3`).
- **Pertumbuhan Harga (`gold_price_growth`):** seri `NASIONAL` tidak tersedia; **16 baris anomali Samarinda** (`anomaly_rebase_2002_2018`, `is_forecasting_eligible=False`) dikecualikan dari training model dan ditandai `⚠` di UI.
- **Backlog (`gold_housing_backlog`):** `backlog_1` (kepemilikan) dan `backlog_2` (kelayakan) **dilarang dijumlahkan**; 36 baris `NULL` pada `backlog_1` bukan nol.
- **Supply (`gold_supply_project_latest`):** merupakan *status terakhir tercatat per proyek* (`is_stock_snapshot=False`), **bukan stok rumah tersedia** dan tidak boleh dibagi terhadap backlog rumah tangga.
- **Join Geografi:** wajib filter `is_official_code=True` dan `notna()` sebelum `merge` untuk mencegah fanout `NULL × NULL`.

## 6. Dokumentasi Utama
* **Laporan BAB III & BAB IV (beserta Checklist Screenshot):** [docs/bab3_dan_bab4_laporan.md](docs/bab3_dan_bab4_laporan.md)
* **Inventaris Lengkap Resource Azure:** [docs/inventaris_azure_projectcloud.md](docs/inventaris_azure_projectcloud.md)
* **Arsitektur Cloud:** [docs/cloud_architecture.md](docs/cloud_architecture.md)
* **Kamus Data Gold:** [docs/gold_final_data_dictionary.md](docs/gold_final_data_dictionary.md)
