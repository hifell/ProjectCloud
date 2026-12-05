# Laporan Tahap 4 — Desain Visualisasi, Dashboard & Frontend Website

- **Peran:** Anggota 2 — Data Analyst & Frontend Developer
- **Tanggal:** 2026-12-01
- **Status:** Selesai
- **Artefak Kode:** Folder [frontend/](../../frontend/) dan skrip ekspor agregat [analysis/export_dashboard_aggregates.py](../../analysis/export_dashboard_aggregates.py)

---

## 1. Tujuan Tahap 4

Membangun aplikasi website dashboard interaktif (**IHMI — Indonesia Housing Market Intelligence**) yang:
1. Memvisualisasikan seluruh 25 indikator/KPI tervalidasi dari Tahap 3 ke dalam **5 modul halaman interaktif** + **Modal Audit Tata Kelola & Karantina Data**.
2. Mengonsumsi API lokal `scripts/gold_api.py` melalui proxy dev Vite (`/api-gold`) tanpa kendala CORS, dengan *graceful fallback* ke snapshot agregat terverifikasi Gold Parquet (`/data/dashboard_aggregates.json`).
3. Menyiapkan halaman **Prediksi Harga Properti** sesuai kontrak [kontrak_api_prediksi_anggota_3.md](kontrak_api_prediksi_anggota_3.md) agar siap disambungkan ke Azure Functions Anggota 3 di Tahap 5.
4. Mematuhi 100% aturan semantik dan daftar KPI terlarang dari [anggota_2_data_handoff.md](../anggota_2_data_handoff.md) dan [gold_dashboard_mapping.md](../gold_dashboard_mapping.md).

---

## 2. Arsitektur & Stack Teknologi Frontend

| Komponen | Pilihan Teknologi | Alasan |
|---|---|---|
| Framework UI | **React 18 + TypeScript (strict)** | Komponen modular, *type-safe* terhadap skema kolom Gold layer |
| Build Tool & Dev Server | **Vite 6** | Build cepat, dukungan proxy `/api-gold` ke `gold_api.py:8080` |
| Styling | **Tailwind CSS v4** | Responsif desktop & mobile, desain editorial analitik bersih (`tabular-nums`) |
| Visualisasi Grafik | **Recharts** | Area chart, Composed bar+line chart, Horizontal bar comparison, Scatter kuadran & Confidence band |
| Ikon | **Lucide React** | Ringan, konsisten, bersih |
| Agregasi Makro Supply | [export_dashboard_aggregates.py](../../analysis/export_dashboard_aggregates.py) → `public/data/dashboard_aggregates.json` | Mengatasi batas `limit=5000` `/supply` (34.470 baris) + menerapkan mitigasi `regency_code → dim_geo.province_code` (38/38 provinsi termasuk Kep. Riau = 461 proyek) |

### Struktur Direktori `frontend/`
```text
frontend/
├── index.html
├── package.json
├── vite.config.ts                     # Proxy /api-gold -> http://127.0.0.1:8080 + vendor chunking
├── .env.example                       # VITE_DATA_API_URL & VITE_PREDICT_API_URL
├── public/data/
│   └── dashboard_aggregates.json      # Agregat & fallback snapshot Gold (2,5 MB)
└── src/
    ├── types/housing.ts               # Definisi tipe TypeScript seluruh entitas Gold & API prediksi
    ├── utils/format.ts                # Formatter angka Indonesia, satuan RT/Rp, & metadata kuadran
    ├── services/api.ts                # Layer API client terpusat (Live API -> Snapshot fallback + ML Contract Mock)
    ├── components/
    │   ├── KpiCard.tsx                # Kartu KPI responsif dengan badge & catatan kepatuhan
    │   ├── GovernanceModal.tsx        # Modal audit validator (124 PASS/4 WARN), 10 tabel, 13 exceptions, KPI terlarang
    │   └── ProvenanceFooter.tsx       # Atribusi sumber resmi BI, BPS, BP Tapera & status governance
    ├── pages/
    │   ├── OverviewPage.tsx           # Modul 1: Dashboard Publik & Indeks Nasional
    │   ├── MarketPage.tsx             # Modul 2: Harga & Tren Regional (17 Kota BI)
    │   ├── PolicyPage.tsx             # Modul 3: Kebijakan & Kondisi Hunian (Backlog 1/2, 4 Kuadran, BPS)
    │   ├── SupplyPage.tsx             # Modul 4: Aktivitas Supply Tapera & Drilldown Proyek Live
    │   └── PredictPage.tsx            # Modul 5: Prediksi Indeks Harga (Kontrak Integrasi Anggota 3)
    └── App.tsx                        # Navigasi sidebar/mobile drawer + status koneksi live Gold/ML API
```

---

## 3. Rincian 5 Modul Dashboard yang Dibangun

### Modul 1 — Ringkasan Publik (`OverviewPage.tsx`)
- **4 Kartu KPI Makro:** Indeks Nasional (`2018=100`, bukan Rupiah), Backlog 1 Nasional (`12,39% / 9,29 Juta RT`), Backlog 2 Nasional (`24,03% / 18,01 Juta RT`), dan Proyek Tapera Tercatat (`34.470 proyek`, berlabel eksplisit *Bukan Stok*).
- **Grafik Area Indeks Harga Nasional:** dilengkapi pemilih `Vintage` (`2026Q3` vs `2025Q3`) dan `Tipe Bangunan` (`TOTAL`, `KECIL`, `MENENGAH`, `BESAR`), memanggil live `/price-index` saat `gold_api.py` aktif.
- **2 Grafik Perbandingan Cepat:** Top 8 Kota Indeks Tertinggi & Top 8 Kota Pertumbuhan YoY (`2026Q3`) + 3 kartu navigasi cepat ke pilar Market, Policy, dan Supply.

### Modul 2 — Harga & Tren Regional (`MarketPage.tsx`)
- **Filter Wajib:** `Kota / Agregat Multi-Kota` (17 kota resmi BI dipisahkan dari `GABUNGAN 18 KOTA` & `JABODEBEK-BANTEN`), `Vintage` (`2026Q3`/`2025Q3`), `Tipe Bangunan`, dan `Tipe Pertumbuhan` (`YoY`/`QoQ`).
- **Mitigasi Teknis `/price-trend`:** Frontend memanggil `/price-index` dan `/price-growth` secara terpisah dengan parameter `vintage` eksplisit agar dua vintage tidak pernah tercampur (mengatasi temuan Tahap 1).
- **Grafik Komposit Indeks + Pertumbuhan:** otomatis menandai titik **⚠ Anomali Rebase 2002→2018 (Samarinda)** berwarna merah serta titik **`carried_forward`** berwarna kuning/amber lengkap dengan banner informasi.
- **Perbandingan 17 Kota & Scorecard Interaktif:** toggle 5 metrik (Indeks `2026Q3`, YoY, QoQ, Kumulatif `22Q2–26Q3`, Spread `KECIL − BESAR`), klik batang/baris tabel langsung mengganti kota aktif; **tidak ada baris rata-rata indeks antar kota**.

### Modul 3 — Kebijakan & Kondisi Hunian (`PolicyPage.tsx`)
- **Matriks 4 Kuadran 38 Provinsi (2026):** scatter plot interaktif `Backlog 1` vs `Backlog 2` dengan garis median (`10,88%` & `24,80%`), memetakan Q1 (Tekanan Ganda), Q2 (Kepemilikan Urban), Q3 (Kualitas Hunian), dan Q4 (Relatif Terkendali) **tanpa menjumlahkan** kedua backlog.
- **Ranking Top 15 Provinsi Backlog:** dilengkapi toggle terpisah `Backlog 1` vs `Backlog 2`, satuan `Persen (%)` vs `Ribu RT`, dan tahun `2026` vs `2025`.
- **Analisis Lintas Indikator:** scatter plot `Pengeluaran per Kapita (2026)` vs `Backlog 1 (2026)` ($r = +0{,}614$), `Backlog 2 (2026)` ($r = -0{,}491$), atau `Hunian Layak (2025)` ($r = +0{,}278$) dengan label tahun eksplisit pada tiap sumbu.
- **Panel Kepemilikan & Sewa (2023 · 34 Provinsi):** dipisahkan secara visual dengan badge tahun `2023` eksplisit.
- **Eksplorasi 514 Kabupaten/Kota:** tabel pencarian interaktif untuk `backlog_1` (menampilkan `NULL (Sumber NA)` secara jujur, bukan 0), `backlog_2`, `hunian_layak`, dan `luas_lantai_ge7_2`.

### Modul 4 — Aktivitas Supply Tapera (`SupplyPage.tsx`)
- **Banner Peringatan Semantik Permanen:** menegaskan bahwa data adalah *status terakhir tercatat per proyek* (`is_stock_snapshot = false`), **bukan stok rumah tersedia**.
- **Top 15 Provinsi Stacked Bar (Segar vs Stale):** menggunakan pemetaan resmi `dim_geo` sehingga seluruh 38 provinsi (termasuk Kep. Riau = 461 proyek) tampil akurat.
- **Distribusi `state_year` (`2020–2026`), Top Asosiasi & Top Pengembang.**
- **Drilldown Proyek Live (`/supply`):** filter per provinsi (termasuk penanganan otomatis `province_code=21` Kep. Riau pada query live API), tipe rumah (`tapak`/`susun`), dan checkbox *"Hanya Segar (≤12 bln)"*.

### Modul 5 — Prediksi Harga Properti (`PredictPage.tsx`)
- **Kontrol:** Pilih Kota (17 kota BI), Tipe Bangunan (`TOTAL`/`KECIL`/`MENENGAH`/`BESAR`), dan Horizon (`+1`, `+2`, `+4` triwulan).
- **Grafik Historis + Proyeksi + Confidence Band:** menampilkan deret observasi BI (`2022Q2–2026Q3`), garis proyeksi putus-putus, *shaded uncertainty interval*, garis batas observasi terakhir, serta peringatan otomatis untuk `SAMARINDA`.
- **Kartu Evaluasi Model vs Baseline Naive Persistence:** menampilkan `MAE`, `RMSE`, `MAPE`, `naive_mae`, dan indikator `beats_naive_baseline`.
- **Dual Mode:** otomatis menggunakan live endpoint jika `VITE_PREDICT_API_URL` diisi, dan berjalan pada **Mode Kontrak Simulasi** berlabel eksplisit selama menunggu deployment Azure Functions Anggota 3.

### Modal Tata Kelola & Footer Provenance (`GovernanceModal.tsx`, `ProvenanceFooter.tsx`)
- Menampilkan ringkasan validator kontrak (`124 PASS / 4 WARNING / 0 FAIL`), status `decision_status` 10 tabel Gold, daftar lengkap 13 kelompok `gold_geography_exceptions`, pagar 6 KPI terlarang, serta atribusi resmi **Bank Indonesia, BPS, dan BP Tapera**.

---

## 4. Hasil Verifikasi Build & Integrasi Lokal

1. **Instalasi Dependensi (`npm install`):** 124 paket terpasang, **0 vulnerabilities**.
2. **Type-Checking & Production Build (`tsc -b && vite build`):**
   - **Lulus penuh (exit code 0)** dengan TypeScript `strict: true`, `noUnusedLocals: true`, dan `noUnusedParameters: true`.
   - Optimasi *code-splitting* vendor (`react`, `charts`, `icons`) diterapkan di `vite.config.ts` sehingga output `frontend/dist/` siap dipakai di server web mana pun.
   - **Koreksi 5 Desember 2026:** deploy aktualnya lewat Azure Functions, bukan Azure Static Web Apps — output `frontend/dist/` dilayani sebagai berkas statis dari Function App yang sama dengan Gold API dan Prediction API (https://func-ihmi.azurewebsites.net/).
3. **Verifikasi Kepatuhan Aturan Data:**
   - Seluruh 6 kategori KPI terlarang terblokir secara desain.
   - Seluruh angka KPI di dashboard berasal langsung dari 10 file Gold Parquet dan sinkron dengan `analysis/indicators_tahap_3.json`.

---

## 5. Cara Menjalankan Dashboard Secara Lokal

```powershell
# Terminal 1 — Jalankan Gold API lokal (opsional, untuk mode Live API)
& "D:\anaconda3\python.exe" scripts\gold_api.py --serve --port 8080

# Terminal 2 — Jalankan Frontend Dashboard
cd frontend
npm run dev
```

Buka browser ke `http://localhost:5173`. Indikator di pojok kanan atas otomatis menampilkan **`Gold API: Live`** bila Terminal 1 aktif, atau **`Gold Snapshot`** bila dibuka tanpa server API.
