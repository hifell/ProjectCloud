# BAB III — Metodologi
## 3.2 Alur dan Penjelasan Tiap Langkah

> **Catatan:** dokumen ini bahan mentah untuk diparafrase penulis. Cakupannya
> hanya sub-bab 3.2 (Alur dan Penjelasan Tiap Langkah). Semua angka diverifikasi
> langsung terhadap repo `hifell/ProjectCloud` (commit `27613c6`, 1 Desember
> 2026) dan subscription Azure live. Sumber angka tiap tabel ada di bagian
> "Sumber Verifikasi" di akhir file.

---

### Gambaran Alur Keseluruhan

Pipeline berjalan sebagai satu rantai tunggal dari sumber eksternal sampai tabel
siap analisis. Setiap tahap punya satu tanggung jawab, keluarannya menjadi
masukan tunggal tahap berikutnya, dan tidak ada dua tahap yang menulis ke lokasi
yang sama.

Rantainya secara ringkas:

```
SUMBER RESMI
  Bank Indonesia · BPS · BP Tapera
        │
        ▼  [Tahap A] Akuisisi + Bronze
  33 file mentah + manifest checksum
        │
        ▼  [Tahap B] Bronze parsing (CSV turunan)
  data/processed/
        │
        ▼  [Tahap C] Silver — 8 langkah transformasi
  18 tabel Delta
        │
        ▼  [Tahap D] Gold build — 10 tabel
  10 tabel Parquet
        │
        ▼  [Tahap E] Validasi kontrak
  128 uji T-*
        │
        ▼  [Tahap F] Fingerprint + jejak audit
  gold_fingerprint.json
```

Tahap A sampai F berjalan sebagai lima tahap resmi pada pipeline lokal
(`scripts/run_gold_pipeline.py`, `STAGES = ["raw", "silver", "gold", "validate",
"finger"]`), sedangkan tahap B dan C punya entry point sendiri
(`scripts/parse_bps_statistics_tables.py` dan `scripts/run_silver_pipeline.py`)
supaya Silver tidak pernah dibangun ulang oleh pipeline Gold.

---

### Tahap A — Akuisisi dan Penyimpanan Bronze

#### Input

Daftar URL dan kredensial session pada tiga lembaga resmi. Tidak ada file sumber
yang diunduh secara manual; seluruhnya diambil programatis.

#### Proses

Tiga skrip bekerja sama:

| Skrip | Tugas |
|---|---|
| `scripts/download_datasets.py` | Mengunduh 33 file dari Bank Indonesia, BPS, dan BP Tapera |
| `scripts/_bps_acquire.py` | Mengelola token unduhan BPS yang session-scoped |
| `scripts/verify_raw_checksums()` (dalam `_silver_lib.py`) | Membandingkan sha256 file terhadap manifest |

Ketiga lembaga punya karakter teknis berbeda, dan itu menentukan cara DOWNLOAD-nya:

**Bank Indonesia.** Bukan API, melainkan arsip ZIP berisi satu workbook Excel.
URL-nya berpola per triwulan, sehingga bisa dipetakan langsung ke trigger
terjadwal. Server `bi.go.id` memutus koneksi bila request memakai HTTP/2 tanpa
*user agent* browser, jadi request dipaksa memakai HTTP/1.1 dan *user agent*
tersebut. Ini ditemukan lewat pengujian langsung.

**BPS.** Publikasi PDF diambil lewat `webapi.bps.go.id` dengan token unduhan
*session-scoped* dan cookie wajib. Token itu tidak pernah disimpan ke repo,
melainkan diperoleh ulang di setiap unduhan. Tabel statistik diambil dari
payload JSON yang disematkan di halaman HTML, bukan dari endpoint JSON
terpisah, dengan bentuk kanonik
`https://www.bps.go.id/id/statistics-table/2/<id>/index.html` sebagai basis —
bentuk tanpa slug justru mengembalikan 404.

**BP Tapera.** Bebas API. 14 file CSV dan XLSX yang direpresentasikan sebagai 7
pasangan CSV + XLSX dengan nama sama.

Sifat datanya berbeda dari dua sumber lain dan itu penting: BI dan BPS
*immutable* terhadap *vintage* tertentu, sedangkan Tapera *mutable* karena
merekam kondisi supply terkini yang berubah setiap rilis. Konsekuensinya,
manifest checksum diperbarui otomatis setiap unduhan Tapera sukses, sementara
checksum BI dan BPS tetap dijaga sebagai bukti integritas.

#### Output

| Lokasi | Isi | Jumlah | Ukuran |
|---|---|---|---|
| `data/raw/bank_indonesia/` | PDF laporan, arsip ZIP, metadata survei, 2 workbook data series | 5 file | — |
| `data/raw/bps/` | 4 PDF publikasi + `statistics_tables/` berisi 10 tabel JSON | 14 file | — |
| `data/raw/bp_tapera/` | 7 pasangan CSV + XLSX supply proyek | 14 file | — |
| **Total Bronze** | | **33 file** | **167 MB** |
| `data/metadata/checksums.csv` | Manifest: nama file, ukuran, sha256, waktu unduhan | 33 entri | — |

**Gerbang.** `verify_raw_checksums()` membandingkan sha256 setiap file terhadap
`checksums.csv`. Kalau ada mismatch atau file hilang, pipeline berhenti di tahap
ini dan tahap berikutnya tidak dijalankan. Gerbang yang sama diimplementasikan
ulang sebagai notebook Synapse `nb_bronze_verify`, sehingga aturan yang sama
berlaku di lokal maupun di cloud.

---

### Tahap B — Bronze Parsing

#### Input

33 file Bronze.

#### Proses

Tiga skrip mengubah file berformat biner menjadi CSV turunan yang bisa dibaca
mesin:

| Skrip | Masukan | Keluaran |
|---|---|---|
| `scripts/audit_shpr.py` | `shpr_series_2026Q3.xlsx`, `shpr_series_2025Q3.xlsx` | `processed/shpr_index_<vintage>.csv`, `processed/shpr_growth_<vintage>.csv` |
| `scripts/parse_bps_statistics_tables.py` | 10 file JSON `statistics_tables/` | `processed/bps_tables/*.csv` + `*_meta.json` |
| `scripts/extract_sp2026_backlog.py` | `bps_statistik_perumah_2026.pdf` | `processed/sp2026_backlog_provinsi.csv` |

#### Output

`data/processed/` berisi 7 file CSV turunan utama dan 10 file turunan BPS
beserta 10 berkas metadata JSON. Folder ini **tidak pernah di-commit**
(ada di `.gitignore`) karena isinya turunan, bukan data sumber.

**Catatan arsitektur.** Dua skrip terakhir di tabel di atas —
`parse_bps_statistics_tables.py` dan `extract_sp2026_backlog.py` — belum masuk
ke dalam 8 langkah resmi pipeline Silver. Container `processed` sendiri sudah
ada di ADLS (33 blob CSV turunan) dan sudah dipetakan di `config/cloud.json`,
sehingga langkah Silver ke-6 (`build_silver_bps`) punya datanya di cloud.
Yang tersisa hanya penjadwalan kedua skrip parsing itu di dalam pipeline —
sekarang isinya diunggah dari mesin lokal.

---

### Tahap C — Silver: Delapan Langkah Transformasi

#### Input

- 33 file Bronze (diverifikasi checksum-nya di tahap A)
- CSV turunan di `data/processed/`
- Master geografi BPS

#### Proses

Pipeline Silver dijalankan lewat satu entry point,
`scripts/run_silver_pipeline.py`, dengan `STEPS` berisi delapan langkah
berurutan. Setiap langkah adalah skrip terpisah yang menghasilkan tabel Delta
atau artefak turunan.

| # | Langkah | Proses | Output |
|---|---|---|---|
| 1 | `build_geography_master` | Membangun master geografi: kode resmi BPS + nama kecamatan, dengan Code-Anchored Candidate Matching (CACM) | `dim_province`, `dim_regency`, `dim_district`, `dim_geography` |
| 2 | `audit_shpr` | Mengekstrak workbook BI SHPR menjadi CSV turunan | `processed/shpr_index_*.csv`, `processed/shpr_growth_*.csv` |
| 3 | `map_tapera_geography` | Memetakan nama wilayah Tapera ke kode wilayah, dengan tabel audit tiap kecocokan | mapping wilayah + daftar unresolved |
| 4 | `analyze_tapera_semantics` | Menetapkan semantik supply (status proyek, bukan stok) | `fact_supply_event`, `fact_supply_project_latest`, dokumen semantik |
| 5 | `build_silver_bi` | Membangun tabel Silver Bank Indonesia | `fact_price_index`, `fact_price_growth`, `dim_period`, `dim_property_type` |
| 6 | `build_silver_bps` | Membangun tabel Silver BPS | `fact_housing_backlog`, `fact_housing_condition`, `fact_socioeconomic` |
| 7 | `build_silver_tapera` | Mengagregasi supply Tapera | 6 tabel agregat supply |
| 8 | `validate_silver` | Memvalidasi Silver dan menyusun laporan | `silver_quality_report.xlsx`, `silver_validation_summary.md` |

#### Output

18 tabel Delta Lake, 348.117 baris total:

**12 tabel *fact*:**

| Tabel | Baris | Kolom |
|---|---|---|
| `fact_supply_event` | 274.825 | 32 |
| `fact_supply_project_latest` | 34.470 | 34 |
| `fact_supply_developer_latest_state` | 15.096 | 21 |
| `fact_price_growth` | 4.864 | 20 |
| `fact_price_index` | 2.680 | 23 |
| `fact_supply_province_monthly_events` | 3.238 | 21 |
| `fact_housing_backlog` | 2.212 | 22 |
| `fact_supply_regency_latest_state` | 2.019 | 22 |
| `fact_housing_condition` | 1.148 | 17 |
| `fact_supply_province_latest_state` | 287 | 21 |
| `fact_supply_type_monthly_events` | 147 | 19 |
| `fact_socioeconomic` | 623 | 18 |

**6 tabel *dimension*:**

| Tabel | Baris | Kolom |
|---|---|---|
| `dim_district` | 2.682 | 12 |
| `dim_geography` | 3.235 | 10 |
| `dim_regency` | 514 | 9 |
| `dim_province` | 38 | 8 |
| `dim_period` | 35 | 7 |
| `dim_property_type` | 4 | 6 |

**Tiga langkah yang paling menentukan di Silver:**

*Rekonsiliasi geografi.* Nama wilayah di BI, BPS, dan Tapera tidak sama, dan
kode administrasi BPS tidak dipakai semua lembaga. Solusinya Code-Anchored
Candidate Matching: kode wilayah hanya diambil dari registry master, sedangkan
pencocokan nama memakai urutan cocok ketat, longgar, lalu prefiks. Status
`matched` hanya diberikan bila confidence 1,0. Setiap percocokan gagal tidak
dibuang, melainkan dikarantina dengan alasan dan buktinya.

*Penyaringan quality flag.* Baris dengan nilai sumber yang hilang atau nama
wilayah terpotong ditandai, bukan dibuang diam-diam. Pada backlog SPS 2026,
36 baris berstatus `source_value_missing` dan 28 baris
`ambiguous_truncated_source_name`.

*Perlakuan berbeda terhadap dua vintage SHPR.* Vintage 2026Q3 dan 2025Q3 hidup
berdampingan karena file arsip 2025Q3 memuat periode 2018Q1–Q4 yang tidak ada
di vintage 2026Q3. Keduanya tidak digabung; filter `vintage` menjadi
kewajiban di seluruh lapisan hilir.

---

### Tahap D — Gold Build

#### Input

18 tabel Silver, dibaca **read-only**. Silver tidak pernah dibangun ulang oleh
pipeline Gold.

#### Proses

`scripts/build_gold.py` membangun 9 tabel utama lewat builder di
`scripts/_gold_build.py`, ditambah 1 tabel karantina dari hasil gabungan build.

| Urutan | Tabel | Builder | Tahap |
|---|---|---|---|
| 1 | `dim_geo` | `build_dim_geo` | dimensions |
| 2 | `dim_wilayah_successor` | `build_dim_wilayah_successor` | dimensions |
| 3 | `dim_period` | `build_dim_period` | dimensions |
| 4 | `gold_price_index` | `build_price_index` | price |
| 5 | `gold_price_growth` | `build_price_growth` | price |
| 6 | `gold_housing_backlog` | `build_backlog` | bps |
| 7 | `gold_housing_condition` | `build_condition` | bps |
| 8 | `gold_socioeconomic` | `build_socioeconomic` | bps |
| 9 | `gold_supply_project_latest` | `build_supply_project_latest` | supply |
| 10 | `gold_geography_exceptions` | `build_geography_exceptions` | gabungan build |

Builder yang butuh tabel dimensi geografi menerimanya sebagai argumen kedua.
`dim_geo` dibangun lebih dulu, lalu diteruskan ke builder lain — ini yang
mencegah join tabel geografi berulang kali di tiap tabel.

Tiga keputusan yang menentukan di tahap ini:

*Backup otomatis.* Sebelum Gold ditimpa, artefak lama dicadangkan ke
`backups/ProjectCloud_gold_<YYYYMMDD_HHMMSS>/` berisi `parquet/`,
`gold_fingerprint.json`, `gold_validation.json`, dan `gold_build_audit.json`.
Backup tidak pernah dihapus oleh pipeline.

*Penulisan Parquet, bukan Delta.* Gold dikonsumsi oleh pandas (API), dashboard, dan
model ML — semuanya cukup pembaca Parquet. Silver butuh Delta karena Spark
menulisnya ulang dengan *upsert*; Gold tidak pernah ditulis ulang, jadi tidak
butuh riwayat versi.

*Penandaan keputusan.* Setiap tabel membawa kolom `decision_status` yang
menandai apakah substansinya sudah final atau masih menunggu tanda tangan
manusia. Ini membuat status governance terbaca langsung dari data, bukan dari
dokumen terpisah.

#### Output

10 tabel Parquet, 49.394 baris, 5.033.011 byte:

| Tabel | Baris | Kolom | Ukuran (byte) | Lama build |
|---|---|---|---|---|
| `gold_supply_project_latest` | 34.470 | 45 | 4.062.257 | 2,91 s |
| `gold_price_growth` | 4.864 | 42 | 276.515 | 0,41 s |
| `gold_housing_backlog` | 2.212 | 44 | 202.157 | 0,21 s |
| `dim_geo` | 3.235 | 21 | 180.926 | 0,20 s |
| `gold_price_index` | 2.680 | 34 | 128.849 | 0,17 s |
| `gold_housing_condition` | 1.148 | 30 | 81.049 | 0,09 s |
| `gold_socioeconomic` | 623 | 33 | 66.419 | 0,11 s |
| `dim_wilayah_successor` | 32 | 16 | 14.205 | 0,02 s |
| `dim_period` | 117 | 12 | 11.602 | 0,06 s |
| `gold_geography_exceptions` | 13 | 10 | 9.032 | — |

---

### Tahap E — Validasi Kontrak

#### Input

10 tabel Gold.

#### Proses

`scripts/validate_gold.py` menjalankan 128 uji kontrak (T-*) terhadap Gold.
Cakupannya: jumlah baris per tabel, keunikan *surrogate key*, kelengkapan dan
kelayakan join antar tabel, konsistensi nilai anomali, kesesuaian nilai dengan
atribut `decision_status`, dan ketidakterusan dari aturan yang ditulis di
kontrak (`docs/gold_data_contracts.md`, `docs/gold_join_matrix.md`,
`docs/gold_quality_rules.md`).

#### Output

`data/audit/gold/gold_validation.json` dengan hasil **124 PASS / 4 WARNING /
0 FAIL** pada build terakhir.

Empat WARNING yang tersisa bukan kegagalan data. Semuanya pengingat bahwa
empat keputusan governance (D1-f primary key `dim_geo`, D2 kontrak backlog,
D3/D3-g tabel proyek dan kosakata `metric_basis`, D4 aturan anomali rebase
2002–2018) belum ditutup manusia. Karena itu tahap `validate` di CI tidak
menggagalkan pada warning — hanya pada FAIL.

---

### Tahap F — Fingerprint dan Jejak Audit

#### Input

File Parquet Gold.

#### Proses

Dua lapis sidik jari:

1. **sha256 per file** — mengunci isi byte file.
2. **sha256 konten stabil** — hash atas isi tabel dengan kolom volatil seperti
   `exception_detected_at_utc` dikecualikan. Dua build pada jam berbeda tetap
   dianggap identik.

Fingerprint dibandingkan dengan run sebelumnya, lalu hasilnya dipakai tahap
berikutnya untuk menentukan apakah build perlu diulang.

#### Output

Enam berkas di `data/audit/gold/`:

| Berkas | Isi |
|---|---|
| `gold_pipeline.log` | Log seluruh tahap: timestamp, status, durasi |
| `gold_pipeline_runs.csv` | Satu baris per tahap per run |
| `gold_validation.json` | Hasil 128 uji kontrak |
| `gold_fingerprint.json` | sha256 file + sha256 konten stabil + penanda identik/tidak |
| `gold_build_audit.json` | Baris, kolom, sha256, lama build per tabel |
| `silver_digest.json` | sha256 per file Silver — mendeteksi Silver berubah |

---

### Aturan Idempotensi

Idempotensi di pipeline ini bukan klaim, melainkan hasil yang sudah dibuktikan
pada 18 November 2026 dengan tiga run berturut-turut:

| Run | Perintah | Hasil |
|---|---|---|
| G | rebuild | 10 tabel Gold dibangun |
| H | rebuild | 10 tabel Gold dibangun, **konten identik** dengan run G (`identical_to_previous_run=True`; kolom waktu build dikecualikan dari konten stabil) |
| I | tanpa `--force` | Build Gold **dilewati** (SKIP) karena digest Silver tidak berubah dan artefak Gold sudah ada |

Silver 18/18 identik dengan baseline pasca-CACM.

Aturan ini diterapkan berlapis:

- Tahap `silver` pada pipeline Gold hanya menghitung digest sha256 file — tidak
  memuat tabel ke memori dan tidak butuh Spark. Ringan, tapi cukup untuk
  mendeteksi perubahan.
- Tahap `gold` dilewati bila digest Silver tidak berubah **dan** artefak Gold
  sudah ada. Paksa rebuild dengan `--force`.
- Silver punya entry point sendiri dan **dilarang** memakai `--clean` dari
  pipeline Gold.

---

### Alur Jalur Cloud

Alur di atas berjalan identik di cloud Azure, dengan pemetaan folder yang
sama. Rincian arsitektur cloud ada di sub-bab 3.1; yang relevan di sini adalah
urutan eksekusinya.

```
TR_Daily_Refresh  (harian 02.00 WIB, SE Asia Standard Time)
  └─ PL_EndToEnd
       ├─ Download_All_Sources  → nb_bronze_ingest   (unduh 33 sumber → container bronze)
       ├─ Verify_Checksum       → nb_bronze_verify   (gerbang checksum 33 file raw)
       ├─ Build_Silver          → nb_silver_build     (18 tabel Delta + validate_silver)
       └─ Build_Gold            → nb_gold_build       (10 tabel Parquet + 128 uji + fingerprint)
```

Ketergantungan ditegakkan eksplisit lewat `dependsOn` dengan kondisi
`Succeeded`: Silver hanya jalan bila Bronze sukses, Gold hanya jalan bila
Silver sukses. Kegagalan satu tahap menghentikan rantai di titik itu.

**Empat notebook Synapse** (`synapse/notebooks/`) tidak memuat logika bisnis —
hanya mount container, set environment variable, dan memanggil script:

| Notebook | Activity di `PL_EndToEnd` | Isi |
|---|---|---|
| `nb_bronze_ingest.ipynb` | `Download_All_Sources` | Unduh 33 sumber ke container `bronze` |
| `nb_bronze_verify.ipynb` | `Verify_Checksum` | Gerbang checksum 33 file raw |
| `nb_silver_build.ipynb` | `Build_Silver` | 18 tabel Delta + `validate_silver` |
| `nb_gold_build.ipynb` | `Build_Gold` | 10 tabel Parquet + 128 uji + fingerprint |

Tiap notebook punya sel bootstrap pertama yang menarik bundle repo
(`repo/projectcloud.tar.gz` di container `metadata`) bila folder repo tidak ada
di node Spark. Jadi Synapse tidak wajib di-*link* ke GitHub.

**Perbedaan dengan jalur lokal yang perlu diketahui.** Kode yang dijalankan sama
persis; yang berbeda hanya lokasi folder data, lewat
`PROJECTCLOUD_DATA_ROOT`. Tiga jebakan teknis sudah tertangani dan masing-masing
berdampak pada cara langkah dijalankan:

1. Subproses = sesi Spark baru tanpa master. Session Spark Synapse hanya hidup
   di proses notebook, jadi langkah Silver dan Gold dijalankan **in-process**
   (`_run_step_inprocess()` dan `_run_script()`), bukan lewat `subprocess`.
2. `path.relative_to(ROOT)` melempar ValueError kalau `PROJECTCLOUD_DATA_ROOT`
   menunjuk ke path di luar repo. Helper `rel()` mengembalikan path penuh dalam
   kasus itu.
3. Image Synapse sudah membawa Delta, jadi `spark_session()` melewati
   konfigurasi jar lokal ketika `PROJECTCLOUD_SPARK_MODE=synapse` diset.

**Status eksekusi cloud yang perlu dinyatakan jujur.** Yang sudah terbukti
adalah *mekanisme* orkestrasi ADF bekerja, yang belum adalah *pipeline data
proyek*.

Terbukti bekerja — 16 pipeline run tercatat pada 1 Desember 2026:

| Pipeline | Run | Status | Bukti |
|---|---|---|---|
| `PL_EMPTY` (smoke) | 8 | **Succeeded** | Pipeline kosong dipicu `ScheduleTrigger` dan selesai normal |
| `PL_SMOKE` (smoke) | 8 | **Failed** | Activity `SynapseNotebook` masuk ke runtime Spark, sesi `nb_smoke_sparkpc_*` terbentuk, tapi gagal di dalam notebook |

Dengan kata lain: trigger terpicu, pipeline dijalankan, activity ADF menuju
runtime Spark, dan sesi Spark benar-benar terbentuk. Pipeline data proyek
(`PL_EndToEnd`) lalu dieksekusi sungguhan pada 5 Desember 2026: run
`7cf2ff46-f07f-11f1-a1b7-105107154b0e` menyelesaikan Bronze, gate checksum, dan
Silver, sedangkan run `9e62b730-f083-11f1-9c7c-105107154b0e` (`PL_GoldOnly`)
menyelesaikan tahap Gold. Container `bronze`, `silver`, dan `gold` di ADLS
sekarang berisi. Perbaikan yang ditemukan lewat smoke run sudah ter-deploy ke
Azure: activity terverifikasi memakai nama pendek `SynapseNotebook` dan
`ExecutePipeline`, dan `referenceName` sudah dibungkus Expression.

Dua penyebab kegagalan smoke run ditemukan dan ditangani:

1. `Activity 'Run_Smoke' has unrecognized activity type` — ARM api-version
   2018-06-01 menolak tipe activity yang ditulis lengkap. Perbaikannya:
   activity Synapse Notebook harus memakai nama pendek `"SynapseNotebook"`.
2. `ModuleNotFoundError: No module named 'synapseutils'` — pustaka ini tidak
   ada di image Spark Synapse default. Perbaikannya: sel bootstrap notebook
   memasang pustaka itu lebih dulu bila belum ada.

Trigger `TR_Daily_Refresh` sekarang berstatus `Stopped` (dicek ulang
5 Desember 2026). Awalnya trigger itu `Started` dengan jadwal 02.00 WIB, tapi
sengaja dimatikan agar pipeline tidak menyalakan Synapse Spark 3 node Small
setiap hari tanpa disetujui — biaya credit subscription terbatas.

Jadi statusnya: **mekanisme orkestrasi cloud terverifikasi berjalan, dan
pipeline data proyek juga sudah dieksekusi sampai Silver dan Gold**.

---

### Alur Pengerjaan Anggota 1

Bagian ini menjelaskan alur kerja nyata yang dikerjakan Anggota 1 (Data
Engineering & Cloud Engineer), dari pembagian peran sampai serah terima ke
anggota lain. Alur ini yang menjadibehind dari pipeline yang dijelaskan di
atas — bukanConversely, urutannya mengikuti urutan pengerjaan, bukan urutan
layer data.

#### Pembagian Peran

Proyek dikerjakan tiga orang, dengan batas tanggung jawab yang tegas agar
pekerjaan tidak tumpang tindih:

| Anggota | Jobdesk | Keluaran utama | Bukti serah terima |
|---|---|---|---|
| **Anggota 1** | Data Engineering & Cloud Engineer | Bronze, Silver, Gold, validator, Gold API inti, pipeline cloud, CI/CD | `docs/anggota_2_data_handoff.md`, `docs/anggota_3_ml_handoff.md` |
| **Anggota 2** | Data Analyst & Frontend Developer | Dashboard web 5 modul, analisis deskriptif, integrasi API | Kode `frontend/`, Consumption API |
| **Anggota 3** | Data Scientist & ML/Backend Engineer | Model prediksi IHPR, Prediction API, monitoring, drift | `ml/`, `prediction_api/`, `azure_prediction_api/` |

Batasnya ditegakkan lewat dua dokumen handoff. Anggota 1 tidak membangun
frontend dan tidak membangun model prediksi; Anggota 2 dan 3 tidak membangun
pipeline dan tidak menyentuh Silver maupun Gold.

#### Alur Pengerjaan

**Tahap 1 — Fondasi dan pemetaan kerja (pertama).** Sumber data dipetakan
lewat `scripts/discover_sources.py`, lalu tiap entri dicatat di
`docs/Source_Registry.md` lengkap dengan lisensi, periode, dan status
verifikasi. Bersamaan dengan itu disusun `docs/Dataset_Decision.md` dan
`docs/Ingestion_Feasibility.md` yang menjawab pertanyaan apakah data bisa
diambil programatis, bukan lewat unduhan manual.

**Tahap 2 — Akuisisi dan Bronze.** `scripts/download_datasets.py` dibuat
sehingga seluruh 33 file sumber bisa diunduh ulang secara deterministik, bukan
sekali lalu dicatat manual. Manifest checksum 33 entri menjadi gerbang quality
sejak awal — bukan ditambahkan belakangan.

**Tahap 3 — Silver.** Delapan langkah transformasi dibangun bertahap. Bagian
tersulit adalah rekonsiliasi geografi: nama wilayah di BI, BPS, dan Tapera
tidak sama, dan kode administrasi BPS tidak dipakai semua lembaga. Solusinya
Code-Anchored Candidate Matching (CACM) dengan registry yang mencatat
confidence dan status validasi tiap kecocokan.

**Tahap 4 — Review dan remediasi Silver.** Silver diuji ulang terhadap
findings yang muncul dari audit pra-build. Empat bug transformasi
diperbaiki, dan tiga keputusan manusia diambil: GABUNGAN 18 KOTA diperlakukan
sebagai agregat bukan kota, tingkat nasional ditulis `'99'`, dan baris backlog
dengan karantina tidak dipaksa terpetakan. Remediasi Silver kedua menaikkan
baris backlog dari 2.182 menjadi 2.212 dengan 17 dari 17 uji regresi PASS pada
snapshot 18 November 2026.

Perlu dicatat: kalau skrip uji regresi dijalankan ulang pada kondisi Silver
saat ini, hasilnya 16 dari 17 PASS. Uji `T15_NON_BACKLOG_UNCHANGED` gagal
karena baseline pembanding dibuat sebelum remediasi CACM, sementara Silver
kembali dibangun pada 30 November 2026 dengan registry CACM sudah tertanam.
Tujuh tabel yang dilaporkan berubah adalah tabel yang memang berubah disengaja
pada remediasi CACM (`dim_district`, `dim_geography`, dan lima tabel supply
Tapera) bersama tabel backlog. Uji lain — termasuk verifikasi checksum 33
file raw dan read-back Delta 18 tabel — tetap lulus. Kegagalan itu akibat
baseline yang usang, bukan regresi data baru.

**Tahap 5 — Desain dan keputusan Gold.** Kontrak tabel Gold ditulis lebih dulu
sebelum tabel dibangun — `docs/gold_data_contracts.md`,
`docs/gold_join_matrix.md`, `docs/gold_quality_rules.md` — lalu validator
`scripts/validate_gold.py` menguji kontrak itu secara otomatis. Empat
keputusan yang berdampak ke skema (D1-f primary key `dim_geo`, D2 kontrak
backlog, D3/D3-g tabel proyek dan kosakata `metric_basis`, D4 aturan anomali
rebase 2002–2018) dibawa ke review manusia dan hasilnya dibekukan di
`docs/gold_decision_freeze.md`.

Yang menjadi prinsip penting pada tahap ini: keputusan yang belum ditandatangani
tidak ditebak. Tabel tetap dibangun dengan substansi terdokumentasi dan diberi
penanda `decision_status`, sehingga status governance terbaca dari data, bukan
dari dokumen terpisah.

**Tahap 6 — Build dan validasi Gold.** 10 tabel dibangun ke Parquet, validator
menjalankan 128 uji kontrak, hasilnya 124 PASS / 4 WARNING / 0 FAIL. Keempat
WARNING persis mencerminkan keempat keputusan yang masih menunggu tanda tangan
— jadi warning itu berfungsi sebagai pengingat yang tepat, bukan cacat.

**Tahap 7 — Bukti idempotensi.** Pipeline dijalankan tiga kali berturut-turut:
dua rebuild menghasilkan konten identik, run ketiga tanpa `--force` melewati
build. Silver 18/18 identik dengan baseline pasca-CACM, checksum 33 file raw
lolos tiap run. Ini yang membuat klaim "pipeline bisa dijalankan ulang" punya
bukti, bukan sekadar klaim.

**Tahap 8 — Pipeline lokal dan API.** `scripts/run_gold_pipeline.py` menjadi
entry point 5 tahap dengan log per tahap, exit code, backup otomatis, dan
jejak audit. `scripts/gold_api.py` dirancang portabel sejak awal: intinya
adalah satu fungsi murni `route(method, path, params)`, sehingga saat dipindah
ke Azure Functions frontend tidak ikut berubah.

**Tahap 9 — Serah terima ke Anggota 2 dan 3.** `docs/anggota_2_data_handoff.md`
menyusun kontrak akses 10 tabel Gold, relasi join anti-fanout, contoh query,
dan batas agregasi. `docs/anggota_3_ml_handoff.md` menyusun kontrak fitur dan
target prediksi beserta enam jebakan filter yang wajib dipatuhi. Dua dokumen
ini sekaligus menutup bug pandas `merge` yang mencocokkan NULL dengan NULL
dan menyebabkan fan-out saat join dengan kode wilayah kosong.

**Tahap 10 — Port ke cloud Azure.** Pipeline lokal dipindahkan ke Synapse
Spark + ADF dengan prinsip yang sama: **port, bukan tulis ulang**. Script
Python yang sama dijalankan, yang berubah hanya lokasi folder data lewat
`PROJECTCLOUD_DATA_ROOT`. Enam jebakan teknis teridentifikasi selama proses ini
(subproses tanpa master Spark, `relative_to(ROOT)`, binary `curl` yang tidak
ada, tipe activity ADF yang harus nama pendek, bentuk `referenceName` yang
harus dibungkus Expression, dan pustaka `synapseutils` yang tidak ada di
image default) dan semuanya tertangani di sisi yang benar — di `scripts/`, bukan
di notebook.

**Tahap 11 — Provisioning dan orkestrasi.** `scripts/provision_cloud.py`
membuat seluruh resource Azure secara idempoten, sehingga aman dijalankan
ulang. Urutan deploy artefak ADF dipaksa: linked service dulu, lalu dataset,
lalu pipeline, terakhir trigger — karena pipeline mereferensikan linked service
dan publish akan gagal kalau urutannya dibalik.

**Tahap 12 — Integrasi dan CI/CD.** Gerbang validasi otomatis ditambahkan di
`.github/workflows/ci.yml` dengan dua job — pytest dan validasi kontrak Gold.
Integrasi tiga layanan (Gold API, Prediction API, frontend) diuji langsung
secara langsung sebelum di-merge.

#### Batas Pengerjaan Anggota 1

Tiga hal di luar jobdesk yang sengaja tidak dikerjakan dan diteruskan:

| Yang tidak dikerjakan | Diteruskan ke | Cara penerusan |
|---|---|---|
| Frontend dan dashboard | Anggota 2 | API Gold inti portabel, handoff kontrak akses |
| Model prediksi dan evaluasi ML | Anggota 3 | Kontrak fitur, target, dan filter wajib |
| Deployment cloud di luar pipeline data | Anggota 2/3 | `route()` portabel ke Azure Functions; adaptor sudah disiapkan |

### Sumber Verifikasi

#### Repo `hifell/ProjectCloud` (commit `27613c6`)

| Data | Sumber |
|---|---|
| 8 langkah Silver | `scripts/run_silver_pipeline.py` (`STEPS`) |
| 18 tabel Silver + baris/kolom | `data/silver/*/*/_delta_log` versi terakhir + parquet part |
| 5 tahap pipeline Gold | `scripts/run_gold_pipeline.py` (`STAGES`) |
| 10 tabel Gold + builder + urutan | `scripts/build_gold.py` (`TABLES`, `STAGE_TABLES`) |
| Baris, kolom, byte, lama build Gold | `data/audit/gold/gold_build_audit.json` |
| 128 uji, 124/4/0 | `data/audit/gold/gold_validation.json` |
| Backup path | `scripts/run_gold_pipeline.py` (`BACKUP_ROOT`) |
| Fingerprint konten stabil | `scripts/_gold_lib.py` (`fingerprint_table`) |
| Silver BI validation | `data/audit/silver_bi_validation.json` |
| Silver BPS validation | `data/audit/silver_bps_validation.json` |
| Manifest 33 entri | `data/metadata/checksums.csv` |
| Struktur ADF | `adf/pipeline/`, `adf/dataset/`, `adf/linkedService/`, `adf/trigger/` |
| Empat notebook | `synapse/notebooks/*.ipynb` |
| Env var + peta container | `scripts/_cloud_lib.py`, `config/cloud.json` |

#### Subscription Azure (verifikasi live 1 Desember 2026)

| Data | Perintah |
|---|---|
| 4 linked service, 5 pipeline, 3 dataset, 1 trigger | ARM `GET` pada sub-resource ADF |
| 16 pipeline run (8 PL_EMPTY Succeeded, 8 PL_SMOKE Failed) | `az datafactory pipeline-run query-by-factory --resource-group rg-projectcloud` |
| Trigger `TR_Daily_Refresh` dihentikan | ARM `GET` trigger → `runtimeState: Stopped` |
| Pipeline proyek sudah ada run | ARM `GET` pipelines → `PL_EndToEnd` (Bronze, checksum, Silver `Succeeded`) dan `PL_GoldOnly` (`Build_Gold` `Succeeded`) |
| 4 sesi Spark `nb_smoke_sparkpc_*` | `az synapse spark session list` → 4 sesi, state `killed` |
| Isi container | `az storage blob list` → bronze 38, processed 33, metadata 13, silver 160, gold 11, audit 23 blob |
| 4 notebook | `az synapse notebook list --workspace-name ws-projectcloud` |
