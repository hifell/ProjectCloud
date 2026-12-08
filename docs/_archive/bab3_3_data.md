# BAB III — Metodologi
## 3.3 Data

> **Catatan:** dokumen ini bahan mentah untuk diparafrase penulis. Cakupannya
> hanya sub-bab 3.3 (Data). Semua angka diverifikasi langsung terhadap repo
> `hifell/ProjectCloud` (commit `27613c6`, 1 Desember 2026) dan subscription
> Azure live. Sumber angka tiap tabel ada di bagian "Sumber Verifikasi" di
> akhir file.

---

### Sumber Data

Data berasal dari tiga lembaga resmi, masing-masing dengan karakter berbeda.
Pemilihan ketiganya bukan untuk mengisi tabel, melainkan karena masing-masing
menyediakan sudut pandang yang tidak bisa didapat dari yang lain: Bank Indonesia
mengukur pergerakan harga, BPS mengukur kondisi dan kebutuhan hunian, BP Tapera
mencatat perkembangan proyek.

#### Bank Indonesia — Survei Harga Properti Residensial (SHPR)

Penerbit data harga properti residensial primer. Bukan API, melainkan **arsip ZIP
berisi satu workbook Excel** dengan tiga sheet:

| Sheet | Isi | Ukuran workbook 2026Q3 |
|---|---|---|
| TABEL 1 | Indeks harga nasional per tipe bangunan | 104 baris × 39 kolom |
| TABEL 2 | Indeks harga per kota per tipe bangunan | 200 baris × 26 kolom |
| TABEL 3 | Pertumbuhan indeks QTQ dan YOY | 199 baris × 49 kolom |

Vintage 2026Q3 dan 2025Q3 diunduh terpisah; keduanya disimpan berdampingan.
Alasannya, file ZIP arsip 2025Q3 memuat periode 2018Q1–Q4 yang **tidak ada** di
vintage 2026Q3, sehingga menggabungkan keduanya tanpa filter akan menghasilkan
periode tumpang tindih.

Basis indeks 2018 = 100. Server `bi.go.id` memutus koneksi bila request memakai
HTTP/2 tanpa *user agent* browser, sehingga request dipaksa memakai HTTP/1.1
dan *user agent* tersebut. Ini ditemukan lewat pengujian langsung, bukan dari
dokumentasi.

#### BPS — Publikasi dan Statistik Tabel

Dua jalur pengambilan:

**Publikasi PDF** (4 file) melalui `webapi.bps.go.id`, dengan token unduhan
*session-scoped* dan cookie wajib. Token tidak pernah disimpan ke repo,
melainkan diperoleh ulang di setiap unduhan oleh `scripts/_bps_acquire.py`.

**Tabel statistik** (10 file) diambil dari payload JSON yang disematkan di
halaman HTML, bukan dari endpoint JSON terpisah. Bentuk kanonik yang dipakai
sebagai basis adalah
`https://www.bps.go.id/id/statistics-table/2/<id>/index.html` — bentuk tanpa
slug justru mengembalikan 404.

Sembilan tabel statistik yang dipakai, lengkap dengan volume dan cakupan:

| Tabel | Baris nilai | Cakupan geografi | Tahun | Unit |
|---|---|---|---|---|
| Hunian layak per kab/kota | 514 | kabupaten/kota | 2025 | Persen |
| Hunian layak per provinsi | 39 | provinsi | 2025 | Persen |
| Luas lantai ≥ 7,2 m² per kapita | 514 | kabupaten/kota | 2025 | Persen |
| Pengeluaran per kapita (metode baru) | 553 | kab/kota + provinsi | 2026 | — |
| Status kepemilikan milik sendiri | 39 | provinsi | 2025 | Persen |
| Proorsi milik vs sewa kontrak | 70 | provinsi × 2 status | 2023 | Persen |
| Akses layanan sanitasi layak | 39 | provinsi | 2025 | Persen |
| Akses air minum layak | 3 | 3 wilayah | 2019 | Persen |
| IHPP indeks harga properti | 3 | 3 wilayah | 2025 | Indeks (Maret 2019=100) |
| IHPP pertumbuhan YOY | 3 | 3 wilayah | 2025 | Persen |

Struktur tiap file JSON BPS seragam: `source_url`, `table_id_encoded`, `title`,
`unit`, `subject`, `note`, `vervar` (daftar wilayah), `tahun`, `datacontent`
(peta nilai), dan `last_update`.

**Batasan yang belum terpecahkan:** Web API BPS secara resmi memerlukan *API
key* yang belum dimiliki, sehingga jalur resmi itu belum dipakai dan seluruh BPS
diambil lewat jalur unduhan publik.

#### BP Tapera — Supply Proyek Perumahan

Penerbit data proyek perumahan. Bebas API. 14 file dalam 7 pasangan CSV + XLSX:

| Set | Isi | Baris | Kolom |
|---|---|---|---|
| sup-001 | Supply per perumahan | 274.825 | 18 |
| sup-002 | Supply per provinsi | 38 | 11 |
| sup-003 | Supply per kabupaten | 457 | 11 |
| sup-004 | Supply per asosiasi | 22 | 11 |
| sup-005 | Supply per pengembang | 14.625 | 11 |
| sup-006 | Supply per rumah | 273.679 | 12 |
| sup-007 | Supply per tipe rumah | 147 | 12 |

Kolom status pada tiap set: `Subsidi-Kavling`, `Subsidi-Pembangunan`,
`Subsidi-Dibooking`, `Subsidi-Ready`, `Subsidi-Terjual`, `Komersil`,
`Komersil-Pembangunan`, `Komersil-Dibooking`.

Sifat data Tapera **berbeda** dari dua sumber lain: BI dan BPS *immutable*
terhadap *vintage* tertentu, sedangkan Tapera *mutable* karena merekam kondisi
supply terkini yang berubah setiap rilis. Konsekuensinya, manifest checksum
diperbarui otomatis setiap unduhan Tapera sukses, sementara checksum BI dan
BPS tetap dijaga sebagai bukti integritas.

---

### Cara Perolehan Data

Seluruh akuisisi berjalan programatis lewat `scripts/download_datasets.py`.
Tidak ada file sumber yang diunduh manual.

Tiga lembaga yang harus ditangani berbeda:

| Aspek | Bank Indonesia | BPS | BP Tapera |
|---|---|---|---|
| Mekanisme | URL arsip ZIP per triwulan | Web API + token session | URL CSV/XLSX langsung |
| Autentikasi | Tidak | Token + cookie,Diambil ulang tiap unduhan | Tidak |
| Keterbatasan jaringan | Wajib HTTP/1.1 + user agent browser | Token session, tidak bisa disimpan | Tidak |
| Sifat data | Immutable per vintage | Immutable per publikasi | Mutable |
| Pemetaan URL | Langsung ke jadwal trigger | URL kanonik per tabel | Langsung |
| Format | ZIP berisi XLSX | PDF + JSON | CSV + XLSX |

Registri lengkap tiap sumber — nama, penyedia, URL laporan, URL data series,
format, lisensi, periode, frekuensi pembaruan, cakupan, basis indeks, metode
ingestion, dan status verifikasi — ada di `docs/Source_Registry.md`. Setiap
entri diberi penanda `VERIFIED` atau `UNVERIFIED`. Dua entri berstatus
`UNVERIFIED`: hak redistribusi SHPR, dan Web API BPS (karena membutuhkan *API
key*).

---

### Volume Data

Volume di tiap lapis, hasil build 1 Desember 2026:

| Lapis | Jumlah | Ukuran | Sifat |
|---|---|---|---|
| Bronze (`data/raw/`) | 33 file | 167 MB | Immutable, tidak pernah diubah |
| Processed (`data/processed/`) | 7 CSV turunan utama + 10 CSV BPS + 10 JSON metadata | — | Turunan, tidak di-commit |
| Silver (`data/silver/`) | 18 tabel Delta, 348.117 baris | 42 MB | Immutable |
| Gold (`data/gold/parquet/`) | 10 tabel Parquet, 49.394 baris | 4,9 MB | Immutable |
| Audit (`data/audit/`) | 6 berkas jejak audit utama | 4 MB | Ditulis ulang tiap run |
| Metadata (`data/metadata/`) | manifest 33 entri | — | Ditulis ulang tiap unduhan |

Rincian 10 tabel Gold:

| Tabel | Baris | Kolom | Ukuran (byte) |
|---|---|---|---|
| `gold_supply_project_latest` | 34.470 | 45 | 4.062.257 |
| `gold_price_growth` | 4.864 | 42 | 276.515 |
| `gold_housing_backlog` | 2.212 | 44 | 202.157 |
| `dim_geo` | 3.235 | 21 | 180.926 |
| `gold_price_index` | 2.680 | 34 | 128.849 |
| `gold_housing_condition` | 1.148 | 30 | 81.049 |
| `gold_socioeconomic` | 623 | 33 | 66.419 |
| `dim_wilayah_successor` | 32 | 16 | 14.205 |
| `dim_period` | 117 | 12 | 11.602 |
| `gold_geography_exceptions` | 13 | 10 | 9.032 |
| **Total** | **49.394** | | **5.033.011** |

---

### Struktur Data

#### 3.3.x Prinsip Struktur

Setiap tabel Gold punya tiga hal yang terkunci: **grain** (satu baris berarti
apa), **daftar kolom** lengkap dengan tipe dan provenance, dan **aturan
validasi** yang diuji otomatis oleh validator. Kontraknya ditulis di
`docs/gold_data_contracts.md`, `docs/gold_join_matrix.md`,
`docs/gold_quality_rules.md`, dan `docs/gold_final_data_dictionary.md`.

Struktur kolom di semua tabel Gold mengikuti pola yang sama — bagian ini adalah
kontrak yang berlaku seragam, bukan daftar per tabel:

| Kelompok kolom | Isi | Contoh |
|---|---|---|
| Kunci | Surrogate key + kunci baris sumber | `price_index_key`, `source_row_key` |
| Identitas wilayah | Kode, nama, status pencocokan | `geography_code`, `geography_name`, `geography_match_status` |
| Kelayakan join | Apakah baris boleh dipakai untuk join | `is_official_code`, `join_eligible` |
| Dimensi analisis | Periode, tipe bangunan, level geografi | `period`, `building_type`, `geography_level` |
| Nilai | Nilai inti + satuan + definisi indikator | `index_value`, `backlog_pct`, `value`, `unit` |
| Status mutu | Flag kualitas dan catatan | `qc_flag`, `qc_note`, `extraction_status` |
| Provenance | Tabel, file, institusi, publikasi, waktu ambil | `source_table`, `source_file`, `source_institution`, `source_publication`, `retrieved_at_utc` |
| Semantik metrik | Kelas metrik dan dasar perhitungannya | `metric_class`, `metric_basis`, `is_stock_snapshot` |
| Tata kelola | Status keputusan dan keputusan tertunda | `decision_status` |

#### 3.3.x Tabel Dimensi

**`dim_geo` (3.235 baris, 21 kolom)** — dimensi wilayah seragam untuk seluruh
Indonesia. Distribusi level: 2.682 kecamatan, 514 kabupaten/kota, 38 provinsi,
1 nasional. Status validasi: 2.678 `name_matched_no_official_code` (nama cocok,
sumber tidak punya kode resmi), 553 `verified` (cocok dengan kode resmi BPS),
4 `unmatched_code` (tidak terpetakan). Kolom `decision_status` seragam
`provisional_pending_D1f`.

**`dim_period` (117 baris, 12 kolom)** — dimensi waktu. Composition: 78 baris
bulanan, 35 triwulanan, 4 tahunan. Menyimpan `period_type`, `year`, `quarter`,
`quarter_label`, `month`, `period_label`, `period_index`, dan `is_period_end`.

**`dim_wilayah_successor` (32 baris, 16 kolom)** — pemetaan nama dan kode
wilayah lama ke yang baru. Rincian jenis perubahan: 26 `ganti_kode` (kode
berubah, tidak ada join ke kode lama), 3 `label_pemendekan` (nama dipersingkat,
kode tetap), 2 `ganti_nama_gabungan_tanpa_kode_terpisah`, dan 1
`ganti_nama_metadata_saja`. Tiap baris menyimpan `bukti_sumber`, `confidence`,
`status_terpetakan`, dan `dampak_join`.

#### 3.3.x Tabel Harga

**`gold_price_index` (2.680 baris, 34 kolom)** — indeks harga properti
residensial primer.

| Aspek | Nilai |
|---|---|
| Periode | 2018Q1 – 2026Q3 |
| Basis indeks | 2018 = 100 (`base_year` = 2018) |
| Segmen pasar | `primer` |
| Tipe indeks | `IHPR_Primer`, konstruktor Bank Indonesia |
| Vintage | `2026Q3` = 1.492 baris, `2025Q3` = 1.188 baris |
| Tipe bangunan | TOTAL, MENENGAH, BESAR, KECIL — masing-masing 670 baris |
| Jenis seri | `city` = 2.176, `multi_city_aggregate` = 256, `national` = 248 |
| Flag mutu | `ok` = 2.263, `carried_forward` = 417 |
| Semantik | `metric_class` = `index_level`, `metric_basis` = `index_value_base_year_2018`, `is_stock_snapshot` = false |

**17 kota** yang tercakup: BALIKPAPAN, BANDAR LAMPUNG, BANDUNG, BANJARMASIN,
BATAM, DENPASAR, MAKASSAR, MANODO, MEDAN, PADANG, PALEMBANG, PEKANBARU,
PONTIANAK, SAMARINDA, SEMARANG, SURABAYA, YOGYAKARTA.

**2 agregat multi-kota** yang **bukan entitas kota** dan tidak boleh
diperlakukan sebagai kota: `GABUNGAN 18 KOTA` (128 baris) dan
`JABODEBEK-BANTEN` (128 baris). Keduanya diidentifikasi lewat kolom `area`; pada
`GABUNGAN 18 KOTA` kolom `geography_name` diberi label tegas
`GABUNGAN 18 KOTA (agregat 18 kota - bukan wilayah)`, sedangkan pada
`JABODEBEK-BANTEN` kolom itu kosong karena tidak ada wilayah tunggal.

**`gold_price_growth` (4.864 baris, 42 kolom)** — pertumbuhan indeks, dengan
nilai QoQ dan YOY yang direkomputasi ulang dari `gold_price_index`.

| Aspek | Nilai |
|---|---|
| Jenis seri | `city` = 4.352, `multi_city_aggregate` = 512. Tidak ada `national` karena seri nasional tidak tersedia di sumber |
| Flag mutu | `ok` = 4.664, `carried_forward` = 184, `anomaly_rebase_2002_2018` = 16 |
| Status keputusan | `provisional_pending_D4` |

Aturan anomali (D4) dihitung algoritmik, bukan ditandai manual: nilai QoQ dan
YoY direkomputasi dengan ambang 0,05 poin persen. Hasilnya tepat 16 baris
anomali — seluruhnya di SAMARINDA (QoQ 2022Q3 dan YoY 2023Q2, 4 tipe bangunan ×
2 vintage). Baris-baris ini ditandai `is_forecasting_eligible=False` dan wajib
dibuang dari training model.

#### 3.3.x Tabel BPS

**`gold_housing_backlog` (2.212 baris, 44 kolom)** — backlog kepemilikan dan
kelayakan.

| Aspek | Nilai |
|---|---|
| Jenis backlog | `backlog_1` (kepemilikan) = 1.106, `backlog_2` (kelayakan) = 1.106 |
| Level geografi | `regency` = 2.056, `province` = 152, `national` = 4 |
| Tahun observasi | 2026 = 1.106, 2025 = 1.106 |
| Flag mutu | `ok` = 2.148, `source_value_missing` = 36, `ambiguous_truncated_source_name` = 28 |
| Semantik | `metric_class` = `housing_backlog_share`, `metric_basis` = `backlog_1_and_backlog_2_not_additive` |

**`backlog_1` dan `backlog_2` tidak boleh dijumlahkan** — keduanya mengukur hal
berbeda (kepemilikan vs kelayakan), dan penjumlahannya akan menghasilkan angka
yang tidak ada definisinya di sumber.

36 baris `NULL` pada `backlog_1` **bukan nol** — nilainya memang tidak tersedia
di sumber. Membacanya sebagai nol akan menghasilkan distorsi turunan. Karena itu
kolom status terpisah menyimpan `value_pct_status` dan
`households_thousand_status`, dengan rincian 2.176 `value`, 27
`missing_source_na`, dan 9 `missing_source_dash`.

Wilayah yang hilang dari ekstraksi PDF tidak diisi estimasi — 9 nama tercatat di
`backlog_missing_examples`, antara lain Bolaang Mongondow (4 varian),
Maluku Tenggara Barat, Mamuju Utara, dan Ogan Komering Ulu (3 varian).

**`gold_housing_condition` (1.148 baris, 30 kolom)** — kondisi perumahan.
Distribusi level: 1.028 regency, 114 province, 3 national, 3 settlement_type.
Semantik: `metric_class` = `housing_condition_indicator`, `metric_basis` =
`bps_survey_observation`.

**`gold_socioeconomic` (623 baris, 33 kolom)** — konteks sosial ekonomi.
Distribusi level: 514 regency, 106 province, 3 national. Semantik:
`metric_class` = `socioeconomic_indicator`, `metric_basis` =
`bps_panel_observation`. Tabel ini memakai `panel_id` dan `indicator_code`
sehingga satu indikator bisa dibaca lintas wilayah dan tahun.

#### 3.3.x Tabel Supply

**`gold_supply_project_latest` (34.470 baris, 45 kolom)** — tabel terbesar,
menyimpan **status terakhir tercatat per proyek**.

Kolom yang menentukan: `supply_project_latest_key`, `source_row_key`,
`state_source_row_id`, `perumahan`, `pengembang`, `asosiasi`, `provinsi`,
`province_code`, `kabupaten`, `regency_code`, `regency_code_source`,
`kecamatan`, `geography_mapping_status`, `is_official_code`, `join_eligible`,
`tipe_rumah`, `state_as_of`, `state_as_of_month`, `state_year`, `age_months`.

**Aturan semantik yang wajib dipatuhi:** kolom `metric_basis` berisi literal
`latest_recorded_state_not_stock` (terverifikasi: satu nilai unik di seluruh
tabel). Tabel ini **bukan stok rumah tersedia** dan tidak boleh dibagi terhadap
backlog rumah tangga. Sumber Tapera memang hanya mencatat status proyek, sehingga
membacanya sebagai stok menghasilkan kesimpulan yang salah.

Kolom `regency_code_source` membedakan asal nilai kode wilayah: pada build
terakhir seluruh 34.470 baris bernilai `silver_fact`, karena registry pemetaan
wilayah tervalidasi sudah masuk ke Silver sehingga seluruh kode wilayah berasal
dari Silver itu sendiri.

#### 3.3.x Tabel Karantina

**`gold_geography_exceptions` (13 baris, 10 kolom)** — karantina wilayah yang
belum terpetakan, dengan kolom `source_table`, `source_row_key`, `source_file`,
`exception_type`, `exception_reason`, `raw_region_name`, `raw_geography_code`,
`source_vintage`, `affected_row_count`, `exception_detected_at_utc`.

Tabel ini ada supaya tidak ada data yang hilang diam-diam. Setiap baris yang
gagal dipetakan dicatat dengan alasan dan buktinya, bukan dibuang.

---

### Catatan Interpretasi Data

Empat keterbatasan semantik yang melekat pada data dan harus dihormati saat
pembacaan. Semuanya sudah dikunci di kolom `metric_basis` dan
`is_stock_snapshot`, sehingga tidak bisa salah baca tanpa sengaja.

| Data | Yang sebenarnya | Yang bukan |
|---|---|---|
| IHPR | Indeks harga, basis 2018 = 100 | Harga nominal dalam rupiah |
| Backlog 1 dan 2 | Dua definisi berbeda, tidak dapat dijumlahkan | Satu angka backlog |
| Supply Tapera | Status terakhir per proyek | Stok rumah tersedia |
| `carried_forward` (417 + 184 baris) | Nilai yang di-*carry over* dari periode sebelumnya | Observasi baru |

Tiga hal tambahan yang sering jadi sumber kesalahan:

**Dua vintage tidak boleh digabung.** 256 baris `multi_city_aggregate` bukan
entitas kota, dan `GABUNGAN 18 KOTA` maupun `JABODEBEK-BANTEN` harus dikecualikan
dari analisis per-kota. Kolom `area` pada `gold_price_index` memuat 20 nilai
unik: 17 kota, `NASIONAL`, `JABODEBEK-BANTEN`, dan `GABUNGAN 18 KOTA`.

**`growth_recomputed_pct` tidak lengkap.** Pada panel kota vintage 2026Q3,
kolom ini NULL untuk 612 dari 2.448 baris (25%). Karena itu sebagai fitur utama
sebaiknya dipakai `growth_value_pct` (publikasi, lengkap).

**Semantik Already Recorded, bukan Stock.** Kolom `is_stock_snapshot` bernilai
`false` di seluruh tabel fact. Ini adalah pengaman agar tabel Gold tidak
pernah dipakai sebagai denominator pembanding stok.

---

### Sumber Verifikasi

#### Repo `hifell/ProjectCloud` (commit `27613c6`)

| Data | Sumber |
|---|---|
| 33 file raw + manifest 33 entri | `data/metadata/checksums.csv` |
| Sebaran file per lembaga | `data/raw/{bank_indonesia,bps,bp_tapera}/` |
| Ukuran Bronze | `du -sm data/raw` → 167 MB |
| Volume per set Tapera (274.825 / 38 / 457 / 22 / 14.625 / 273.679 / 147) | `data/raw/bp_tapera/*.csv` |
| Volume per tabel BPS (514 / 39 / 514 / 553 / 39 / 70 / 39 / 3 / 3) | `data/raw/bps/statistics_tables/*.json` (`datacontent`) |
| Struktur JSON BPS (`vervar`, `datacontent`, `tahun`, `unit`) | `data/raw/bps/statistics_tables/*.json` |
| Sheet dan ukuran workbook SHPR | `openpyxl` pada `shpr_series_2026Q3.xlsx` |
| Registri sumber + status lisensi | `docs/Source_Registry.md` |
| Baris, kolom, byte tabel Gold | `data/audit/gold/gold_build_audit.json` |
| Volume Silver per tabel | `_delta_log` versi terakhir tiap tabel |
| Distribusi `dim_geo`, `dim_period` | Query Parquet Gold |
| Distribusi flag mutu dan `decision_status` | Query Parquet Gold |
| 26/3/2/1 `jenis_perubahan` | `dim_wilayah_successor.parquet` |
| 9 wilayah hilang backlog | `data/audit/silver_bps_validation.json` (`backlog_missing_examples`) |
| Rincian status nilai backlog | `data/audit/silver_bps_validation.json` (`backlog_value_status_counts`) |
| Kamus data lengkap | `docs/gold_final_data_dictionary.md` |

#### Subscription Azure (verifikasi live 5 Desember 2026)

| Data | Perintah |
|---|---|
| 7 container | `az storage container list --account-name stgprojectcloud` |
| Isi container | `az storage blob list` → bronze 38, processed 33, metadata 13, silver 160, gold 11, audit 23 blob |
| Pemetaan container ke subfolder | `scripts/_cloud_lib.py`, `config/cloud.json` |
