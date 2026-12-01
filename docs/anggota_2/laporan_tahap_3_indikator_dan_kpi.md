# Laporan Tahap 3 — Penentuan Indikator Harga, Tren & Spesifikasi KPI

- **Peran:** Anggota 2 — Data Analyst & Frontend Developer
- **Tanggal:** 2026-12-01
- **Status:** Selesai
- **Artefak Kode & Data:** [analysis/compute_indicators.py](../../analysis/compute_indicators.py), [analysis/outputs/indicators_tahap_3.json](../../analysis/outputs/indicators_tahap_3.json)
- **Kontrak Integrasi ML:** [kontrak_api_prediksi_anggota_3.md](kontrak_api_prediksi_anggota_3.md)

---

## 1. Tujuan Tahap 3

Menetapkan spesifikasi resmi **indikator harga, tren properti, dan KPI kebijakan perumahan** yang:
1. Selaras penuh dengan tiga fokus proyek di [Tujuan.md](../../Tujuan.md): **Market Intelligence**, **Housing Policy Intelligence**, dan **Predictive Analytics**.
2. Tervalidasi secara empiris pada 10 tabel Gold Parquet melalui skrip reproducible [analysis/compute_indicators.py](../../analysis/compute_indicators.py).
3. Mematuhi 100% batasan semantik dan aturan anti-bias di [anggota_2_data_handoff.md](../anggota_2_data_handoff.md) serta [gold_dashboard_mapping.md](../gold_dashboard_mapping.md).

---

## 2. Katalog Indikator & Spesifikasi KPI Resmi

### 2.1 Pilar 1 — Market Intelligence (Harga & Tren Properti Primer)

Sumber data: `gold_price_index` (`approved_contract_A`) dan `gold_price_growth` (`provisional_pending_D4`, Bank Indonesia SHPR).
**Filter wajib di setiap query:** `vintage` tunggal (default `2026Q3`), `building_type` eksplisit (default `TOTAL`), serta pemisahan tegas `series_type` (`city` vs `national` vs `multi_city_aggregate`).

| Kode KPI | Nama Indikator (Label UI Wajib) | Sumber & Formula | Satuan | Aturan Agregasi & Tampilan |
|---|---|---|---|---|
| **MKT-01** | Indeks Harga Properti Primer (`2018=100`) | `gold_price_index.index_value` per `(area, building_type, period, vintage)` | Poin Indeks (`2018=100`) | **Tidak additive.** Dilarang `sum`/`avg` antar kota. Tampilkan per kota atau seri `NASIONAL` terpisah. |
| **MKT-02** | Pertumbuhan Harga Tahunan (`YoY %`) | `gold_price_growth.growth_value_pct` (`growth_type='yoy'`) | `%` | Hanya tersedia untuk 17 kota + 2 agregat multi-kota (**tidak tersedia untuk `NASIONAL`**). |
| **MKT-03** | Pertumbuhan Harga Triwulanan (`QoQ %`) | `gold_price_growth.growth_value_pct` (`growth_type='qoq'`) | `%` | Terpisah dari `YoY`. Tandai anomali Samarinda (`2022Q3` QoQ, `2023Q2` YoY) dengan badge `⚠`. |
| **MKT-04** | Perubahan Kumulatif Periode Bersama (`2022Q2–2026Q3`) | `(index(2026Q3) / index(2022Q2) - 1) × 100` | `%` | Memungkinkan perbandingan pertumbuhan kumulatif 17 kota pada jendela waktu seragam (18 triwulan). |
| **MKT-05** | Momentum & Akselerasi Tren (`4Q Avg YoY` & `Delta pp`) | `avg_yoy_4q = mean(yoy 4 triwulan terakhir)`, `accel = yoy_latest - avg_yoy_4q` | `%` dan `pp` | Mengecualikan baris `is_forecasting_eligible=False`. Dipakai untuk klasifikasi rezim momentum kota. |
| **MKT-06** | Volatilitas Pergerakan Triwulanan (`QoQ Std`) | Standar deviasi sampel `qoq` sepanjang seri bersih (`is_forecasting_eligible=True`) | `pp` | Mengukur stabilitas vs fluktuasi perubahan indeks per kota. |
| **MKT-07** | Spread Segmen Tipe Bangunan (`KECIL − BESAR`) | `index(KECIL, t) - index(BESAR, t)` pada `vintage` & `period` yang sama | Poin Indeks | Menunjukkan apakah kenaikan indeks didorong segmen rumah sederhana (`KECIL`) atau mewah (`BESAR`). |
| **MKT-08** | Rezim Momentum Pasar Kota | Rule-based dari `yoy_latest`, `avg_yoy_4q`, `qoq_latest` (4 kategori) | Kategori | `Menguat (Ekspansif)`, `Stabil (Moderat)`, `Melambat (Deselerasi)`, `Terkontraksi`. |
| **MKT-09** | Indikator Transparansi Kualitas Seri | `% baris carried_forward` + flag `has_source_anomaly` | `%` & Boolean | Ditampilkan di tooltip/badge agar pengguna tahu kota dengan proporsi data stagnan tinggi. |

#### Aturan Klasifikasi Rezim Momentum (`MKT-08`):
- **Terkontraksi:** `yoy_latest < 0%`
- **Menguat (Ekspansif):** `yoy_latest >= 1,5%` dan `yoy_latest >= avg_yoy_4q - 0,10 pp`
- **Melambat (Deselerasi):** `yoy_latest < avg_yoy_4q - 0,25 pp` dan `qoq_latest <= 0,15%`
- **Stabil (Moderat):** kondisi selain ketiga rezim di atas.

---

### 2.2 Pilar 2 — Housing Policy Intelligence (Kebutuhan, Kelayakan, Daya Beli & Aktivitas Supply)

| Kode KPI | Nama Indikator (Label UI Wajib) | Tabel Gold & Filter | Satuan | Catatan Kepatuhan Wajib |
|---|---|---|---|---|
| **POL-01** | Backlog 1 — Hunian Bukan Milik Sendiri | `gold_housing_backlog` (`backlog_type='backlog_1'`) | `%` & `Ribu RT` | **Dipisah dari `backlog_2`.** Tampilkan cakupan `496/514` valid + `18 NULL` (2026); `NULL` bukan `0`. |
| **POL-02** | Backlog 2 — Pemilik Rumah Tidak Layak Huni | `gold_housing_backlog` (`backlog_type='backlog_2'`) | `%` & `Ribu RT` | **Dipisah dari `backlog_1`.** Cakupan `514/514` valid (0 NULL). |
| **POL-03** | Perubahan Backlog Antar-Tahun (`2025 → 2026`) | `nilai(2026) - nilai(2025)` per tipe backlog & wilayah | `pp` & `Ribu RT` | Hanya 2 titik tahun — label UI: **"Perbandingan 2025 vs 2026"** (bukan tren jangka panjang). |
| **POL-04** | Matriks Kuadran Kebijakan Provinsi (4 Kuadran) | Pemetaan 2D terpisah: `backlog_1` vs `backlog_2` terhadap median 38 provinsi (`10,88%` & `24,80%`) | 4 Kuadran | Memetakan tipologi intervensi kebijakan **tanpa menjumlahkan** `backlog_1 + backlog_2`. |
| **POL-05** | Persentase Hunian Layak (2025) | `gold_housing_condition` (`indicator_code='hunian_layak'`, `2025`) | `%` | Tersedia di level nasional (1), provinsi (38), dan kab/kota (514). |
| **POL-06** | Kecukupan Luas Lantai $\ge 7{,}2\text{ m}^2$ (2025) | `gold_housing_condition` (`indicator_code='luas_lantai_ge7_2'`, `2025`) | `%` | Resolusi tinggi level kab/kota (514). |
| **POL-07** | Sanitasi Layak & Milik Sendiri (2025) | `gold_housing_condition` (`sanitasi_layak`, `status_kepemilikan_milik_sendiri`, `2025`) | `%` | Level nasional (1) & provinsi (38). Jangan gabung dengan `air_minum_layak` (2019, `settlement_type`). |
| **POL-08** | Pengeluaran per Kapita (2026) | `gold_socioeconomic` (`panel_id='per_capita_expenditure'`, `2026`) | `Ribu Rp/orang/tahun` | Panel 2026 (nasional, 38 provinsi, 514 kab/kota). Jangan gabung satuan dengan `%`. |
| **POL-09** | Proporsi Kepemilikan & Sewa (2023) | `gold_socioeconomic` (`panel_id='ownership_share'`, `2023`) | `%` | Panel 2023, hanya **34 provinsi** + nasional. Wajib sebut tahun `2023` di judul panel. |
| **SUP-01** | Jumlah Proyek dengan Status Tercatat | `COUNT(*)` pada `gold_supply_project_latest` per wilayah / pengembang | `Proyek` | **BUKAN stok rumah / unit belum terjual.** Wajib sertakan rentang `state_as_of`. |
| **SUP-02** | Rasio Proyek Segar (`is_stale = False`) | `COUNT(is_stale=False) / COUNT(*) × 100` | `%` | Menunjukkan proporsi proyek yang diperbarui dalam ≤ 12 bulan terakhir. |
| **SUP-03** | Sebaran Tipe Rumah (`Tapak` vs `Susun`) & Pengembang Aktif | Distribusi `tipe_rumah` & `COUNT(DISTINCT pengembang)` | `%` & `Pengembang` | Untuk agregasi provinsi, **wajib join `regency_code → dim_geo.province_code`** (lihat §5). |

---

### 2.3 Pilar 3 — Predictive Analytics (Konsumsi API Prediksi Anggota 3)

| Kode KPI | Nama Indikator (Label UI Wajib) | Sumber | Satuan | Catatan Kepatuhan |
|---|---|---|---|---|
| **PRD-01** | Proyeksi Indeks Harga Properti (`h = 1, 2, 4` triwulan) | API Prediksi Azure Functions (Anggota 3) | Poin Indeks (`2018=100`) | Target adalah **indeks**, bukan harga rumah dalam Rupiah. |
| **PRD-02** | Implied Projected Growth (`QoQ` / `YoY`) | Turunan dari output prediksi indeks vs periode historis terakhir | `%` | Hanya ditampilkan untuk seri `is_forecasting_eligible=True`. |
| **PRD-03** | Interval Ketidakpastian Prediksi | `lower_bound` & `upper_bound` dari API Anggota 3 (opsional bila model menyediakan) | Poin Indeks | Ditampilkan sebagai *shaded band* di grafik deret waktu. |
| **PRD-04** | Evaluasi Kinerja Model vs Baseline Naive | `MAE`, `RMSE`, `MAPE`, `beats_naive_baseline` dari endpoint metadata API Anggota 3 | Poin / `%` / Boolean | Sesuai `anggota_3_ml_handoff.md` §6, jika model gagal mengalahkan *naive persistence*, UI menampilkan disclaimer eksplisit. |

Detail skema request/response JSON dituangkan terpisah di [kontrak_api_prediksi_anggota_3.md](kontrak_api_prediksi_anggota_3.md).

---

## 3. Hasil Kalkulasi Empiris Indikator (Snapshot `2026Q3`)

### 3.1 Ringkasan Indikator 17 Kota BI (`vintage=2026Q3`, `building_type=TOTAL`)

Referensi Nasional (`NASIONAL`, `TOTAL`, `vintage=2026Q3`):
- Indeks `2026Q3`: **`111,02`** (naik **`+5,50%`** kumulatif sejak `2022Q2 = 105,23`).
- Distribusi Rezim Momentum 17 Kota (`2026Q3`): **3 kota Menguat (Ekspansif)**, **13 kota Stabil (Moderat)**, **1 kota Terkontraksi**.

| Kota | Indeks `2026Q3` | Kumulatif `22Q2–26Q3` | YoY `26Q3` | QoQ `26Q3` | Avg YoY 4Q | Volatilitas QoQ (Std) | Spread `KECIL−BESAR` | `% Carried Fwd` | Rezim Momentum |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **Pekanbaru** | 120,09 | +10,04% | **+3,64%** | +0,39% | +1,72% | 1,00 pp | +0,62 | 37,5% | **Menguat (Ekspansif)** |
| **Batam** | 112,74 | +10,46% | +1,96% | +0,35% | +2,29% | 0,72 pp | **+24,91** | 13,9% | Stabil (Moderat) |
| **Medan** | 117,91 | +5,53% | **+1,57%** | +0,32% | +1,46% | 0,28 pp | +17,83 | 33,3% | **Menguat (Ekspansif)** |
| **Banjarmasin** | 111,38 | +5,36% | **+1,54%** | +0,07% | +1,25% | 0,38 pp | +15,91 | 20,8% | **Menguat (Ekspansif)** |
| **Pontianak** | **121,97** | **+12,40%** | +1,49% | **+1,01%** | +2,45% | 0,71 pp | +4,79 | 5,6% | Stabil (Moderat) |
| **Balikpapan** | 107,65 | +5,02% | +1,20% | +0,07% | +1,06% | 0,38 pp | +12,39 | 16,7% | Stabil (Moderat) |
| **Bandung** | 111,28 | +4,42% | +0,96% | +0,17% | +0,71% | 0,23 pp | +10,75 | 16,7% | Stabil (Moderat) |
| **Samarinda** ⚠ | 109,85 | +4,38% | +0,79% | +0,67% | +0,30% | 0,65 pp | +6,32 | **50,0%** | Stabil (Moderat) |
| **Denpasar** | 106,48 | +4,31% | +0,78% | +0,41% | +0,93% | 0,31 pp | +1,98 | 26,4% | Stabil (Moderat) |
| **Padang** | 109,51 | +4,73% | +0,75% | -0,03% | +0,69% | 0,41 pp | **+19,14** | 23,6% | Stabil (Moderat) |
| **Semarang** | 106,47 | +3,42% | +0,64% | +0,16% | +0,85% | **0,08 pp** | +2,90 | **1,4%** | Stabil (Moderat) |
| **Makassar** | 111,05 | +4,18% | +0,53% | +0,11% | +0,47% | 0,16 pp | -0,42 | 4,2% | Stabil (Moderat) |
| **Surabaya** | 108,61 | +2,41% | +0,16% | +0,04% | -0,06% | 0,26 pp | +3,20 | 2,8% | Stabil (Moderat) |
| **Manado** | 113,05 | +0,66% | +0,15% | -0,12% | +0,03% | 0,16 pp | +13,84 | 22,2% | Stabil (Moderat) |
| **Bandar Lampung** | 105,63 | +4,20% | +0,15% | +0,15% | +0,04% | 0,62 pp | -0,37 | **51,4%** | Stabil (Moderat) |
| **Palembang** | 108,62 | +4,01% | +0,06% | 0,00% | +0,26% | 0,22 pp | +1,23 | 22,2% | Stabil (Moderat) |
| **Yogyakarta** | 114,92 | +5,80% | **-0,05%** | +0,41% | +0,87% | 0,52 pp | +4,72 | 2,8% | **Terkontraksi** |

**Temuan Utama dari Indikator Turunan:**
1. **Dominasi Segmen Rumah Kecil/Sederhana:** Pada 15 dari 17 kota, `index(KECIL) > index(BESAR)` di `2026Q3`, dengan spread paling lebar di **Batam (`+24,91` poin)**, **Padang (`+19,14`)**, **Medan (`+17,83`)**, dan **Banjarmasin (`+15,91`)**. Ini mengindikasikan tekanan harga di segmen hunian terjangkau meningkat lebih cepat dibanding segmen mewah sejak 2018.
2. **Stabilitas vs Volatilitas:** **Semarang** (`std 0,08 pp`, `carried_forward 1,4%`) dan **Makassar** (`std 0,16 pp`, `4,2%`) merupakan seri paling stabil dan paling bersih observasinya; sebaliknya **Pekanbaru** (`std 1,00 pp`), **Batam** (`0,72 pp`), dan **Pontianak** (`0,71 pp`) paling dinamis.
3. **Kewaspadaan Kualitas Data:** **Bandar Lampung (`51,4%`)** dan **Samarinda (`50,0%` + anomali rebase 2002→2018)** memiliki separuh observasi berupa `carried_forward` lintas tipe bangunan — wajib diberi penanda transparan di UI.

---

### 3.2 Matriks 4 Kuadran Kebijakan Hunian (`POL-04`, 38 Provinsi, Tahun 2026)

Ambang median 38 provinsi (2026): **`backlog_1 = 10,88%`** dan **`backlog_2 = 24,80%`**.

| Kuadran Kebijakan | Kriteria | Jumlah | Daftar Provinsi | Fokus Intervensi Kebijakan |
|---|---|---:|---|---|
| **Q1 — Tekanan Ganda** | `backlog_1 ≥ 10,88%` & `backlog_2 ≥ 24,80%` | **10** | DKI Jakarta, Kep. Riau, Papua, Papua Selatan, Jawa Barat, Sumatera Selatan, Papua Barat, Kalimantan Tengah, Kalimantan Selatan, Papua Barat Daya | Kombinasi pembiayaan kepemilikan (FLPP/Tapera) **dan** program peningkatan kualitas rumah (BSPS/RTLH). |
| **Q2 — Tekanan Kepemilikan Urban** | `backlog_1 ≥ 10,88%` & `backlog_2 < 24,80%` | **9** | Sumatera Barat, Sumatera Utara, Riau, Kalimantan Timur, Kalimantan Utara, Sulawesi Utara, DI Yogyakarta, Aceh, Gorontalo | Skema keterjangkauan kepemilikan, hunian vertikal/sewa terjangkau di kawasan perkotaan. |
| **Q3 — Tekanan Kualitas Hunian** | `backlog_1 < 10,88%` & `backlog_2 ≥ 24,80%` | **9** | Sulawesi Tengah, Jambi, Bengkulu, Kep. Bangka Belitung, Papua Tengah, NTT, Lampung, Sulawesi Barat, Papua Pegunungan | Prioritas renovasi/perbaikan kelayakan fisik, sanitasi, dan luas lantai (bukan sekadar bangun unit baru). |
| **Q4 — Relatif Terkendali** | `backlog_1 < 10,88%` & `backlog_2 < 24,80%` | **10** | Banten, Maluku, Bali, Sulawesi Selatan, Jawa Tengah, Jawa Timur, NTB, Kalimantan Barat, Sulawesi Tenggara, Maluku Utara | Pemeliharaan pasokan seimbang *(tetap pantau volume absolut besar di Jateng/Jatim/Banten)*. |

---

## 4. Matriks Kepatuhan KPI & Daftar KPI Terlarang

| KPI / Praktik yang DILARANG | Alasan Kontrak Data | Alternatif Sah yang Dipakai di Dashboard |
|---|---|---|
| Harga rumah dalam Rupiah (`Rp/m²` atau `Rp/unit`) | Tidak ada data harga nominal di repo | **Indeks Harga Properti Primer (`2018=100`)** |
| Rata-rata / jumlah `index_value` antar kota | Indeks tidak additive | Tampilkan **per kota** (ranking/bar/small-multiple) atau seri resmi `NASIONAL` |
| Pertumbuhan harga nasional (`area='NASIONAL'` dari `gold_price_growth`) | Tidak tersedia di tabel `gold_price_growth` | Tampilkan pertumbuhan per 17 kota + `GABUNGAN 18 KOTA` / `JABODEBEK-BANTEN` berlabel agregat |
| Penjumlahan `backlog_1 + backlog_2` | Dua definisi indikator berbeda & berpotensi tumpang tindih | **Tab/layer terpisah** + **Matriks 4 Kuadran 2D (`POL-04`)** |
| Mengubah 36 baris `NULL` pada `backlog_1` menjadi `0` | Nilai sumber hilang (`NA`/`dash`), bukan nol | Tampilkan sebagai **"Data tidak tersedia (NULL)"** + penyebut cakupan (`496/514`) |
| Menyebut `total_units_recorded` Tapera sebagai **"Stok / Unit Belum Terjual"** | `is_stock_snapshot=False`, catatan status administratif | Gunakan **`Jumlah Proyek dengan Status Tercatat`** + tampilkan `state_as_of` & `% is_stale` |
| Rasio `Backlog ÷ Unit Tapera` | Satuan tidak kompatibel (rumah tangga vs rekaman proyek) | Tampilkan berdampingan sebagai konteks wilayah terpisah tanpa pembagian rasio |
| Menggabungkan `vintage=2025Q3` & `2026Q3` dalam satu grafik | Periode overlap muncul ganda & presisi berbeda | Filter wajib 1 `vintage` (default `2026Q3`) |

---

## 5. Temuan QA Baru pada Layer Gold (Untuk Koordinasi dengan Anggota 1)

Saat menghitung agregasi supply per provinsi pada `gold_supply_project_latest.parquet`, ditemukan bug pemetaan kode provinsi:
- Seluruh **461 proyek** dengan label `provinsi = 'KEPULAUAN RIAU'` (kode kabupaten `2101`, `2102`, `2171`, `2172`) tercatat memiliki **`province_code = '14'`** (kode Provinsi Riau), bukan `'21'`.
- Akibatnya, `GROUP BY province_code` langsung pada tabel supply menggabungkan Kepulauan Riau ke Riau (`1.468 + 461 = 1.929` proyek) dan membuat Kepulauan Riau tampak kosong (`NULL`).
- **Mitigasi wajib Anggota 2:** pada seluruh perhitungan dan visualisasi supply level provinsi, kode provinsi **wajib diturunkan melalui join `regency_code → dim_geo (geography_level='regency').province_code`** (aturan §3 #6 handoff), yang memulihkan cakupan penuh **38/38 provinsi** (`Riau = 1.468`, `Kep. Riau = 461`). Temuan ini perlu dilaporkan ke Anggota 1 untuk perbaikan di build Gold berikutnya.

---

## 6. Atribusi Sumber & Metadata Wajib di UI (Provenance)

Setiap halaman dashboard wajib menampilkan footer/tooltip provenance sesuai kontrak:
- **Bank Indonesia:** *"Sumber: Bank Indonesia, Survei Harga Properti Residensial (SHPR / IHPR Primer), vintage 2026Q3 (Basis 2018=100)."*
- **BPS:** *"Sumber: Badan Pusat Statistik (BPS), Statistik Perumahan 2026 & Tabel Statistik Perumahan (2023/2025/2026)."*
- **BP Tapera:** *"Sumber: BP Tapera, Data Supply Perumahan (SUP-001), status terakhir tercatat per proyek (bukan stok), lisensi CC-BY-4.0."*
- **Status Governance:** Tampilkan indikator informasi kecil untuk tabel berstatus `provisional_pending_*` (`gold_price_growth`, `gold_housing_backlog`, `gold_supply_project_latest`).
