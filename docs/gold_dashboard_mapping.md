# Gold Dashboard Mapping

Status: **DESIGN ONLY**.
Lima konsumen: dashboard publik, perbandingan harga regional, input peramalan, konteks hunian,
insights pengembang.

Aturan label yang berlaku di semua view (dari `gold_quality_rules.md` §M-01..M-14):
- Indeks ditulis "Indeks (2018=100)", bukan "Harga".
- Rekaman Tapera ditulis "Jumlah rekaman status unit", bukan "Stok"/"Unit belum terjual".
- Status terakhir ditulis "Status terakhir yang tercatat per … (per {tanggal})", bukan "Stok".
- Backlog ditulis "Backlog {1|2} — {kabupaten/kota}" dengan cakupan per tipe: **`514 of 514` untuk kedua tipe** (remediasi Silver v3, 2026-11-18; `backlog_1` sebelumnya 499/514 karena 15 wilayah tanpa nilai sumber). Cakupan **nilai**, bukan cakupan baris: 21 baris wilayah sumber dengan celah nilai (15 tanpa nilai + 6 parsial) = 36 baris fact NULL, semuanya `backlog_1` → wajib ditandai, tidak boleh dihitung sebagai 0 (`docs/gold_open_decisions.md` §2.7).
- Setiap angka yang berasal dari sumber yang tidak seragam wajib menampilkan cakupan dan
  `vintage` di tooltip.

---

## 1. Dashboard Publik

**Tujuan.** Gambaran makro pasar perumahan Indonesia yang jujur: arah harga, skala backlog,
kondisipermalinkhousing, dan konteks sosio-ekonomi.

| Panel | Tabel Gold | Filter | Ukuran | Catatan wajib |
|---|---|---|---|---|
| **Indeks harga nasional** | `gold_price_index` | `area='NASIONAL'`, `building_type='TOTAL'`, `vintage` | garis waktu triwulan | label "Indeks Harga Properti Primer Nasional (2018=100)"; sertakan slider `vintage` |
| **Pertumbuhan harga** | `gold_price_growth` | `area='NASIONAL'` **tidak tersedia** | — | **Pertumbuhan nasional tidak ada di Silver.** Ganti dengan `building_type='TOTAL'` per 17 kota, atau tampilkan indeks. Jangan karang agregat |
| **Skala backlog nasional** | `gold_housing_backlog` | `geography_level='province'`, `is_national_aggregate=true` | kartu angka + tabel provinsi | angkanational hanya tersedia di level `province` dengan nama `Indonesia`; pakai `is_national_aggregate` |
| **Cakupan backlog per wilayah** | `gold_housing_backlog` | `geography_level='regency'` | peta kalender | tampilkan cakupan **per tipe** dari `coverage_note` (kedua tipe: 514/514 wilayah; 21 baris wilayah dengan celah nilai → 36 baris NULL, hanya `backlog_1`); dua peta terpisah (backlog 1 & 2), bukan satu |
| **Kondisi permukiman** | `gold_housing_condition` | `indicator_code='hunian_layak'` | peta provinsi (39) | hanya 39 provinsi yang punya data; tulis "Provinsi" di judul |
| **Kualitas decency** | `gold_housing_condition` | `indicator_code='luas_lantai_ge7_2'` | peta kab/kota (514) |Resolution tinggi; sediakan toggle kab/kota |
| **Pengeluaran per kapita** | `gold_socioeconomic` | `indicator_code='pengeluaran_per_kapita'` | peta province | data 2026; jangan digabung dengan indikator 2023 |
| **Status kepemilikan** | `gold_socioeconomic` | `indicator_code='proporsi_milik_dan_sewa'` | peta province | data 2023, hanya 34 provinsi; **tampilkan tahun di judul** |
| **Rekaman status suicides Tapera** | `gold_supply_province_monthly` | filter bulan | garis waktu | label "Jumlah rekaman status unit (bukan stok)"; **jangan** menjumlahkan lintas bulan tanpa label eksplisit |
| **Proyek per provinsi** | `gold_supply_province_latest` | — | kartu | label "Proyek dengan status terakhir yang tercatat"; sertakan `state_as_of` karena berbeda antar provinsi |

**Yang TIDAK boleh ada di dashboard publik:**
- Harga absolut (Rp/m²).
- "Stok"/"unit belum terjual".
- Pertumbuhan harga nasional.
- Angka backlog tanpa penyebut cakupan.
- Angka yang menggabungkan BPS backlog (rumah tangga) dengan Tapera (unit).

---

## 2. Perbandingan Harga Regional

**Tujuan.** Membandingkan arah dan tingkat kenaikan harga properti antar kota.

| Komponen | Tabel Gold | Grain | Perilaku yang benar |
|---|---|---|---|
| Level indeks antar kota | `gold_price_index` | area × tipe × triwulan × vintage | **Jangan rata-rata indeks antar kota.** Tampilkan per kota (small multiple) atau tabel. Indeks bukan additive |
| Pertumbuhan antar kota | `gold_price_growth` | area × tipe × triwulan × vintage × tipe pertumbuhan | `qoq` dan `yoy` ditampilkan terpisah |
| Perbandingan dengan filter | `dim_geo` | — | hanya `join_eligible=true` (17 kota) |

**Cakupan temporal yang harus ditampilkan:** hanya 2022Q2 ke atas untuk kota. Jika seri
2018Q1–2025Q3 (nasional) ditampilkan berdampingan dengan kota, **harus** ada catatan
"sejarah panjang hanya tersedia untuk agregat nasional".

**Filter wajib di UI:** `vintage` (2025Q3 / 2026Q3), `building_type`, `growth_type`.

**Isu yang harus ditampilkan eksplisit (bukan disembunyikan):**
- `JABODEBEK-BANTEN` — multi-wilayah, tanpa kode wilayah. Tampilkan sebagai seri tersendiri
  dengan label "agregat multi-kota", jangan dipetakan ke satu kota.
- `GABUNGAN 18 KOTA` (index) — agregat, bukan Indonesia. Tampilkan sebagai "Agregat 18 kota".
- `GABUNGAN 16 KOTA` (growth) — **komposisi berbeda** dari `GABUNGAN 18 KOTA`. Jangan disandingkan
  dalam satu garis tanpa catatan.
- Anomali Samarinda (16 baris: `qoq` 2022Q3 + `yoy` 2023Q2): beri tanda pada titik data (⚠) dan tampilkan `anomaly_detail`.

**Seringan yang tidak boleh dilakukan:** menyatukan `gold_price_index` dan `gold_price_growth`
dalam satu join pada `area` (lihat `gold_join_matrix.md` §3).

---

## 3. Input Peramalan

**Tujuan.** Menyediakan deret waktu yang siap untuk model peramalan harga.

| Kebutuhan | Tabel Gold | Keterangan |
|---|---|---|
| Deret indeks per kota | `gold_price_index` | filter `vintage` tunggal (hanya satu revisi), `building_type='TOTAL'`, `join_eligible=true` |
| Deret pertumbuhan | `gold_price_growth` | `growth_type='yoy'` untuk model yang butuh bobot, `qoq` untuk momentum |
| Konteks makro | `gold_socioeconomic` | `pengeluaran_per_kapita` per provinsi, tahunan — **bukan** triwulanan, harus diinterpolasi sebagai covariate eksogen, bukan jadi target |
| Konteks supply | `gold_supply_province_monthly` | hanya bila model memakai **event count per bulan** (bukan stok). Label fitur: `jumlah rekaman status` |
| Kalender | `dim_period` | `period_type='quarter'` untuk BI; `'month'` untuk Tapera; `'annual'` untuk BPS |

**Aturan untuk peramalan:**
1. **Satu vintage per run.** Dua revisi data dalam satu deret waktu akan mengotori model.
   `vintage` harus difilter sebelum agregasi.
2. **Baris anomali dan `carried_forward` tidak boleh dihapus.** Ganti dengan fitur biner
   `is_carried_forward` / `has_anomaly` supaya model bisa memperlakukannya sendiri.
3. **Samarinda `qoq` 2022Q3 dan `yoy` 2023Q2** adalah satu-satunya titik dengan basis pertumbuhan berbeda (2002=100).
   Jika model dilatih termasuk titik ini, fitur `anomaly_flag` wajib menyertainya.
4. **Tidak boleh menyamakan frekuensi.** BPS tahunan tidak boleh masuk sebagai triwulan.
   Model harus punya blok input terpisah: `quarterly` (BI), `monthly` (Tapera), `annual` (BPS).
5. **Tidak boleh memakai Tapera sebagai prediktor stok.** Yang boleh hanya `event_records`,
   `projects`, dan status yang dihitung per bulan.
6. Cakupan antar kota tidak seragam (2022Q2+). Model harus dilatih pada window minimum
   2022Q2–2026Q3 agar semua kota punya panjang deret sama.

**Metrik yang tidak boleh jadi target peramalan:**
- Harga absolut (tidak ada).
- Stokpermalinkhousing (tidak ada).
- Backlog triwulanan (tidak ada).

---

## 4. Konteks Hunian

**Tujuan.** Menempelkan kualitas permukiman dan daya beli pada analisis harga.

| Panel | Tabel Gold | Join | Syarat |
|---|---|---|---|
| Backlog per wilayah | `gold_housing_backlog` | `dim_geo` via `geography_code` | `join_eligible=true` |
| Kondisi permukiman | `gold_housing_condition` | `dim_geo` via `geography_code` | `join_eligible=true`; **hanya** `observation_year=2025` |
| Pengeluaran per kapita | `gold_socioeconomic` | `dim_geo` via `geography_code` | `indicator_code='pengeluaran_per_kapita'`, `observation_year=2026` |
| Status kepemilikan | `gold_socioeconomic` | `dim_geo` via `geography_code` | `indicator_code='proporsi_milik_dan_sewa'`, `observation_year=2023` |

**Inflasi join yang harus dihindari:**
- `gold_housing_backlog` dan `gold_housing_condition` berbagi kunci
  `(geography_code, observation_year)` → join langsung memberi 514 × 2 baris. **Agregasi dulu**
  ke satu baris per (wilayah, tahun).
- `gold_housing_condition` punya 5 `indicator_code` → join tanpa filter `indicator_code`
  menggandakan baris 5×.
- `gold_socioeconomic` punya 2 indikator × 2 subcategory → wajib filter `indicator_code`.

**Perbandingan antarindikator hanya sah lewat label satuan:**
- `persen` (backlog, condition, kepemilikan) boleh dibandingkan.
- `ribu rupiah/orang/tahun` (pengeluaran) **tidak** boleh dijumlahkan atau dijumlahkan
  dengan persen.
- `ribu rumah tangga` (backlog) **tidak** boleh dijumlahkan dengan `unit` (Tapera).

**Plot yang berguna:**
- Peta backlog 1 vs backlog 2 per kab/kota (dua seri terpisah).
- Scatter `backlog_pct` (X) vs `pengeluaran_per_kapita` (Y) per provinsi, dengan ukuran titik
  = cakupan. Tabel backlog dan sosio-ekonomi tidak punya tahun yang sama (2025/2026 vs 2026)
  → label sumbu harus menyebut tahun masing-masing.
- Time-series backlog per provinsi (2025 vs 2026) — **hanya 2 titik**, jangan disebut tren.

---

## 5. Insights Pengembang

**Tujuan.** Memberi gambaran aktivitas pengembangan dan status proyek per pengembang/wilayah.

| Panel | Tabel Gold | Grain | Catatan |
|---|---|---|---|
| Portofolio per pengembang | `gold_supply_developer_latest` | pengembang × provinsi × tipe | tanpa kode wilayah; hanya untuk **label** |
| Proyek per provinsi | `gold_supply_province_latest` | provinsi × tipe | sertakan `state_as_of` |
| Proyek per kabupaten | `gold_supply_regency_latest` | kabupaten × tipe | 453 dari 514 kabupaten |
| Riwayat bulanan proyek | `gold_supply_project_event` | proyek × bulan × tipe | untuk analisis event, bukan stok |
| Sebaran tipe | `gold_supply_province_monthly` | provinsi × bulan × tipe | `tipe_rumah`: `tapak` / `susun` |

**Yang boleh ditampilkan:**
- `projects` (jumlah proyek) per wilayah — dengan label "proyek dengan status tercatat".
- `event_records` per bulan — dengan label "jumlah rekaman status".
- Distribusi `tipe_rumah`.
- `state_as_of` sebagai tanggal referensi (wajib, karena berbeda antar wilayah).

**Yang TIDAK boleh ditampilkan:**
- "Total unit dibangun" dari penjumlahan `Subsidi-*` + `Komersil-*` lintas bulan.
- "Unit tersedia"/"stok" dari `Komersil-Tersedia` atau `Subsidi-Ready` — ini status terakhir
  yang tercatat, bukan inventaris.
- Tren portofolio sebagai "pertumbuhan stok".
- "Backlogunicipan" → backlog adalah rumah tangga, proyek adalah unit.

**Masalah data yang harus jujur ditampilkan:**
- `state_as_of` berbeda antar provinsi (8 nilai di province_latest, 30 di regency_latest,
  76 di developer_latest). Menyamakan tanggal adalah **tidak** benar; tampilkan sebagai
  "per status tercatat terakhir (berbeda antar wilayah)".
- Cakupan kabupaten 453/514.
- 1 grup duplikat di `province_latest` dan 6 di `developer_latest` harus sudah dibersihkan
  sebelum dihitung.

---

## 6. Matriks Consumable → Tabel Gold

| Tabel Gold | Dashboard publik | Perbandingan harga | Peramalan | Konteks hunian | Insights pengembang |
|---|---|---|---|---|---|
| `gold_price_index` | ya | ya | ya | — | — |
| `gold_price_growth` | sebagian (17 kota) | ya | ya | — | — |
| `gold_housing_backlog` | ya | — | covariate | ya | — |
| `gold_housing_condition` | ya | — | covariate | ya | — |
| `gold_socioeconomic` | ya | — | covariate | ya | — |
| `gold_supply_project_event` | — | — | ya (event count) | — | ya |
| `gold_supply_province_monthly` | ya | — | ya (event count) | — | ya |
| `gold_supply_province_latest` | ya | — | — | — | ya |
| `gold_supply_regency_latest` | — | — | — | — | ya |
| `gold_supply_developer_latest` | — | — | — | — | ya |
| `gold_geography_exceptions` | — | — | — | — | — (QA saja) |
| `dim_geo` | ya | ya | ya | ya | ya (label) |
| `dim_period` | ya | ya | ya | — | ya |

---

## 7. KPI yang Dilarang (konsolidasi)

| KPI | Alasan |
|---|---|
| Harga properti (Rp) | tidak ada data harga |
| Stok / unit belum terjual | rekaman administratif, bukan stok |
| Stok historis | tidak ada `unit_id` |
| Backlog dalam unit | satuan berbeda |
| Backlog triwulanan | sumber tahunan |
| Pertumbuhan harga nasional | tidak ada di Silver |
| Indeks & IHPP dalam satu sumbu | konstruktor & basis berbeda |
| Rata-rata indeks antar kota | indeks tidak additive |
| Rasio backlog ÷ unit Tapera | satuan & semantik tidak kompatibel |
| Angka cakupan tersembunyi | harus tampil sebagai pembilang/penyebut |
