# Laporan Tahap 2 — Eksplorasi & Analisis Data (EDA) Layer Gold

- **Peran:** Anggota 2 — Data Analyst & Frontend Developer
- **Tanggal:** 2026-12-01
- **Status:** Selesai
- **Artefak Kode & Data:** [analysis/eda_gold_layer.py](../../analysis/eda_gold_layer.py), [analysis/eda_summary.json](../../analysis/eda_summary.json)

---

## 1. Tujuan & Metodologi EDA

Tahap 2 bertujuan memetakan karakteristik, distribusi, tren, anomali, cakupan wilayah, serta integritas relasi dari **seluruh 10 tabel Gold** agar spesifikasi indikator (Tahap 3) dan visualisasi dashboard (Tahap 4) sepenuhnya akurat dan berbasis bukti data.

Seluruh perhitungan dilakukan secara *reproducible* melalui skrip [analysis/eda_gold_layer.py](../../analysis/eda_gold_layer.py) dengan mematuhi aturan keras kontrak data (`docs/anggota_2_data_handoff.md` §3 & §6):
- Tidak menjumlahkan atau merata-ratakan `index_value` lintas kota.
- Tidak mencampurkan `vintage=2025Q3` dan `vintage=2026Q3`.
- Memisahkan `backlog_1` dan `backlog_2`, serta tidak mengganti `NULL` menjadi `0`.
- Memperlakukan `gold_supply_project_latest` sebagai **status terakhir tercatat per proyek** (bukan stok rumah).
- Memfilter nilai `NULL` dan `is_official_code=True` sebelum melakukan join ke `dim_geo`.

---

## 2. Profil Dimensi & Karantina Data

### 2.1 `dim_geo` (3.235 baris) & `dim_period` (117 baris)

| Level Geografi (`dim_geo`) | Jumlah Baris | Kode Resmi (`is_official_code`) | `join_eligible` | `geography_code` NULL |
|---|---:|---:|---:|---:|
| `national` | 1 | 1 | 1 | 0 |
| `province` | 38 | 38 | 38 | 0 |
| `regency` | 514 | 514 | 514 | 0 |
| `district` | 2.682 | 0 | 0 | 2.682 |
| **Total** | **3.235** | **553** | **553** | **2.682** |

* **Cakupan Periode (`dim_period`):**
  * `quarter` (Bank Indonesia): **35 triwulan** (`2018Q1` – `2026Q3`)
  * `month` (BP Tapera): **78 bulan** (`2020-06` – `2026-11`)
  * `annual` (BPS): **4 tahun** (`2019`, `2023`, `2025`, `2026`)
* **`dim_wilayah_successor` (32 baris):** seluruhnya `join_eligible=False` (26 `ganti_kode`, 3 `label_pemendekan`, 2 `ganti_nama_gabungan_tanpa_kode_terpisah`, 1 `ganti_nama_metadata_saja`). Hanya sebagai metadata referensi, tidak dipakai untuk join.

### 2.2 Karantina Data (`gold_geography_exceptions` — 13 kelompok, 833 baris terdampak)

| Tabel Sumber | Jenis Exception | Wilayah / Label | Baris Terdampak |
|---|---|---|---:|
| `gold_housing_backlog` | `unmapped_truncated_source_label` | Kab. Bolaang Mongondow (16), Kab. Ogan Komering Ulu (12) | 28 |
| `gold_housing_backlog` | `unmapped_vintage_2026_renamed` | Kab. Kepulauan Tanimbar (4), Kab. Pasangkayu (4) | 8 |
| `gold_housing_condition` | `settlement_type_not_mappable` | Perdesaan / Perkotaan / Perkotaan + Perdesaan (2019) | 3 |
| `gold_price_index` | `aggregate_label_fragment` & `ambiguous_multi_region` | GABUNGAN 18 KOTA (128), JABODEBEK-BANTEN (128) | 256 |
| `gold_price_growth` | `aggregate_label_fragment` & `ambiguous_multi_region` | GABUNGAN 18 KOTA (256), JABODEBEK-BANTEN (256) | 512 |
| `gold_price_growth` | `known_source_anomaly` | SAMARINDA (2022Q3 QoQ & 2023Q2 YoY; 2 vintage × 4 tipe) | 16 |
| `gold_supply_project_latest` | `unmatched_geography` | KAB PASANGKAYU (9), KAB KEPULAUAN TANIMBAR (1) | 10 |

---

## 3. Domain 1 — Indeks & Pertumbuhan Harga Properti Primer (Bank Indonesia)

### 3.1 Struktur Vintage & Cakupan Seri
- Terdapat **2 vintage** tumpang tindih: `2025Q3` (1.188 baris index; 2.128 baris growth) dan `2026Q3` (1.492 baris index; 2.736 baris growth).
- Pada `vintage=2026Q3`, tersedia **17 kota resmi** (`series_type='city'`, seluruhnya konsisten mencakup **18 triwulan** `2022Q2–2026Q3` × 4 tipe bangunan = 1.224 baris), ditambah 2 agregat multi-kota (`GABUNGAN 18 KOTA`, `JABODEBEK-BANTEN`) dan 1 agregat nasional (`NASIONAL` — hanya ada di `gold_price_index`, **tidak ada di `gold_price_growth`**).
- Rentang waktu seri `NASIONAL` (`building_type='TOTAL'`):
  - `vintage=2025Q3`: `2018Q1 – 2025Q3` (31 triwulan).
  - `vintage=2026Q3`: `2019Q1 – 2026Q3` (31 triwulan).
- Terdapat perbedaan presisi pembulatan antar vintage pada periode overlap (mis. `NASIONAL TOTAL 2025Q3`: `110,3649` di vintage `2025Q3` vs `110,36` di vintage `2026Q3`).

### 3.2 Tren Nasional (`NASIONAL`, `vintage=2026Q3`, Basis `2018=100`)
- Indeks `TOTAL` nasional bergerak naik konsisten dari **100,94** (`2019Q1`) menjadi **111,02** (`2026Q3`), atau kenaikan kumulatif **+9,99%** dalam 7,5 tahun.
- Snapshot Q3 tahunan (`TOTAL`): `2019Q3=101,46` → `2020Q3=102,74` → `2021Q3=103,79` → `2022Q3=105,80` → `2023Q3=107,87` → `2024Q3=109,44` → `2025Q3=110,36` → `2026Q3=111,02`.
- Berdasarkan tipe bangunan pada **`2026Q3`** (`NASIONAL`):
  - **Rumah tipe menengah (`MENENGAH`):** `114,15` (tertinggi)
  - **Rumah tipe kecil/sederhana (`KECIL`):** `114,14`
  - **Gabungan semua tipe (`TOTAL`):** `111,02`
  - **Rumah tipe besar (`BESAR`):** `108,50` (paling lambat naik dibanding basis 2018)
- Nilai agregat multi-kota pada `2026Q3` (`TOTAL`): `GABUNGAN 18 KOTA = 111,02`, `JABODEBEK-BANTEN = 110,59`.

### 3.3 Peringkat 17 Kota BI pada `2026Q3` (`TOTAL`, `vintage=2026Q3`)

| Kategori | Kota Teratas (Top 5) | Kota Terbawah (Bottom 5) |
|---|---|---|
| **Level Indeks (`2018=100`)** | 1. **Pontianak** (`121,97`)<br>2. **Pekanbaru** (`120,09`)<br>3. **Medan** (`117,91`)<br>4. **Yogyakarta** (`114,92`)<br>5. **Manado** (`113,05`) | 13. **Surabaya** (`108,61`)<br>14. **Balikpapan** (`107,65`)<br>15. **Denpasar** (`106,48`)<br>16. **Semarang** (`106,47`)<br>17. **Bandar Lampung** (`105,63`) |
| **Pertumbuhan YoY (`%`)** | 1. **Pekanbaru** (`+3,64%`)<br>2. **Batam** (`+1,96%`)<br>3. **Medan** (`+1,57%`)<br>4. **Banjarmasin** (`+1,54%`)<br>5. **Pontianak** (`+1,49%`) | 13. **Surabaya** (`+0,16%`)<br>14. **Bandar Lampung** (`+0,15%`, *carried_forward*)<br>15. **Manado** (`+0,15%`)<br>16. **Palembang** (`+0,06%`)<br>17. **Yogyakarta** (`-0,05%`) |
| **Pertumbuhan QoQ (`%`)** | 1. **Pontianak** (`+1,01%`)<br>2. **Samarinda** (`+0,67%`)<br>3. **Denpasar** (`+0,41%`)<br>4. **Yogyakarta** (`+0,41%`)<br>5. **Pekanbaru** (`+0,39%`) | 13. **Balikpapan** (`+0,07%`)<br>14. **Surabaya** (`+0,04%`)<br>15. **Palembang** (`0,00%`)<br>16. **Padang** (`-0,03%`)<br>17. **Manado** (`-0,12%`) |

> **Insight pasar utama:** Kenaikan indeks primer paling tinggi dibanding basis 2018 justru didominasi kota-kota di luar Jawa (Pontianak, Pekanbaru, Medan, Batam, Manado), sementara kota besar di Jawa seperti Surabaya (`108,61`; YoY `+0,16%`) dan Semarang (`106,47`; YoY `+0,64%`) bergerak lebih landai. Yogyakarta memiliki level indeks tinggi (`114,92`), namun mengalami perlambatan YoY tipis (`-0,05%`) meski mulai rebound QoQ (`+0,41%`) pada `2026Q3`.

### 3.4 Isu Kualitas Data Harga yang Wajib Ditandai di Dashboard
1. **16 baris anomali Samarinda (`anomaly_flag='anomaly_rebase_2002_2018'`):** seluruhnya memiliki `is_forecasting_eligible=False` (terjadi pada `2022Q3` QoQ dan `2023Q2` YoY di 4 tipe bangunan × 2 vintage). Wajib diberi badge peringatan (`⚠`) saat grafik Samarinda ditampilkan.
2. **Baris `qc_flag='carried_forward'` (nilai identik triwulan sebelumnya):**
   - Pada `gold_price_index` vintage `2026Q3`, terdapat **253 baris** `carried_forward` (17,0% dari 1.492 baris), paling banyak di **Bandar Lampung (37)**, **Samarinda (36)**, **Pekanbaru (27)**, dan **Medan (24)**. Bahkan Palembang `TOTAL 2026Q3` berstatus `carried_forward`.
   - Pada `gold_price_growth` vintage `2026Q3`, terdapat **125 baris** `carried_forward`.
3. **Published vs Recomputed Growth:** `growth_value_pct` (publikasi BI) lengkap 0 NULL, sedangkan `growth_recomputed_pct` bernilai NULL pada 1.292 baris (26,6%) dan memiliki selisih `delta_pp != 0` pada 2.825 baris. Dashboard menggunakan `growth_value_pct` sebagai angka utama.

---

## 4. Domain 2 — Backlog Perumahan (BPS)

### 4.1 Angka Agregat Nasional (`is_national_aggregate=True`)

| Tipe Backlog | Definisi Singkat | 2025 (%) | 2025 (Ribu RT) | 2026 (%) | 2026 (Ribu RT) | Perubahan 2025→2026 |
|---|---|---:|---:|---:|---:|---|
| **`backlog_1`** | Rumah tangga tinggal di rumah bukan milik sendiri | 13,00% | 9.637,16 | **12,39%** | **9.289,05** | `-0,61 pp` (`-348,11` ribu RT) |
| **`backlog_2`** | Pemilik rumah tidak layak huni | 25,33% | 18.771,91 | **24,03%** | **18.009,15** | `-1,30 pp` (`-762,76` ribu RT) |

*(Catatan: hanya tersedia 2 titik tahun — 2025 & 2026 — sehingga disebut perbandingan antar-tahun, bukan tren jangka panjang.)*

### 4.2 Sebaran 38 Provinsi & 514 Kabupaten/Kota (Tahun 2026)

**A. `backlog_1` (Kepemilikan / Hunian Bukan Milik Sendiri):**
- **38 Provinsi:** median `10,88%` (rentang `1,39% – 39,36%`).
  - **Tertinggi secara persentase:** DKI Jakarta (`39,36%` / 1.160,26 ribu RT), Sumatera Barat (`23,82%`), Sumatera Utara (`23,62%`), Kep. Riau (`21,29%`), Riau (`17,88%`).
  - **Terbesar secara volume (ribu RT):** Jawa Barat (`2.025,12` ribu RT / `14,21%`), DKI Jakarta (`1.160,26`), Sumatera Utara (`911,78`), Jawa Timur (`829,08`), Jawa Tengah (`738,53`).
- **514 Kabupaten/Kota:** **496 valid, 18 NULL** pada 2026 (+ 18 NULL pada 2025 = **36 baris NULL** total; hanya terjadi di `backlog_1`). Median `7,40%` (IQR `4,64% – 15,00%`).
  - Persentase tertinggi: **Kota Bukittinggi** (`55,79%`), **Kota Jakarta Pusat** (`53,24%`), **Kota Sibolga** (`50,35%`), **Kota Yogyakarta** (`41,00%`), **Kota Medan** (`40,03%`).
  - Volume terbesar: **Kota Jakarta Timur** (`322,14` ribu RT), **Kota Bandung** (`270,65`), **Kota Jakarta Barat** (`256,49`), **Kota Jakarta Selatan** (`239,33`), **Kota Medan** (`231,75`).

**B. `backlog_2` (Ketidaklayakan Hunian):**
- **38 Provinsi:** median `24,80%` (rentang `7,92% – 91,76%`).
  - **Tertinggi secara persentase:** Papua Pegunungan (`91,76%`), Papua Tengah (`63,66%`), Kep. Bangka Belitung (`59,27%`), Papua Selatan (`45,07%`), Bengkulu (`36,27%`).
  - **Terendah secara persentase:** DI Yogyakarta (`7,92%`), Bali (`8,34%`), Riau (`14,99%`), Kalimantan Timur (`15,46%`).
  - **Terbesar secara volume (ribu RT):** **Jawa Barat** (`4.527,67` ribu RT / `31,77%`), Jawa Timur (`2.126,42`), Jawa Tengah (`2.018,36`), DKI Jakarta (`821,84`), Banten (`800,75`).
- **514 Kabupaten/Kota:** **514 valid, 0 NULL**. Median `23,43%` (IQR `14,14% – 35,52%`).
  - Persentase tertinggi: **Kab. Lanny Jaya** (`99,54%`), **Kab. Nduga** (`99,48%`), **Kab. Puncak** (`99,17%`), **Kab. Mamberamo Tengah** (`99,12%`), **Kab. Tolikara** (`96,63%`).
  - Volume terbesar: **Kab. Bogor** (`737,69` ribu RT), **Kab. Garut** (`381,87`), **Kab. Sukabumi** (`375,17`), **Kab. Cianjur** (`364,90`), **Kab. Bandung** (`328,43`).

> **Insight kebijakan penting:** `backlog_1` terkonsentrasi pada **kota-kota urban padat** (Jakarta, Bandung, Medan, Yogyakarta, Bukittinggi), sedangkan `backlog_2` memiliki persentase paling ekstrem di **Papua** dan volume absolut paling besar di **kabupaten padat Jawa Barat**. Keduanya menggambarkan masalah yang sangat berbeda sehingga wajib dipisah dan dilengkapi toggle satuan (`%` vs `Ribu Rumah Tangga`).

---

## 5. Domain 3 — Kondisi Perumahan (BPS)

Tabel `gold_housing_condition` (1.148 baris) memuat **5 indikator** (seluruhnya dalam satuan `persen`):

| Indikator | Tahun | Cakupan Level | Nasional (%) | Rentang Wilayah (Min – Median – Max) |
|---|---|---|---:|---|
| `hunian_layak` | 2025 | National (1), Province (38), Regency (514) | **68,40%** | Provinsi: `9,53% – 68,60% – 88,31%`<br>Kab/Kota: `0,00% – 70,31% – 98,41%` |
| `luas_lantai_ge7_2` | 2025 | Regency (514) | — | Kab/Kota: `45,01% – 95,40% – 100,00%` |
| `sanitasi_layak` | 2025 | National (1), Province (38) | **85,37%** | Provinsi: `16,34% – 85,99% – 98,20%` |
| `status_kepemilikan_milik_sendiri` | 2025 | National (1), Province (38) | **85,07%** | Provinsi: `54,54% – 85,76% – 96,61%` |
| `air_minum_layak` | **2019** | `settlement_type` (3 baris, `is_outlier_year=True`) | — | Perdesaan `78,61%`, Gabungan `84,91%`, Perkotaan `93,32%` |

- **Provinsi dengan `hunian_layak` tertinggi (2025):** DI Yogyakarta (`88,31%`), Bali (`85,73%`), Riau (`80,22%`), Sulawesi Tenggara (`80,11%`), Sulawesi Selatan (`78,67%`).
- **Provinsi dengan `hunian_layak` terendah (2025):** Papua Pegunungan (`9,53%`), Papua Tengah (`30,95%`), Kep. Bangka Belitung (`33,13%`), DKI Jakarta (`37,71%`), Papua Selatan (`43,88%`).
- **Kab/Kota dengan `luas_lantai_ge7_2` terendah (2025):** Nduga (`45,01%`), Puncak Jaya (`49,85%`), Yahukimo (`52,88%`), Tolikara (`56,88%`), Asmat (`58,88%`).

---

## 6. Domain 4 — Sosioekonomi (BPS) & Analisis Lintas Indikator

Tabel `gold_socioeconomic` (623 baris, 0 NULL, 100% `join_eligible`) terbagi menjadi **2 panel berbeda tahun & satuan** yang tidak boleh digabung langsung:

1. **Panel `per_capita_expenditure` (`pengeluaran_per_kapita`, Tahun 2026, `ribu rupiah/orang/tahun`):**
   - **Nasional:** `Rp 13.368` ribu/orang/tahun.
   - **38 Provinsi:** median `12.406,5` | tertinggi: DKI Jakarta (`21.431`), DI Yogyakarta (`16.437`), Kep. Riau (`16.372`), Bali (`15.853`), Kaltim (`14.720`) | terendah: Papua Pegunungan (`6.002`), Papua Tengah (`8.209`), NTT (`9.038`), Papua Barat Daya (`9.282`), Papua Barat (`9.436`).
   - **514 Kab/Kota:** rentang `4.950 – 27.182` (median `12.183,5`).
2. **Panel `ownership_share` (`proporsi_milik_dan_sewa`, Tahun 2023, `persen`, 34 Provinsi + Nasional):**
   - **Nasional (2023):** `Milik Sendiri = 84,79%`, `Sewa/Kontrak = 5,05%`.
   - **`Milik Sendiri` tertinggi:** Sulawesi Barat (`93,35%`), Lampung (`92,40%`), Kalimantan Barat (`91,43%`).
   - **`Sewa/Kontrak` tertinggi:** DKI Jakarta (`22,82%`), Kep. Riau (`16,35%`), Kalimantan Timur (`10,41%`), Sumatera Utara (`9,72%`), Kalimantan Utara (`9,63%`).

### Korelasi Eksploratif Lintas Indikator (Level Provinsi, `n = 38`)
*(Catatan: label tahun eksplisit dicantumkan untuk masing-masing indikator)*

| Pasangan Indikator | Korelasi Pearson ($r$) | Interpretasi Substantif |
|---|---:|---|
| Pengeluaran per Kapita (2026) vs **`backlog_1` (2026)** | **`+0,614`** | Provinsi berpendapatan/pengeluaran tinggi & urban justru memiliki proporsi rumah tangga belum memiliki rumah sendiri lebih tinggi (tekanan keterjangkauan & migrasi urban). |
| Pengeluaran per Kapita (2026) vs **`backlog_2` (2026)** | **`-0,491`** | Provinsi berpengeluaran lebih tinggi cenderung memiliki proporsi rumah tidak layak huni lebih rendah. |
| Pengeluaran per Kapita (2026) vs `hunian_layak` (2025) | **`+0,278`** | Arah positif moderat; pengecualian utama adalah DKI Jakarta (pengeluaran tertinggi, namun `hunian_layak` rendah di `37,71%` akibat kepadatan). |

---

## 7. Domain 5 — Status Terakhir Proyek Supply Perumahan (BP Tapera)

Tabel `gold_supply_project_latest` mencatat **34.470 proyek** dari **14.622 pengembang unik** di **37 provinsi** dan **454 dari 514 kabupaten/kota** berkode resmi (`88,3%` cakupan kabupaten/kota).

> **Peringatan semantik wajib:** seluruh angka di bawah adalah **jumlah proyek dengan status tercatat terakhir**, **BUKAN** stok rumah tersedia atau unit belum terjual (`is_stock_snapshot=False`).

- **Distribusi Tipe Rumah:** `tapak = 34.139` (**99,04%**) vs `susun = 331` (**0,96%**).
- **Distribusi Asosiasi (Top 5):** REI (`16.327`), APERSI (`8.112`), HIMPERRA (`4.151`), APERNAS (`1.370`), PI (`1.151`); sebanyak `475` baris bernilai `NULL`.
- **Kesegaran Data (`state_as_of`):**
  - Rentang `state_as_of` tersebar di **78 bulan berbeda** (`2020-06` s.d. `2026-11`), dengan puncak pencatatan di tahun `2026` (`16.777` proyek) dan `2024` (`10.292` proyek).
  - Status keusangan (`is_stale`, ambang 12 bulan): **18.109 segar (`52,5%`)** vs **16.361 stale (`47,5%`)**, median umur `age_months = 11` bulan.
  - Oleh karena itu, dashboard wajib menyediakan filter `is_stale` / `state_year` dan selalu menampilkan informasi `state_as_of`.
- **Kualitas Geografi & Grain:**
  - `regency_code_source`: `34.446` dari `silver_fact` + `24` dari `gold_validated_mapping` (Kab. Kotabaru → `6302`).
  - `10` baris `regency_code=NULL` (Kab. Pasangkayu: 9, Kab. Kepulauan Tanimbar: 1) dikecualikan dari agregasi kabupaten.
  - Terdapat `1.040` baris dengan `is_duplicate_grain=True` yang perlu diberi catatan/tooltip transparansi data.
- **Top 5 Provinsi berdasarkan Jumlah Proyek Tercatat:**
  1. Jawa Barat (`5.005` proyek; `2.576` pengembang; `2.073` stale)
  2. Jawa Timur (`3.140` proyek; `1.418` pengembang)
  3. Jawa Tengah (`2.865` proyek; `1.248` pengembang)
  4. Sulawesi Selatan (`2.344` proyek; `997` pengembang)
  5. Sumatera Utara (`2.259` proyek; `902` pengembang)
- **Top 5 Kabupaten/Kota berdasarkan Jumlah Proyek Tercatat:** Kab. Deli Serdang (`867`), Kab. Bekasi (`866`), Kab. Kubu Raya (`832`), Kota Palembang (`809`), Kab. Bogor (`728`).
- **Top 3 Pengembang berdasarkan Jumlah Proyek Tercatat:** Pembangunan Perumahan Nasional (`112` proyek di 24 provinsi), PT Jaya Real Property Tbk. (`81`), PT Martapura Griya Indah (`62`).

---

## 8. Verifikasi Integritas Join (Anti-Fanout)

Pengujian empiris dilakukan pada seluruh 6 tabel fact Gold terhadap `dim_geo` sesuai aturan §3 handoff (`is_official_code=True` & filter `notna()` sebelum `merge`):

| Tabel Fact | Kunci Join | Total Baris | Eligible Sebelum Join | Baris Sesudah Join | Fanout | Unmatched | Status |
|---|---|---:|---:|---:|---:|---:|---|
| `gold_price_index` | `geography_code` | 2.680 | 2.424 | 2.424 | 0 | 0 | **PASS** |
| `gold_price_growth` | `geography_code` | 4.864 | 4.352 | 4.352 | 0 | 0 | **PASS** |
| `gold_housing_backlog` | `geography_code` | 2.212 | 2.176 | 2.176 | 0 | 0 | **PASS** |
| `gold_housing_condition` | `geography_code` | 1.148 | 1.145 | 1.145 | 0 | 0 | **PASS** |
| `gold_socioeconomic` | `geography_code` | 623 | 623 | 623 | 0 | 0 | **PASS** |
| `gold_supply_project_latest` | `regency_code` | 34.470 | 34.460 | 34.460 | 0 | 0 | **PASS** |

- **Uji Negatif (Bukti Bahaya Join NULL):** melakukan `merge` langsung `gold_supply_project_latest` × `dim_geo` tanpa memfilter `NULL` menggandakan baris dari `34.470` menjadi **`61.280` (+26.810 baris fanout!)** akibat 10 baris `regency_code=NULL` cocok dengan 2.682 baris `district` berkode `NULL`.

---

## 9. Implikasi Langsung untuk Tahap 3 (Indikator & KPI) & Tahap 4 (Dashboard)

1. **Filter wajib pada modul Harga:** `vintage` (default `2026Q3`), `building_type` (default `TOTAL`), `growth_type` (`yoy` / `qoq`), serta pemisahan tegas antara 17 kota vs agregat multi-kota (`GABUNGAN 18 KOTA`, `JABODEBEK-BANTEN`) dan `NASIONAL`.
2. **Penanda kualitas visual:** badge `⚠ Anomali Rebase` pada titik Samarinda (`2022Q3` QoQ & `2023Q2` YoY) dan indikator visual untuk observasi `carried_forward`.
3. **Toggle satuan & pemisahan backlog:** modul Backlog wajib memisahkan tab/layer `backlog_1` dan `backlog_2`, menyediakan toggle `%` vs `Ribu Rumah Tangga`, dan menampilkan keterangan cakupan (`496/514` valid + `18 NULL` untuk `backlog_1` 2026; `514/514` untuk `backlog_2` 2026).
4. **Konteks lintas indikator yang jujur:** scatter plot `Pengeluaran per Kapita (2026)` vs `Backlog 1 / Backlog 2 (2026)` dan `Hunian Layak (2025)` menjadi salah satu visualisasi paling informatif karena secara visual menjelaskan polarisasi masalah hunian urban vs kualitas fisik daerah.
5. **Filter kesegaran data Supply Tapera:** sediakan toggle `Semua Proyek` vs `Aktif/Segar (< 12 bulan, is_stale=False)` serta label eksplisit *"Jumlah Proyek dengan Status Tercatat (Bukan Stok)"* beserta rentang `state_as_of`.

---

## 10. Visualisasi Hasil EDA (300 DPI — Siap Pakai untuk Laporan Bab 4)

Dihasilkan secara reproducible oleh [analysis/generate_eda_figures.py](../../analysis/generate_eda_figures.py) ke folder `docs/anggota_2/figures/`:

| No | Domain | Jenis Grafik | File Gambar | Fungsi di Laporan Bab 4 |
|---|---|---|---|---|
| 1 | Harga Properti Primer (BI) | Multi-Line Chart | [fig1_indeks_nasional_per_tipe.png](figures/fig1_indeks_nasional_per_tipe.png) | Membuktikan kenaikan konsisten Indeks Nasional (`+9,99%`) & segmen `KECIL`/`MENENGAH` melampaui `BESAR` |
| 2 | Harga Properti Primer (BI) | Dual Horizontal Bar Chart | [fig2_peringkat_17_kota_2026q3.png](figures/fig2_peringkat_17_kota_2026q3.png) | Membuktikan kota luar Jawa memimpin level indeks & YoY `2026Q3` + penanda `carried_forward` & anomali Samarinda |
| 3 | Sosioekonomi vs Backlog (BPS) | 2-Panel Scatter Plot | [fig3_korelasi_sosioekonomi_vs_backlog.png](figures/fig3_korelasi_sosioekonomi_vs_backlog.png) | Membuktikan polarisasi daya beli 2026 vs `backlog_1` ($r = +0{,}614$) dan `backlog_2` ($r = -0{,}491$) dengan label outlier |
| 4 | Backlog Perumahan (BPS) | Dual Horizontal Bar Chart | [fig4_backlog2_persen_vs_volume.png](figures/fig4_backlog2_persen_vs_volume.png) | Kontras Top 10 Provinsi `backlog_2` (2026) menurut `%` (Papua dominan) vs `Ribu RT` (Jawa dominan) |
| 5 | Supply Perumahan (BP Tapera) | Stacked Bar Chart | [fig5_supply_tapera_state_year_stale.png](figures/fig5_supply_tapera_state_year_stale.png) | Membuktikan sebaran tahun `state_as_of` (2020–2026) & 47,5% proyek stale (bukan stok rumah) |
