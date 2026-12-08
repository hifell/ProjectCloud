# Indonesia Housing Market Intelligence & Decision Support System (IHMI)

Platform intelijen pasar perumahan Indonesia berbasis **Medallion Architecture (Raw → Bronze → Silver → Gold)**, **Machine Learning Forecasting (IHPR Multi-Horizon)**, dan **Dashboard Interaktif** dengan tiga fokus utama ([Tujuan.md](Tujuan.md)):

1. **Market Intelligence:** memahami pergerakan indeks dan pertumbuhan harga properti primer (Bank Indonesia SHPR/IHPR Primer, basis `2018=100`).
2. **Housing Policy Intelligence:** memetakan kebutuhan (`backlog_1` & `backlog_2`), kelayakan hunian, daya beli (BPS), dan status proyek perumahan tercatat (BP Tapera).
3. **Predictive Analytics:** memproyeksikan perkembangan indeks harga properti regional (`h=1, 2, 4` triwulan) untuk 17 kota cakupan BI × 4 tipe bangunan.

---

## 1. Status Keseluruhan Proyek (Apakah Anggota 1–3 Sudah Selesai?)

> **Ringkasan Jujur:**  
> - **Seluruh komponen lokal & integrasi end-to-end Anggota 1, 2, dan 3 sudah SELESAI (100% terverifikasi jalan bersama) + GitHub Actions CI aktif (3 job: `pytest`, `validate-gold`, `frontend-build`).**  
> - **Progres Azure Cloud:** Infrastruktur data cloud (ADLS Gen2 `stgprojectcloud` 7 container, Synapse `ws-projectcloud`, Spark Pool `sparkpc`, Key Vault `kv-projectcloud`, ADF `adf-projectcloud`, dan Azure Functions `func-ihmi` di region `France Central`) **sudah di-provision** di Azure. Pipeline Bronze→Silver→Gold **sudah dieksekusi end-to-end di Azure** (5 Desember 2026), dan dashboard + Gold API + Prediction API **sudah live** di https://func-ihmi.azurewebsites.net/ .  
> - **Yang BELUM selesai (PR Utama Tim):** 4 tanda tangan keputusan governance data, 1 perbaikan QA kode provinsi Kepulauan Riau, pembaruan baseline regresi pasca-CACM, dan penjadwalan ulang trigger harian (saat ini sengaja `Stopped` demi menekan biaya credit).

| Anggota | Peran | Letak Folder / File Utama | Apa yang Sudah Dilakukan | Status Lokal | Status Azure Cloud |
|---|---|---|---|---|---|
| **Anggota 1** | Data Engineer & Cloud Engineer | `data/gold/`, `data/audit/`, `data/metadata/`, `scripts/`, `libs/`, `adf/`, `synapse/`, `config/`, `.github/workflows/ci.yml`, `docs/*.md` | Akuisisi reproducible 33 sumber (BI, BPS, Tapera), pipeline Raw→Silver→Gold (Parquet snappy), 10 tabel Gold tervalidasi (**132 PASS / 0 WARN / 0 FAIL**), kamus data, Gold API lokal (`scripts/gold_api.py`, 14 rute), CI/CD, dan provisioning Azure (`ADLS Gen2`, `Synapse`, `Spark Pool`, `Key Vault`, `ADF` di `France Central`). | **Selesai** | **Pipeline Terproven di Azure** *(Bronze→Silver→Gold `Succeeded` pada 5 Desember 2026; isi container: bronze 38, processed 33, metadata 13, silver 160, gold 11, audit 23 blob; dashboard + 2 API live di `func-ihmi`)* |
| **Anggota 2** | Data Analyst & Frontend Developer | `analysis/`, `frontend/`, `docs/anggota_2/` | EDA 10 tabel Gold + uji anti-fanout (6/6 PASS), katalog 25 KPI & 4 kuadran kebijakan 38 provinsi, website dashboard interaktif 5 modul + modal Audit Governance (`React + TypeScript + Vite + Tailwind + Recharts`), integrasi live ke Gold API & Prediction API Anggota 3 (uji 3 layanan **ALL PASS**), diagram arsitektur end-to-end, serta konfigurasi `staticwebapp.config.json`. | **Selesai** | **Live** *(dashboard, Gold API, dan Prediction API satu origin di Azure Functions `func-ihmi`)* |
| **Anggota 3** | Data Scientist & Backend/ML Engineer | `ml/`, `models/ihpr/`, `data/ml/`, `prediction_api/`, `azure_prediction_api/`, `tests/` | Dataset builder & feature engineering (8 fitur bersih, 17 kota BI), training & seleksi model *expanding-window CV* (champion `Ridge_a1` h=1, `Ridge_a10` h=2 & h=4), evaluasi vs Naive Persistence, deteksi drift & monitoring retraining, FastAPI `prediction_api/` (`:8081`), adapter Azure Functions Python v2 (`azure_prediction_api/`), retraining walk-forward multi-siklus (5 origin quarter 2024Q3–2025Q3, artefak parquet + ORC, tanpa auto-promosi), dan suite unit test (`tests/`). | **Selesai** | **Live** *(logika `prediction_api/` jalan in-process di Azure Functions `func-ihmi`, endpoint `/api-predict/*` sudah terverifikasi)* |

---

## 1.1 Diagram Arsitektur Sistem End-to-End

Visualisasi lengkap alur sistem dari akuisisi sumber data hingga lapisan layanan API, dashboard interaktif, dan infrastruktur Microsoft Azure (`France Central`):

![Arsitektur End-to-End IHMI](docs/anggota_2/figures/arsitektur_end_to_end_ihmi.jpg)

*(Dihasilkan secara reproducible melalui [analysis/generate_architecture_diagram.py](analysis/generate_architecture_diagram.py).)*
---

## 2. Daftar PR & Hal Urgent (Prioritas Tim Berikutnya)

### Prioritas 1 — URGENT (Cloud sudah live; yang tersisa menjaga agar tetap berjalan)
1. **[Anggota 1 — Operasional Azure Functions]** Dashboard, Gold API, dan Prediction API sudah live di `func-ihmi` (https://func-ihmi.azurewebsites.net/). Satu origin membuat CORS tidak diperlukan sama sekali. Yang tersisa: deploy ulang lewat Kudu (lihat [docs/cloud_architecture.md](docs/cloud_architecture.md)).
2. **[Anggota 3 — Refresh Prediction API]** Paket prediksi ikut di dalam Function App yang sama. Setiap perubahan `prediction_api/` atau model champion perlu build ulang paket dan deploy ulang.
3. **[Anggota 1 — Pipeline harian]** Pipeline Bronze→Silver→Gold sudah terbukti jalan di Azure, tapi trigger harian masih `Stopped` agar tidak memakai credit subscription. Menyalamakannya perlu satu perintah dan biaya runtime Spark.
4. **[Anggota 2 — Frontend]** Dashboard sudah dilayani Function App yang sama, jadi tidak ada deploy Static Web Apps terpisah. `frontend/public/staticwebapp.config.json` tetap disimpan sebagai konfigurasi routing SPA.

### Prioritas 2 — URGENT (Kualitas Data & Governance)
5. **[Anggota 1 — Bug QA Supply] ✅ SELESAI 2026-12-06.** 461 proyek Kepulauan Riau (`regency_code` `21xx`) kini punya `province_code = '21'`, bukan `'14'`. Akar masalahnya di pemetaan Tapera (`scripts/map_tapera_geography.py`: "KEPULAUAN RIAU" sebelumnya diarahkan ke "Riau"), dan Gold sekarang mengambil `province_code` dari `dim_geo` (pemetaan BPS resmi) alih-alih dari Silver. Validator baru `T-SPL-19_province_code_matches_geo` dan `T-SPL-20_kepulauan_riau_code` menjaga supaya tidak balik lagi.
6. **[Tim / Owner — Tanda Tangan Governance] ✅ SELESAI 2026-12-07.** Empat keputusan sudah disetujui manusia: **D1-f** (PK final `dim_geo`), **D2** (kontrak backlog), **D3/D3-g** (tabel proyek & kosakata `metric_basis` Tapera), dan **D4** (aturan anomali rebase 2002–2018 Samarinda). Validator kini 132 aturan: 132 PASS, 0 WARNING, 0 FAIL. Butir turunan yang masih terbuka: D-14 dan SUP-002/SUP-003.

### Prioritas 3 — PR Lanjutan (MLOps & API Enhancement)
7. **[Anggota 1 — API Enhancement]** Endpoint `/price-trend` pada `scripts/gold_api.py` belum memfilter parameter `vintage` (menggabungkan `2025Q3` & `2026Q3`), dan `/supply` dibatasi maks `limit=5000` untuk tabel 34.470 baris *(sudah dimitigasi di frontend, idealnya disempurnakan di Azure Functions Data)*.
8. **[Anggota 3 — Drift & Retraining]** Status monitoring aktual saat ini mencatat `feature_drift = drift_detected` dan `performance_monitoring = warning` dengan rekomendasi `keep_champion_no_new_vintage`. Evaluasi retraining terkontrol **sudah dijalankan lokal** lewat `ml/retraining_cycles.py` (5 siklus walk-forward, artefak parquet/ORC di `data/ml/retraining_cycles/`, tanpa auto-promosi); yang tersisa adalah menjalankan siklus yang sama otomatis terhadap vintage BI baru (`2026Q4+`) begitu tersedia.

---

## 3. Penjelasan Lengkap Struktur Folder Repository

Seluruh folder utama di root dipertahankan agar jalur import Python (`scripts/`, `ml/`, `prediction_api/`, `tests/`) tetap stabil dan bebas konflik, sementara artefak hasil analisis Anggota 2 dirapikan ke `analysis/outputs/` dan indeks seluruh dokumentasi dipusatkan di [docs/README.md](docs/README.md).

```text
ProjectCloud/
├── data/                              # [Anggota 1 & 3] Seluruh lapisan data & artefak output
│   ├── gold/parquet/                  #   10 tabel Gold siap pakai (Parquet snappy) — sumber utama dashboard
│   ├── audit/                         #   Laporan validasi kontrak (132 PASS/0 WARN/0 FAIL), fingerprint, audit Silver/Gold
│   ├── metadata/                      #   Source registry & checksum raw
│   └── ml/                            #   [Anggota 3] Dataset fitur ML, model_metrics.json, drift/retraining report, grafik evaluasi
│
├── scripts/                           # [Anggota 1] Pipeline Raw->Silver->Gold, akuisisi BPS/BI/Tapera, validator, provisioning Azure, & Gold API lokal
├── libs/                              # [Anggota 1] JAR Delta Lake (hanya diperlukan bila menjalankan ulang pipeline PySpark penuh)
├── adf/                               # [Anggota 1] Artefak Azure Data Factory (factory, 4 pipeline, 3 dataset, linked service ADLS, trigger harian)
├── synapse/                           # [Anggota 1] 4 notebook Azure Synapse Spark (bronze ingest/verify, silver build, gold build)
├── config/                            # [Anggota 1] Konfigurasi cloud non-secret (`cloud.json`: storage account, data root, container map)
├── .github/workflows/                 # [Tim] GitHub Actions CI (`ci.yml`: `pytest`, `validate-gold`, `frontend-build`)
│
├── analysis/                          # [Anggota 2] Skrip eksplorasi data, kalkulasi KPI, ekspor agregat, generator diagram, & uji integrasi E2E
│   ├── verify_api_live.py             #   Tahap 1: uji HTTP live 12 endpoint Gold API
│   ├── eda_gold_layer.py              #   Tahap 2: EDA menyeluruh 10 tabel Gold + uji anti-fanout
│   ├── compute_indicators.py          #   Tahap 3: kalkulasi 25 KPI, momentum 17 kota, & 4 kuadran 38 provinsi
│   ├── export_dashboard_aggregates.py #   Tahap 4: ekspor agregat JSON terverifikasi untuk frontend
│   ├── verify_stage5_integration.py   #   Tahap 5: uji E2E Gold API <-> Vite Proxy <-> Frontend
│   ├── verify_full_integration_3services.py # Uji live 3 layanan sekaligus (Gold + ML + Frontend)
│   ├── generate_architecture_diagram.py     # Generator diagram arsitektur sistem end-to-end (.jpg 300 DPI)
│   └── outputs/                       #   Output JSON terstruktur hasil EDA, indikator Tahap 3, & bukti uji 3 layanan
│
├── frontend/                          # [Anggota 2] Website Dashboard Interaktif (React 18 + TypeScript + Vite 6 + Tailwind v4 + Recharts)
│   ├── public/data/                   #   dashboard_aggregates.json (agregat makro & fallback snapshot Gold)
│   ├── public/staticwebapp.config.json#   Konfigurasi SPA routing (disimpan sebagai referensi; deploy ke Azure lewat Function App)
│   ├── src/pages/                     #   5 modul: OverviewPage, MarketPage, PolicyPage, SupplyPage, PredictPage
│   ├── src/components/                #   KpiCard, GovernanceModal (audit 10 tabel & 13 exceptions), ProvenanceFooter
│   ├── src/services/api.ts            #   API client terpusat (Gold API + IHPR Prediction API Anggota 3 + fallback aman)
│   ├── src/types/housing.ts           #   Definisi tipe TypeScript 1:1 dengan skema Gold & Pydantic prediction_api
│   └── vite.config.ts                 #   Dual dev proxy: /api-gold -> :8080 & /api-predict -> :8081 (bebas CORS lokal)
│
├── ml/                                # [Anggota 3] Pipeline ML: dataset_builder, train, evaluate, drift_detection, performance_monitor, retraining
├── models/ihpr/                       # [Anggota 3] Model champion terlatih (model_h1/h2/h4.joblib), registry.json, & arsip kandidat
├── prediction_api/                    # [Anggota 3] Backend FastAPI lokal (port 8081): /health, /forecast/predict, /forecast/model-info, /forecast/monitoring
├── azure_prediction_api/              # [Anggota 3] Adapter Azure Functions Python v2 (function_app.py, host.json routePrefix="", stage_bundle.py)
├── tests/                             # [Anggota 3] Unit & integration test suite (pytest) untuk ML pipeline, Prediction API, & Azure adapter
│
├── docs/                              # [Tim] Seluruh dokumentasi proyek — lihat indeks lengkap di docs/README.md
│   ├── README.md                      #   Indeks master dokumentasi Anggota 1, 2, dan 3
│   ├── cloud_architecture.md          #   Arsitektur & panduan deployment Azure (ADLS Gen2, Synapse, ADF, Key Vault)
│   ├── cloud_templates/               #   Template JSON linked service Azure bebas secret
│   ├── anggota_2/                     #   Laporan Tahap 1–5 Anggota 2, kontrak API prediksi, laporan integrasi, & diagram arsitektur
│   ├── penyajian_tim/                  #   Deck presentasi tim 16 slide + naskah pembicara + simulasi Tanya Jawab
│   └── *.md                           #   Handoff Anggota 2 & 3, kamus data Gold, desain & audit Silver/Gold (Anggota 1)
│
├── Tujuan.md                          # Ringkasan visi & 3 fokus bisnis/sosial proyek
├── Laporan Akhir.md                   # Draft bab latar belakang & teori laporan akhir tim (+ versi PDF)
├── pytest.ini                         # Konfigurasi pythonpath pytest untuk CI & lokal
├── requirements.txt                   # Dependensi inti Python data layer (pandas, pyarrow, numpy)
├── requirements-api.txt               # Dependensi Python Prediction API lokal (fastapi, uvicorn, pydantic, scikit-learn, joblib)
├── requirements-pipeline.txt          # Dependensi opsional pipeline penuh (pyspark)
└── .env.example                       # Contoh environment variable root
```

---

## 4. Cara Menjalankan Platform Secara Lokal (3 Layanan Terintegrasi)

### Prasyarat
- **Python 3.10+** (terverifikasi `3.13.13`)
- **Node.js 20+** & **npm** (terverifikasi `v22.20.0` / `npm 10.9.3`)

### Install Dependensi
```powershell
pip install -r requirements.txt
pip install -r requirements-api.txt
cd frontend; npm install; cd ..
```

### Jalankan 3 Layanan Bersamaan (3 Terminal)
```powershell
# Terminal 1 — Gold Data API (Anggota 1 · port 8080)
python scripts/gold_api.py --serve --port 8080

# Terminal 2 — IHPR Prediction API (Anggota 3 · port 8081)
python -m prediction_api.app --host 127.0.0.1 --port 8081

# Terminal 3 — Frontend Dashboard (Anggota 2 · port 5173)
cd frontend
npm run dev
```

Buka **`http://localhost:5173/`** di browser. Pastikan kedua badge status di pojok kanan atas berwarna hijau: **`Gold API: Live`** dan **`ML API: Live`**.

### Verifikasi Otomatis Seluruh Sistem
```powershell
# 1. Selftest Gold API (14/14 OK)
python scripts/gold_api.py --selftest

# 2. Validator kontrak Gold (132 PASS / 0 WARNING / 0 FAIL)
python scripts/validate_gold.py

# 3. Uji live 3 layanan sekaligus (Gold :8080 + ML :8081 + Frontend :5173 -> ALL PASS)
python analysis/verify_full_integration_3services.py

# 4. Unit test ML & Prediction API (Anggota 3)
pytest tests/

# 5. Build produksi frontend (TypeScript strict + Vite)
cd frontend; npm run build
```

---

## 4.1 Alur Kerja Pengembangan Lokal dengan VS Code

Folder `.vscode/` berisi konfigurasi tim yang bisa langsung dipakai:

| File | Isi |
|---|---|
| `.vscode/extensions.json` | Ekstensi yang direkomendasikan: Azure Account, Azure Storage, Azure Functions, Azure Resource Groups, Python + Pylance, Docker, GitHub Actions, Remote Containers |
| `.vscode/tasks.json` | Task siap pakai untuk pipeline Silver/Gold, validator, stream Delta, retraining, drift, 3 layanan lokal, pytest |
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
