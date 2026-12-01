# Indonesia Housing Market Intelligence — Laporan Kerja & Dashboard Anggota 2

**Branch:** `feat/anggota-2-data-analyst-frontend`  
**Peran:** Anggota 2 — Data Analyst & Frontend Developer  
**Cakupan Tanggung Jawab:**
1. Melakukan eksplorasi dan analisis data pada 10 tabel Gold Layer (Bank Indonesia, BPS, BP Tapera).
2. Menentukan indikator harga, tren properti, dan KPI kebijakan perumahan yang patuh aturan tata kelola data.
3. Membuat visualisasi dan dashboard interaktif.
4. Membangun frontend website (React + TypeScript + Vite + Tailwind CSS + Recharts).
5. Mengintegrasikan dashboard dengan API Data Gold (Anggota 1) dan API Prediksi Azure Functions (Anggota 3).

**Output Akhir:** Website dashboard interaktif (**IHMI — Indonesia Housing Market Intelligence**) di folder [frontend/](frontend/), skrip analisis reproducible di [analysis/](analysis/), dan dokumentasi lengkap per tahap di [docs/anggota_2/](docs/anggota_2/).

---

## Ringkasan Progres Tahap 1 – Tahap 5

| Tahap | Fokus Pekerjaan | Status | Laporan Detail |
|---|---|---|---|
| **Tahap 1** | Setup Environment, Verifikasi Data Gold & API Lokal | **Selesai** | [docs/anggota_2/laporan_tahap_1_setup_dan_verifikasi.md](docs/anggota_2/laporan_tahap_1_setup_dan_verifikasi.md) |
| **Tahap 2** | Eksplorasi & Analisis Data (EDA) 10 Tabel Gold | **Selesai** | [docs/anggota_2/laporan_tahap_2_eda_dan_analisis.md](docs/anggota_2/laporan_tahap_2_eda_dan_analisis.md) |
| **Tahap 3** | Penentuan Indikator Harga, Tren, KPI & Kontrak API Prediksi | **Selesai** | [docs/anggota_2/laporan_tahap_3_indikator_dan_kpi.md](docs/anggota_2/laporan_tahap_3_indikator_dan_kpi.md) |
| **Tahap 4** | Desain Visualisasi, Dashboard & Frontend Website (5 Modul) | **Selesai** | [docs/anggota_2/laporan_tahap_4_frontend_dashboard.md](docs/anggota_2/laporan_tahap_4_frontend_dashboard.md) |
| **Tahap 5** | Integrasi API Gold & API Prediksi Azure Functions + Uji E2E | **Selesai** | [docs/anggota_2/laporan_tahap_5_integrasi_api.md](docs/anggota_2/laporan_tahap_5_integrasi_api.md) |

---

## Detail Pekerjaan & Hasil Per Tahap

### Tahap 1 — Setup Environment, Verifikasi Data Gold & API Lokal
**Yang dikerjakan:**
- Memverifikasi runtime Python (`3.13.13`, `pandas 3.0.3`, `pyarrow 24.0.0`, `numpy 2.4.6`) dan Node.js (`v22.20.0`, `npm 10.9.3`).
- Memverifikasi kelengkapan 10 tabel Parquet di `data/gold/parquet/` dan meninjau hasil validator kontrak (`data/audit/gold/gold_validation.json`).
- Menjalankan selftest API lokal (`scripts/gold_api.py --selftest`) serta membangun skrip uji HTTP live [analysis/verify_api_live.py](analysis/verify_api_live.py) untuk 12 endpoint utama.

**Hasil utama:**
- **10/10 tabel Gold tersedia & valid:** status validator **124 PASS / 4 WARNING (provisional D1-f, D2, D3/D3-g, D4) / 0 FAIL**.
- **Selftest API lokal 14/14 OK** dan **uji HTTP live 12/12 OK**.
- **Temuan teknis untuk frontend:**
  1. Endpoint `/price-trend` pada `scripts/gold_api.py` belum memfilter `vintage` (menggabungkan `2025Q3` & `2026Q3`) → dimitigasi di frontend dengan memanggil `/price-index` dan `/price-growth` secara terpisah disertai filter `vintage` eksplisit.
  2. `scripts/gold_api.py` belum menyertakan header CORS → dimitigasi dengan Vite dev proxy `/api-gold`.
  3. `/supply` dibatasi maks `limit=5000` sementara `gold_supply_project_latest` berisi 34.470 baris → dibuat agregat makro terverifikasi + drilldown terfilter per provinsi.

---

### Tahap 2 — Eksplorasi & Analisis Data (EDA) 10 Tabel Gold
**Yang dikerjakan:**
- Membangun dan menjalankan skrip EDA reproducible [analysis/eda_gold_layer.py](analysis/eda_gold_layer.py) (output: [analysis/eda_summary.json](analysis/eda_summary.json)) pada seluruh 10 tabel Gold dengan mematuhi seluruh aturan kontrak data (non-additive index, pemisahan vintage, pemisahan backlog 1 & 2, filter NULL sebelum merge).
- Menguji integritas join seluruh 6 tabel fact Gold terhadap `dim_geo` beserta uji negatif *naive NULL join*.

**Hasil utama:**
- **Harga Properti Primer (Bank Indonesia SHPR, `vintage=2026Q3`, basis `2018=100`):**
  - Indeks `NASIONAL` (`TOTAL`) naik konsisten dari `100,94` (`2019Q1`) ke **`111,02`** (`2026Q3`, `+9,99%`), dipimpin segmen `MENENGAH` (`114,15`) & `KECIL` (`114,14`), sedangkan `BESAR` paling landai (`108,50`).
  - Pada `2026Q3` (`TOTAL`), indeks kota tertinggi: **Pontianak (`121,97`)**, **Pekanbaru (`120,09`)**, **Medan (`117,91`)**; pertumbuhan YoY tertinggi: **Pekanbaru (`+3,64%`)** & **Batam (`+1,96%`)**; terendah: **Yogyakarta (`-0,05%`)**.
  - Teridentifikasi **16 baris anomali Samarinda** (`anomaly_rebase_2002_2018`, `is_forecasting_eligible=False`) dan **253 baris `carried_forward`** di `gold_price_index` vintage `2026Q3`.
- **Backlog, Kondisi Hunian & Sosioekonomi (BPS):**
  - Backlog Nasional 2026: **`backlog_1` = `12,39%` (`9,29` juta RT)** dan **`backlog_2` = `24,03%` (`18,01` juta RT)**. Pada 514 kab/kota, `backlog_1` memiliki 18 baris `NULL` per tahun (36 total, bukan nol), sedangkan `backlog_2` terisi penuh 514/514.
  - Korelasi provinsi (`n=38`): Pengeluaran per kapita 2026 berkorelasi **positif kuat (`r = +0,614`)** dengan `backlog_1` (tertinggi DKI Jakarta `39,36%`, Kota Bukittinggi `55,79%`), tetapi **negatif (`r = -0,491`)** dengan `backlog_2` (persentase tertinggi Papua Pegunungan `91,76%`, volume absolut terbesar Jawa Barat `4.527,67` ribu RT).
  - Kondisi hunian 2025 nasional: `hunian_layak = 68,40%`, `sanitasi_layak = 85,37%`, `status_kepemilikan_milik_sendiri = 85,07%`.
- **Supply Proyek Perumahan (BP Tapera, `is_stock_snapshot=False`):**
  - Tercatat **34.470 proyek** dari **14.622 pengembang** (`99,04%` rumah tapak, `0,96%` susun) di 454/514 kab/kota berkode (`10` baris `regency_code=NULL`). Rentang `state_as_of` mencakup 78 bulan (`2020-06` s.d. `2026-11`), dengan **`47,5%`** (`16.361`) proyek berstatus `is_stale=True` (`>12` bulan).
- **Integritas Join (Anti-Fanout):** **6/6 tabel fact PASS (`0` fanout, `0` unmatched)** dengan filter aman. Uji negatif tanpa filter NULL membuktikan fanout **+26.810 baris** pada `supply × dim_geo`.

---

### Tahap 3 — Penentuan Indikator Harga, Tren, KPI & Kontrak API Prediksi
**Yang dikerjakan:**
- Menyusun katalog **25 indikator/KPI resmi** untuk 3 pilar proyek (`Market Intelligence`, `Housing Policy Intelligence`, `Predictive Analytics`) lengkap dengan matriks kepatuhan **KPI Terlarang**.
- Membangun skrip kalkulasi [analysis/compute_indicators.py](analysis/compute_indicators.py) (output: [analysis/indicators_tahap_3.json](analysis/indicators_tahap_3.json)) untuk menghitung momentum pasar 17 kota, spread segmen `KECIL − BESAR`, matriks 4 kuadran kebijakan 38 provinsi, serta profil terpadu 17 kota BI.
- Menyusun dokumen kontrak API prediksi [docs/anggota_2/kontrak_api_prediksi_anggota_3.md](docs/anggota_2/kontrak_api_prediksi_anggota_3.md).

**Hasil utama:**
- **Rezim Momentum 17 Kota BI (`2026Q3`):** **3 kota Menguat/Ekspansif** (Pekanbaru, Medan, Banjarmasin), **13 kota Stabil/Moderat**, dan **1 kota Terkontraksi** (Yogyakarta).
- **Spread Segmen `KECIL − BESAR`:** di 15 dari 17 kota, rumah kecil naik lebih tinggi sejak 2018 dibanding rumah besar — paling lebar di **Batam (`+24,91` poin)**, **Padang (`+19,14`)**, **Medan (`+17,83`)**, dan **Banjarmasin (`+15,91`)**.
- **Matriks 4 Kuadran Kebijakan 38 Provinsi (2026, median `backlog_1=10,88%`, `backlog_2=24,80%`):**
  - **Q1 Tekanan Ganda (`10` provinsi):** DKI Jakarta, Jawa Barat, Kep. Riau, Sumsel, Kalteng, Kalsel, Papua, Papua Selatan, Papua Barat, Papua Barat Daya.
  - **Q2 Tekanan Kepemilikan Urban (`9` provinsi):** Sumbar, Sumut, Riau, Kaltim, Kaltara, Sulut, DI Yogyakarta, Aceh, Gorontalo.
  - **Q3 Tekanan Kualitas Hunian (`9` provinsi):** Sulteng, Jambi, Bengkulu, Babel, Papua Tengah, NTT, Lampung, Sulbar, Papua Pegunungan.
  - **Q4 Relatif Terkendali (`10` provinsi):** Banten, Maluku, Bali, Sulsel, Jateng, Jatim, NTB, Kalbar, Sultra, Malut.
- **Temuan QA Baru (Dimitigasi di Anggota 2):** pada `gold_supply_project_latest.parquet`, seluruh **461 proyek Kepulauan Riau** (`regency_code` `21xx`) tercatat ber-`province_code='14'` (kode Riau). Agregasi provinsi wajib melalui join `regency_code → dim_geo.province_code` sehingga seluruh **38/38 provinsi** akurat (`Riau = 1.468`, `Kep. Riau = 461`).

---

### Tahap 4 — Desain Visualisasi, Dashboard & Frontend Website
**Yang dikerjakan:**
- Membangun skrip ekspor agregat terverifikasi [analysis/export_dashboard_aggregates.py](analysis/export_dashboard_aggregates.py) → `frontend/public/data/dashboard_aggregates.json` (`2,5 MB`).
- Membangun aplikasi frontend website **IHMI** di [frontend/](frontend/) menggunakan **React 18 + TypeScript (strict) + Vite 6 + Tailwind CSS v4 + Recharts + Lucide React**.

**Hasil utama (5 Modul Dashboard + Modal Audit Governance):**
1. **Ringkasan Publik (`OverviewPage.tsx`):** 4 KPI makro, grafik area Indeks Nasional (`2018=100`) dengan selector `vintage` & `building_type`, serta Top 8 kota Indeks & YoY.
2. **Harga & Tren Regional (`MarketPage.tsx`):** filter wajib (`area`/agregat multi-kota, `vintage`, `building_type`, `YoY`/`QoQ`), grafik komposit Indeks + Pertumbuhan dengan penandaan otomatis **⚠ Anomali Samarinda** & **`carried_forward`**, perbandingan 17 kota (5 metrik tanpa rata-rata indeks), dan scorecard interaktif.
3. **Kebijakan & Kondisi Hunian (`PolicyPage.tsx`):** **Matriks 4 Kuadran 38 Provinsi**, ranking Backlog 1 vs Backlog 2 terpisah (`%` & `Ribu RT`, `2026` vs `2025`), scatter lintas indikator Pengeluaran 2026 vs Backlog/Hunian Layak, panel Kepemilikan/Sewa `2023` terpisah, dan pencarian 514 kab/kota (menampilkan `NULL` secara jujur).
4. **Supply Tapera (`SupplyPage.tsx`):** banner peringatan permanen *Bukan Stok*, stacked bar Top 15 provinsi (Segar vs Stale, 38/38 provinsi akurat), distribusi `state_year`, asosiasi & pengembang, serta tabel drilldown proyek live dari `/supply`.
5. **Prediksi Harga (`PredictPage.tsx`):** kontrol Kota (`geography_code`), Tipe Bangunan, & Horizon (`h=1, 2, 4`), grafik 3 garis (**Aktual BI**, **Champion Ridge**, **Baseline Naive**), tabel evaluasi model vs Naive, dan panel Monitoring Drift & Retraining.
6. **Audit Governance & Provenance (`GovernanceModal.tsx`, `ProvenanceFooter.tsx`):** ringkasan 124 PASS / 4 WARNING, status 10 tabel Gold, 13 kelompok `gold_geography_exceptions`, daftar 6 KPI terlarang, serta atribusi resmi Bank Indonesia, BPS, dan BP Tapera.

---

### Tahap 5 — Integrasi API Data & API Prediksi Azure Functions
**Yang dikerjakan:**
- Menyelaraskan **100%** tipe TypeScript, `frontend/src/services/api.ts`, `PredictPage.tsx`, dan `docs/anggota_2/kontrak_api_prediksi_anggota_3.md` dengan kontrak nyata API Prediksi milik Anggota 3 di branch `feat/anggota-3-ml-prediction-api`:
  - `GET /health`
  - `POST /forecast/predict` (`{ geography_code, building_type, horizon }`, paralel `h=1, 2, 4`)
  - `GET /forecast/model-info` (`Ridge_a1` h=1, `Ridge_a10` h=2/4 vs Naive Persistence)
  - `GET /forecast/monitoring` (pemisahan tegas `actual_observations` vs `simulations_and_dry_runs`)
- Mengonfigurasi dual proxy Vite di [frontend/vite.config.ts](frontend/vite.config.ts) (`/api-gold → :8080` dan `/api-predict → :8081`) agar bebas CORS di lokal, serta menambahkan [frontend/public/staticwebapp.config.json](frontend/public/staticwebapp.config.json) untuk deployment Azure Static Web Apps.
- Membangun dan menjalankan skrip pengujian integrasi end-to-end otomatis [analysis/verify_stage5_integration.py](analysis/verify_stage5_integration.py).

**Hasil utama:**
- **Uji Integrasi Live End-to-End (`Gold API :8080` ↔ `Vite Proxy :5173` ↔ `Frontend`): 7/7 PASS** (HTML SPA, 38 provinsi agregat, proxy `/api-gold/health`, konsistensi `BANDUNG 2026Q3 TOTAL = 111,28`, deteksi anomali `SAMARINDA 2023Q2`, supply Jawa Barat `5.005`, dan mitigasi live Kep. Riau `461` proyek).
- **Build Produksi (`tsc -b && vite build`): 0 error** (`index.js` `95,06 kB` / `22,89 kB` gzip, output siap deploy di `frontend/dist/`).

---

## Struktur File Anggota 2 di Repo

```text
.
├── analysis/
│   ├── verify_api_live.py             # Tahap 1: Uji HTTP live 12 endpoint Gold API
│   ├── eda_gold_layer.py              # Tahap 2: Skrip EDA menyeluruh 10 tabel Gold
│   ├── eda_summary.json               # Tahap 2: Ringkasan output EDA terstruktur
│   ├── compute_indicators.py          # Tahap 3: Kalkulasi 25 KPI, momentum & 4 kuadran
│   ├── indicators_tahap_3.json        # Tahap 3: Output indikator tervalidasi
│   ├── export_dashboard_aggregates.py # Tahap 4: Ekspor agregat JSON untuk frontend
│   └── verify_stage5_integration.py   # Tahap 5: Uji E2E Gold API <-> Vite Proxy <-> Frontend
├── docs/anggota_2/
│   ├── README.md
│   ├── laporan_tahap_1_setup_dan_verifikasi.md
│   ├── laporan_tahap_2_eda_dan_analisis.md
│   ├── laporan_tahap_3_indikator_dan_kpi.md
│   ├── kontrak_api_prediksi_anggota_3.md
│   ├── laporan_tahap_4_frontend_dashboard.md
│   └── laporan_tahap_5_integrasi_api.md
└── frontend/                          # Aplikasi React + TypeScript + Vite + Tailwind + Recharts
```

---

## Cara Menjalankan Lokal & Uji Ulang

```powershell
# Terminal 1 — Gold Data API (Anggota 1, port 8080)
python scripts/gold_api.py --serve --port 8080

# Terminal 2 — IHPR Prediction API (Anggota 3, port 8081 — pada branch integrasi)
python -m prediction_api.app --host 127.0.0.1 --port 8081

# Terminal 3 — Frontend Dashboard (Anggota 2, port 5173)
cd frontend
npm install
npm run dev
```

Buka `http://localhost:5173`. Topbar otomatis menampilkan indikator status **`Gold API: Live`** dan **`ML API: Live`** saat layanan backend aktif, atau fallback otomatis ke snapshot Gold & pratinjau kontrak ML saat dibuka mandiri.
