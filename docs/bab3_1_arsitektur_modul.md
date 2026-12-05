# BAB III — Metodologi
## 3.1 Arsitektur Modul

> **Catatan:** dokumen ini bahan mentah untuk diparafrase penulis. Cakupannya
> hanya sub-bab 3.1 (Arsitektur Modul). Semua angka diverifikasi langsung
> terhadap repo `hifell/ProjectCloud` (commit `27613c6`, 1 Desember 2026) dan
> subscription Azure live (Azure for Students, tenant `a9f1c4f7`, region
> `francecentral`). Sumber angka tiap tabel ada di bagian "Sumber Verifikasi".

---

### Gambaran Umum

Arsitektur **Housing Market Intelligence** disusun sebagai sebuah *data lakehouse* dengan
pola **Medallion Architecture**, yaitu pembagian data ke dalam tiga lapis yang menjadi
satu alur mengalir: **Bronze** (data mentah apa adanya) → **Silver** (data dibersihkan,
divalidasi, distandardisasi) → **Gold** (data siap analisis dengan kontrak yang terkunci).
Di atas ketiga lapis itu ditambahkan dua lapis operasional, yaitu **Audit** (bukti
eksekusi pipeline) dan **Metadata** (registri sumber dan manifest checksum), sehingga
totalnya lima lapis penyimpanan terpisah.

Di atas lapis data berdiri dua lapis layanan. **Lapis konsumsi** menyajikan data siap
pakai kepada pengguna akhir melalui API dan dashboard interaktif. **Lapis orkestrasi**
menjalankan pipeline secara terjadwal, baik di mesin lokal maupun di cloud Azure.

Secara ringkas, arsitektur ini menjawab tiga research question yang ditetapkan di
BAB I:

| RQ | Dijawab oleh |
|---|---|
| RQ1 — Data Engineering dan Pengelolaan Data | Lapis Bronze/Silver/Gold, validator, idempotensi, jejak audit, CI/CD |
| RQ2 — Analisis Indikator Pasar Perumahan | Tabel Gold (indeks harga, pertumbuhan, backlog, kondisi, sosioekonomi, supply) |
| RQ3 — Integrasi dan Penyajian Informasi Analitik | Gold API, Prediction API, dashboard web 5 modul |

---

### Prinsip Arsitektur

#### Data mengalir satu arah, tidak pernah ditulis ulang di hulu

Setiap modul punya satu tanggung jawab tunggal, dan keluarannya menjadi masukan
tunggal modul berikutnya. Tidak ada dua modul yang menulis ke tempat yang sama.
Konsekuensi yang langsung terasa:

- Pipeline bisa dijalankan ulang (idempoten) tanpa merusak hasil sebelumnya.
- Hasil antar-run bisa dibandingkan, karena ada sidik jari (fingerprint) sha256.
- Setiap angka di dashboard bisa ditelusuri sampai ke file sumber aslinya.

#### Lapis data immutable, lapis operasional mutable

| Sifat | Bronze, Silver, Gold | Audit, Metadata |
|---|---|---|
| Dapat diubah? | Tidak — file/tabel yang sudah jadi tidak ditulis ulang | Ya — ditulis ulang setiap run |
| Kenapa | Keterlacakan transformasi harus terjaga; koreksi selalu ditulis di lapis lebih rendah | Isinya justru merekam keadaan terkini tiap eksekusi |

Aturan yang secara eksplisit dipegang tim: **file raw tidak pernah diubah, tidak
pernah dihapus, dan tidak pernah ditulis ulang oleh tahap mana pun.** Semua
perbaikan dilakukan di Silver atau Gold, dan dicatat di kolom provenance.

#### Silver adalah sumber baca-saja bagi Gold

Pipeline Gold **tidak pernah** membangun ulang Silver. Silver punya entry point
sendiri (`scripts/run_silver_pipeline.py`) dan tidak boleh memakai flag `--clean`.
Semua penyesuaian substantif dilakukan di lapisan Gold dan dicatat di kolom
provenance, misalnya `regency_code_source` yang membedakan nilai yang diambil
langsung dari Silver (`silver_fact`) versus nilai yang lolos koreksi tervalidasi
(`gold_validated_mapping`).

#### Konsep, bukan tebakan

Empat keputusan governance yang berdampak ke skema tabel (D1-f primary key
`dim_geo`, D2 kontrak backlog, D3/D3-g tabel proyek dan kosakata `metric_basis`,
D4 aturan anomali rebase 2002–2018) belum ditandatangani manusia. Yang dilakukan
adalah **membangun tabel dengan substansi terdokumentasi dan diberi penanda
`decision_status`**, bukan mengisi tabel dengan tebakan. Status penanda
tersebut terbaca langsung di data:

| Tabel | `decision_status` | Jumlah baris |
|---|---|---|
| `dim_geo` | `provisional_pending_D1f` | 3.235 |
| `gold_price_index` | `approved_contract_A` | 2.680 |
| `gold_price_growth` | `provisional_pending_D4` | 4.864 |
| `gold_housing_backlog` | `provisional_pending_D2` | 2.212 |

#### Cloud adalah port dari lokal, bukan penulisan ulang

Prinsip yang paling menentukan di sisi cloud: **ADF adalah port dari pipeline lokal**.
Script Python yang sama persis dijalankan di Synapse Spark; yang berubah hanya lokasi
folder data. Dengan begitu:

- Kalau ada bug transformasi, perbaikannya selalu di `scripts/`, bukan di notebook.
- Notebooks tidak memuat logika bisnis — isinya hanya mount container, set environment
  variable, dan memanggil script.
- ADF otomatis tetap sinkron secara struktural dengan pipeline lokal.

Perubahan kode yang dibutuhkan untuk porting hanya tiga baris per file library:

```python
# scripts/_pipeline_lib.py, scripts/_silver_lib.py, scripts/_gold_lib.py
DATA = Path(os.environ.get("PROJECTCLOUD_DATA_ROOT") or (ROOT / "data"))
```

Di lokal env var tidak di-set, jadi hasilnya tetap `<repo>/data`. **Tidak ada
percabangan `if cloud` di mana pun.**

#### Reproduksi dan idempotensi sebagai fitur, bukan kebetulan

Tiga mekanisme yang membuat pipeline bisa dibuktikan konsisten:

1. `silver_digest.json` — sha256 per file Silver, mendeteksi apakah Silver berubah.
2. `gold_fingerprint.json` — sha256 **konten stabil** tiap tabel Gold, membandingkan
   dengan run sebelumnya. Kolom volatil seperti `exception_detected_at_utc`
   dikecualikan dari konten stabil, sehingga dua build tetap dianggap identik walau
   jam eksekusi berbeda.
3. `gold_build_audit.json` — jumlah baris, jumlah kolom, sha256, dan lama build per
   tabel; mencatat apa yang benar-benar berubah antar build.

---

### Diagram Arsitektur End-to-End

```
SUMBER RESMI (eksternal)
  Bank Indonesia (SHPR→IHPR, 5 file)   BPS (4 PDF + 10 tabel)   BP Tapera (14 file)
              │                              │                        │
              └──────────────────────────────┴────────────────────────┘
                                             │  unduh + checksum sha256
                                             ▼
BRONZE — container `bronze`, 33 file, 167 MB, tidak pernah diubah
  data/raw/bank_indonesia/ (5) · data/raw/bps/ (14) · data/raw/bp_tapera/ (14)
  data/metadata/checksums.csv (33 entri)
  data/processed/  ← hasil parsing (CSV turunan) dari PDF, XLSX, dan ZIP
                                             │  8 langkah transformasi (PySpark + Delta Lake)
                                             ▼
SILVER — container `silver`, 18 tabel Delta, 42 MB
  12 fact : fact_price_index, fact_price_growth, fact_housing_backlog,
            fact_housing_condition, fact_socioeconomic, fact_supply_event,
            fact_supply_project_latest, fact_supply_province_latest_state,
            fact_supply_regency_latest_state, fact_supply_developer_latest_state,
            fact_supply_province_monthly_events, fact_supply_type_monthly_events
   6 dim  : dim_province, dim_regency, dim_district, dim_geography,
            dim_period, dim_property_type
                                             │  build + backup otomatis
                                             ▼
GOLD — container `gold`, 10 tabel Parquet, 4,9 MB, 49.394 baris
  dim_geo 3.235 · dim_wilayah_successor 32 · dim_period 117
  gold_price_index 2.680 · gold_price_growth 4.864
  gold_housing_backlog 2.212 · gold_housing_condition 1.148
  gold_socioeconomic 623 · gold_supply_project_latest 34.470
  gold_geography_exceptions 13
                                             │
             ┌───────────────────────────────┼───────────────────────────────┐
             ▼                               ▼                               ▼
LAPIS KONSUMSI                       LAPIS AUDIT                    LAPIS ORKESTRASI
• Gold API (14 rute)                 • gold_pipeline.log            • Lokal: run_gold_pipeline.py
• Prediction API (4 endpoint,         • gold_pipeline_runs.csv       • Cloud: ADF trigger 02:00 WIB
  Anggota 3)                          • gold_validation.json           → Synapse Spark pool
• Dashboard web (5 modul,             • gold_fingerprint.json        │
  Anggota 2)                          • gold_build_audit.json        │
• ML Ridge h=1, h=2, h=4              • silver_digest.json          │
```

---

### Peta Modul dan Tanggung Jawab

Sebelas modul membentuk platform. Tabel berikut adalah peta lengkap: nama modul,
lokasiimplementasinya di repo, tanggung jawab, dan keluarannya.

| # | Modul | Lokasi | Tanggung jawab | Output |
|---|---|---|---|---|
| 1 | Akuisisi | `scripts/download_datasets.py`, `scripts/_bps_acquire.py` | Mengunduh 33 file sumber resmi dari BI, BPS, BP Tapera;/token+cookie BPS dan payload JSON tabel statistik ditangani otomatis; mencatat URL kanonik ke `download_log.csv` | File mentah di `data/raw/`, `download_log.csv` |
| 2 | Bronze | `data/raw/`, `data/metadata/checksums.csv` | Menyimpan data apa adanya; menghasilkan manifest checksum sha256 | 33 file immutable + manifest 33 entri |
| 3 | Bronze (parsing) | `scripts/audit_shpr.py`, `scripts/parse_bps_statistics_tables.py`, `scripts/extract_sp2026_backlog.py` | Mengekstrak tabel dari PDF, XLSX, ZIP menjadi CSV turunan yang bisa dibaca mesin | `data/processed/` |
| 4 | Silver | `scripts/run_silver_pipeline.py` + 8 skrip builder | Membersihkan, memvalidasi, menstandardkan; menyamakan kode wilayah antar lembaga | 18 tabel Delta |
| 5 | Gold | `scripts/_gold_build.py`, `scripts/build_gold.py`, `scripts/run_gold_pipeline.py` | Menyusun tabel siap analisis dengan grain dan kontrak pasti; mencadangkan artefak lama sebelum menimpa | 10 tabel Parquet |
| 6 | Validasi | `scripts/validate_gold.py` | Menjalankan 128 uji kontrak (T-*) terhadap Gold: jumlah baris, keunikan key, kelengkapan join, konsistensi anomali | `gold_validation.json` |
| 7 | Jejak audit | `scripts/silver_fingerprint.py`, `data/audit/gold/` | Merekam sha256, mendeteksi perubahan, menyatakan apakah run identik dengan sebelumnya | Log, fingerprint, build audit |
| 8 | Konsumsi data | `scripts/gold_api.py` | Menyajikan Gold lewat 14 rute REST read-only | JSON |
| 9 | Prediksi | `ml/`, `prediction_api/` (Anggota 3) | Model prediksi IHPR multi-horizon + endpoint prediksi | `models/ihpr/*.joblib`, JSON prediksi |
| 10 | Penyajian | `frontend/` (Anggota 2) | Dashboard web interaktif 5 modul + modal Audit Governance | Aplikasi web |
| 11 | Orkestrasi & CI/CD | `scripts/run_gold_pipeline.py`, `adf/`, `synapse/`, `.github/workflows/ci.yml` | Menjalankan pipeline terjadwal dengan urutan ketergantungan tegas; gerbang validasi otomatis | Status run, log, laporan CI |

---

### Penjelasan Detail Tiap Modul

#### Modul Akuisisi

Tiga sumber resmi, tiga karakter teknis berbeda, tiga penanganan berbeda.

#### Bank Indonesia — SHPR/IHPR

Bukan API, melainkan **arsip ZIP berisi satu workbook Excel** dengan tiga sheet:
indeks nasional per tipe bangunan, indeks per kota per tipe, dan pertumbuhan QoQ serta
YoY. URL-nya berpola per triwulan, sehingga bisa dipetakan langsung ke trigger
terjadwal tanpa perlu logika penjdwalan khusus.

Cakupan data pada vintage terbaru (2026Q3): 18 kota + agregat nasional, 3 tipe
bangunan, periode kota 2022Q2–2026Q3. Basis indeks 2018 = 100. Domba
konsistensi metodologi: sebelum 2022Q3 basisnya 2002 = 100.

**Jebakan teknis yang sudah tertangani:** `bi.go.id` memutus koneksi bila request
memakai HTTP/2 tanpa *user agent* browser. Request karena itu harus dipaksa memakai
HTTP/1.1 dan *user agent* tersebut. Ini ditemukan lewat pengujian langsung, bukan
dari dokumentasi.

**Jebakan kedua — retensi arsip:** file ZIP arsip 2025Q3 berisi periode 2018Q1–Q4 yang
**tidak ada** di vintage 2026Q3. Karena itu ada dua *vintage* yang hidup berdampingan
di `gold_price_index` (2026Q3 = 1.492 baris, 2025Q3 = 1.188 baris), dan seluruh
konsumsi data wajib memfilter satu `vintage` agar periode tumpang tindih tidak
tercampur.

#### BPS — publikasi PDF dan tabel statistik

Publikasi diambil lewat `webapi.bps.go.id` dengan **token unduhan yang
*session-scoped*** dan wajib disertai cookie. Token itu tidak pernah disimpan ke repo,
melainkan diperoleh ulang di setiap unduhan oleh `scripts/_bps_acquire.py`. Tidak ada
langkah manual sama sekali.

Tabel statistik BPS diambil dari **payload JSON yang disematkan di halaman HTML**,
bukan dari endpoint JSON terpisah. Karena slug halaman tidak konsisten, bentuk kanonik
`https://www.bps.go.id/id/statistics-table/2/<id>/index.html` dipakai sebagai basis —
bentuk tanpa slug (`/2/<id>/`) justru mengembalikan 404.

10 tabel statistik yang berhasil didekode: hunian layak per kab/kota (514 baris),
luas lantai ≥ 7,2 m² per kapita (514), sanitasi (39), air minum (3), status
kepemilikan (39), proporsi milik vs sewa (70), pengeluaran per kapita (553), IHPP indeks
(3), IHPP YoY (3).

**Batasan yang belum terpecahkan:** Web API BPS secara resmi memerlukan *API key*
yang belum dimiliki, sehingga jalur resmi itu belum dipakai dan seluruh BPS diambil
lewat jalur unduhan publik.

#### BP Tapera — supply proyek perumahan

Bebas API. 14 file CSV dan XLSX, mencakup data supply per perumahan, per provinsi,
per kabupaten, per asosiasi, per pengembang, per rumah, dan per tipe rumah.

Sifat datanya **berbeda dari dua sumber lain**, dan ini penting: BI dan BPS bersifat
*immutable* terhadap *vintage* tertentu, sedangkan Tapera bersifat *mutable* karena
merekam kondisi supply terkini yang berubah setiap rilis. Konsekuensinya, manifest
checksum **diperbarui otomatis setiap unduhan Tapera sukses**, sementara checksum
BI dan BPS tetap dijaga sebagai bukti integritas.

#### Registri sumber

`docs/Source_Registry.md` mencatat setiap entri sumber secara lengkap: nama, penyedia,
URL laporan, URL data series, format, lisensi, periode, frekuensi pembaruan, cakupan,
basis indeks, metode ingestion, dan status verifikasi. Setiap entri punya penanda
`VERIFIED` atau `UNVERIFIED`. Contoh entri berstatus `UNVERIFIED`: hak redistribusi
SHPR, dan Web API BPS (karena butuh API key).

#### Modul Bronze

Bronze **tidak melakukan apa pun selain menyimpan dan memverifikasi**.

Isinya:

| Lokasi | Isi | Jumlah | Ukuran |
|---|---|---|---|
| `data/raw/bank_indonesia/` | PDF laporan, arsip ZIP, metadata survei, 2 workbook data series | 5 file | — |
| `data/raw/bps/` | 4 PDF publikasi + `statistics_tables/` berisi 10 tabel | 14 file | — |
| `data/raw/bp_tapera/` | 7 pasangan CSV + XLSX supply proyek | 14 file | — |
| **Total** | | **33 file** | **167 MB** |
| `data/metadata/checksums.csv` | Manifest: nama file, ukuran, sha256, waktu unduhan | 33 entri | — |

Yang tersedia hanyalah manifest `checksums.csv` dan fungsi `verify_raw_checksums()`
yang dipakai sebagai **gerbang**: kalau ada mismatch atau file hilang, Silver tidak
boleh jalan. Gerbang yang sama diimplementasikan ulang sebagai notebook Synapse
`nb_bronze_verify`, sehingga aturan yang sama berlaku di lokal maupun di cloud.

Folder `data/processed/` menyimpan hasil parsing (CSV turunan dari PDF, XLSX, ZIP) —
file bersumber turunan, bukan data sumber, dan karena itu tidak pernah ikut ter-commit
(lihat `.gitignore`).

#### Modul Silver

Silver adalah tempat seluruh rekonsiliasi antar lembaga terjadi. Pipeline dijalankan
lewat satu entry point, `scripts/run_silver_pipeline.py`, yang menjalankan **delapan
langkah berurutan**:

| # | Langkah | Isi |
|---|---|---|
| 1 | `build_geography_master` | Master geografi: kode resmi BPS + nama kecamatan, dengan *Code-Anchored Candidate Matching* (CACM) |
| 2 | `audit_shpr` | Ekstraksi workbook BI SHPR → CSV turunan (`shpr_index_*`, `shpr_growth_*`) |
| 3 | `map_tapera_geography` | Pemetaan nama wilayah Tapera → kode wilayah, dengan tabel audit tiap kecocokan |
| 4 | `analyze_tapera_semantics` | Penetapan semantik + tabel fact supply Tapera |
| 5 | `build_silver_bi` | Tabel Silver Bank Indonesia |
| 6 | `build_silver_bps` | Tabel Silver BPS |
| 7 | `build_silver_tapera` | Agregasi Silver Tapera |
| 8 | `validate_silver` | Validasi Silver |

#### Hasil: 18 tabel Delta

Tabel *fact*:

| Tabel | Isi |
|---|---|
| `fact_price_index` | Indeks harga properti residensial primer |
| `fact_price_growth` | Pertumbuhan indeks |
| `fact_housing_backlog` | Kebutuhan perumahan |
| `fact_housing_condition` | Kondisi perumahan |
| `fact_socioeconomic` | Konteks sosial ekonomi |
| `fact_supply_event` | Peristiwa supply (sumber status proyek) |
| `fact_supply_project_latest` | Status terakhir per proyek |
| `fact_supply_province_latest_state` | Status terakhir per provinsi |
| `fact_supply_regency_latest_state` | Status terakhir per kabupaten/kota |
| `fact_supply_developer_latest_state` | Status terakhir per pengembang |
| `fact_supply_province_monthly_events` | Peristiwa supply per provinsi per bulan |
| `fact_supply_type_monthly_events` | Peristiwa supply per tipe rumah per bulan |

Tabel *dimension*:

`dim_province`, `dim_regency`, `dim_district`, `dim_geography`, `dim_period`,
`dim_property_type`.

#### Mengapa Delta Lake

Penyimpanan Silver memakai Delta Lake dengan tiga alasan yang saling terkait:

1. **Riwayat perubahan.** Delta menyimpan state internal di folder `_delta_log`, sehingga
   Spark bisa melakukan *upsert* tanpa menulis ulang seluruh tabel.
2. **Time travel.** Versi lama tabel masih bisa dibaca, yang penting untuk menelusuri
   perubahan hasil transformasi.
3. **Format fisiknya Parquet.** Tabel Silver tetap bisa dibaca langsung dengan pandas
   tanpa Spark — inilah yang membuat pipeline Gold (yang berbasis pandas) bisa
   membaca Silver tanpa memaksa sesi Spark.

Di lokal, Delta memerlukan jar (`delta-core_2.12-2.4.0.jar`, `delta-storage-2.4.0.jar`)
plus **JDK 17**. JDK 21 sistem tidak kompatibel dengan Spark 3.4 (`DirectByteBuffer(long,int)`
dihapus di JDK 21), jadi semua skrip memakai helper `spark_session()` dari
`scripts/_silver_lib.py` yang mem-*pin* `JAVA_HOME` ke JDK 17 proyek.

#### Rekonsiliasi geografi — bagian tersulit Silver

Nama wilayah di BI, BPS, dan Tapera tidak sama, dan kode administrasi BPS tidak
dipakai semua lembaga. Solusinya: **Code-Anchored Candidate Matching (CACM)** —
kode wilayah hanya diambil dari registry master, sedangkan pencocokan nama memakai
cocok ketat → longgar → prefiks, dengan status `matched` hanya diberikan bila
confidence 1.0.

Status validasi pada `dim_geo` hasil build terakhir:

| `validation_status` | Jumlah wilayah | Arti |
|---|---|---|
| `name_matched_no_official_code` | 2.678 | Nama cocok, sumber tidak punya kode resmi |
| `verified` | 553 | Cocok dengan kode resmi BPS |
| `unmatched_code` | 4 | Tidak bisa dipetakan |

Distribusi level: 38 provinsi, 514 kabupaten/kota, 2.682 kecamatan, 1 nasional —
total **3.235 wilayah**.

Setiap percocokan yang gagal tidak dibuang, melainkan **dikarantina** ke
`gold_geography_exceptions` (13 baris) dengan alasan dan bukti, sehingga tidak ada
data yang hilang diam-diam.

#### Silver adalah sumber baca-saja bagi Gold

Pipeline Gold tidak pernah membangun ulang Silver. Semua penyesuaian substantif
dilakukan di Gold dan dicatat di kolom provenance. Pada build terbaru seluruh 34.470
baris `gold_supply_project_latest` ditandai `silver_fact`, karena registry pemetaan
wilayah tervalidasi sudah masuk ke Silver sehingga seluruh kode wilayah tervalidasi
berasal dari Silver itu sendiri.

#### Modul Gold

Gold adalah lapis yang dirancang untuk **langsung dikonsumsi**. Setiap tabel punya
tiga hal yang terkunci:

1. **Grain** — satu baris berarti apa.
2. **Daftar kolom** — lengkap dengan tipe, % NULL, dan provenance.
3. **Aturan validasi** — diuji otomatis oleh validator.

Kontrak ditulis di `docs/gold_data_contracts.md`, `docs/gold_join_matrix.md`,
`docs/gold_quality_rules.md`, `docs/gold_final_data_dictionary.md`, lalu diuji ulang
otomatis oleh `scripts/validate_gold.py`.

#### Sepuluh tabel Gold

Hasil build 1 Desember 2026 (`data/audit/gold/gold_build_audit.json`):

| Tabel | Baris | Kolom | Ukuran (byte) | Fungsi |
|---|---|---|---|---|
| `dim_geo` | 3.235 | 21 | 180.926 | Dimensi wilayah seragam seluruh Indonesia |
| `dim_wilayah_successor` | 32 | 16 | 14.205 | Pemetaan nama/kode wilayah lama → baru |
| `dim_period` | 117 | 12 | 11.602 | Dimensi waktu (kuartal, bulan) |
| `gold_price_index` | 2.680 | 34 | 128.849 | Indeks harga primer per wilayah, tipe, periode, vintage |
| `gold_price_growth` | 4.864 | 42 | 276.515 | Pertumbuhan QoQ/YoY + atribut anomali |
| `gold_housing_backlog` | 2.212 | 44 | 202.157 | Backlog kepemilikan dan kelayakan |
| `gold_housing_condition` | 1.148 | 30 | 81.049 | Kondisi perumahan |
| `gold_socioeconomic` | 623 | 33 | 66.419 | Konteks sosial ekonomi |
| `gold_supply_project_latest` | 34.470 | 45 | 4.062.257 | Status terakhir tiap proyek tercatat |
| `gold_geography_exceptions` | 13 | 10 | 9.032 | Karantina wilayah yang belum terpetakan |
| **Total** | **49.394** | | **5.033.011** | |

#### Rincian `dim_wilayah_successor` (32 baris)

| `jenis_perubahan` | Jumlah | Arti |
|---|---|---|
| `ganti_kode` | 26 | Kode wilayah berubah; tidak ada join ke kode lama |
| `label_pemendekan` | 3 | Nama dipersingkat, kode tetap sama |
| `ganti_nama_gabungan_tanpa_kode_terpisah` | 2 | Nama digabung tanpa pemisahan kode |
| `ganti_nama_metadata_saja` | 1 | Hanya metadata yang berubah, tanpa dampak join |

#### Rincian `gold_price_index` (2.680 baris)

- **Vintage:** `2026Q3` = 1.492 baris, `2025Q3` = 1.188 baris.
- **Tipe bangunan:** TOTAL, MENENGAH, BESAR, KECIL — masing-masing 670 baris.
- **Periode:** 2018Q1 – 2026Q3.
- **`series_type`:** `city` = 2.176, `multi_city_aggregate` = 256, `national` = 248.
- **`qc_flag`:** `ok` = 2.263, `carried_forward` = 417 (nilai yang di-*carry over* dari
  periode sebelumnya, **bukan observasi baru**).

**17 kota** yang tercakup: BALIKPAPAN, BANDAR LAMPUNG, BANDUNG, BANJARMASIN, BATAM,
DENPASAR, MAKASSAR, MANADO, MEDAN, PADANG, PALEMBANG, PEKANBARU, PONTIANAK,
SAMARINDA, SEMARANG, SURABAYA, YOGYAKARTA.

**2 agregat multi-kota** yang **bukan entitas kota** dan tidak boleh diperlakukan
sebagai kota: `GABUNGAN 18 KOTA` dan `JABODEBEK-BANTEN`.

#### Rincian `gold_price_growth` (4.864 baris)

- **`series_type`:** `city` = 4.352, `multi_city_aggregate` = 512. Tidak ada `national`
  karena seri nasional tidak tersedia di sumber.
- **`qc_flag`:** `ok` = 4.664, `carried_forward` = 184, `anomaly_rebase_2002_2018` = **16**.

**Aturan anomali (D4).** Dihitung algoritmik, bukan ditandai manual: nilai QoQ dan YoY
direkomputasi ulang dari `fact_price_index` dengan ambang 0,05 poin persen. Hasilnya
tepat 16 baris anomali — seluruhnya di SAMARINDA (QoQ 2022Q3 dan YoY 2023Q2, 4 tipe
bangunan × 2 vintage). Baris-baris ini ditandai `is_forecasting_eligible=False` dan
wajib dibuang dari training model.

#### Rincian `gold_housing_backlog` (2.212 baris)

- **`backlog_type`:** `backlog_1` (kepemilikan) = 1.106, `backlog_2` (kelayakan) =
  1.106. **Keduanya tidak boleh dijumlahkan** — keduanya mengukur hal berbeda.
- **`geography_level`:** `regency` = 2.056, `province` = 152, `national` = 4.
- **`observation_year`:** 2026 = 1.106, 2025 = 1.106.
- **`qc_flag`:** `ok` = 2.148, `source_value_missing` = **36**, `ambiguous_truncated_source_name` = 28.

36 baris `NULL` pada `backlog_1` **bukan nol** — nilainya memang tidak tersedia di
sumber, dan membacanya sebagai nol akan menghasilkan distorsi turunan.

#### Rincian `gold_supply_project_latest` (34.470 baris)

Tabel terbesar, menyimpan **status terakhir tercatat per proyek** dengan kolom
provenance `regency_code_source`, `geography_mapping_status`, `is_official_code`,
`join_eligible`, `state_as_of`, `state_as_of_month`, `state_year`, `age_months`.

**Aturan semantics yang wajib dipatuhi:** kolom `metric_basis` berisi literal
`latest_recorded_state_not_stock` (terverifikasi: satu nilai unik di seluruh tabel).
Tabel ini **bukan stok rumah tersedia** dan tidak boleh dibagi terhadap backlog
rumah tangga. Sumber Tapera memang hanya mencatat status proyek, sehingga membacanya
sebagai stok menghasilkan kesimpulan yang salah.

#### Traceability

Setiap tabel Gold membawa kolom `decision_status` yang menandai apakah substansinya
sudah final atau masih menunggu tanda tangan manusia (lihat tabel pada bagian "Prinsip Arsitektur"). Kolom
provenance lain juga ada di setiap fact: `source_table`, `source_file`,
`source_dataset`, `source_institution`, `retrieved_at_utc`, `metric_class`,
`metric_basis`, `is_stock_snapshot`.

#### Mengapa Parquet, bukan Delta

Tabel Gold dibangun ke **Parquet** (bukan Delta) di `data/gold/parquet/`. Alasannya
praktis: Gold adalah lapis yang consumed oleh pandas (API), dashboard, dan model ML —
semuanya cukup dengan pembaca Parquet. Silver butuh Delta karena Spark menulisnya
ulang secara *upsert*; Gold tidak pernah ditulis ulang, jadi tidak butuh riwayat
versi.

#### Modul Validasi

Validator `scripts/validate_gold.py` menjalankan **128 uji kontrak** (T-*) dengan
hasil **124 PASS / 4 WARNING / 0 FAIL** pada build terakhir
(`data/audit/gold/gold_validation.json`, generated 2026-12-01T07:38:33Z).

Cakupan uji: jumlah baris per tabel, keunikan surrogate key, kelengkapan dan
kelayakan join antar tabel, konsistensi nilai anomali, kesesuaian nilai dengan
atribut `decision_status`, dan ketidakterusan dari aturan yang ditulis di kontrak.

**Empat WARNING yang tersisa bukan kegagalan data.** Semuanya pengingat bahwa empat
keputusan governance (D1-f, D2, D3/D3-g, D4) belum ditutup manusia. Karena itu
`--stages validate` di CI **tidak menggagalkan** pada warning — hanya pada FAIL.

#### Modul Jejak Audit

Enam berkas di `data/audit/gold/`:

| Berkas | Isi | Dipakai untuk |
|---|---|---|
| `gold_pipeline.log` | Log seluruh tahap: timestamp, status, durasi | Melacak urutan dan lama tiap tahap |
| `gold_pipeline_runs.csv` | Satu baris per tahap per run | Statistik dan histori kegagalan |
| `gold_validation.json` | Hasil 128 uji kontrak | Membuktikan kualitas data |
| `gold_fingerprint.json` | sha256 file + sha256 konten stabil + penanda identik/tidak | Membuktikan idempotensi |
| `gold_build_audit.json` | Baris, kolom, sha256, lama build per tabel | Melacak perubahan struktural |
| `silver_digest.json` | sha256 per file Silver | Mendeteksi Silver berubah → Gold perlu dibangun ulang |

Tersedia pula `silver_content_fingerprint.json` — digest isi 18 tabel Silver, dipakai
untuk membandingkan baseline pasca-CACM.

**Bukti idempotensi (18 November 2026).** Tiga run berturut-turut: run G (rebuild),
run H (rebuild), run I (tanpa `--force`). Run G dan H menghasilkan konten 10 tabel
yang **identik** (`identical_to_previous_run=True`, kolom waktu build dikecualikan);
run I **melewati** build Gold (SKIP). Silver 18/18 identik dengan baseline
pasca-CACM.

#### Modul Konsumsi: Gold API

Modul konsumsi mengubah tabel Gold menjadi layanan yang bisa dipanggil tanpa perlu
tahu detail penyimpanan. Inti API adalah **satu fungsi murni**:

```python
route(method: str, path: str, params: dict | None = None) -> tuple[int, dict]
```

Fungsi ini sengaja dipisah dari HTTP server-nya. Secara lokal dipakai server stdlib
Python (`python3 scripts/gold_api.py --serve --port 8080`), sedangkan di cloud setiap
rute menjadi satu Azure Function yang memanggil fungsi `route()` yang sama persis.
Dengan begitu frontend tidak pernah berubah akibat perpindahan transport, dan logika
bisnis API tidak terduplikasi.

**Empat belas rute**, diverifikasi dengan `python3 scripts/gold_api.py --selftest`
(hASIL **14/14 OK**):

| Rute | Isi |
|---|---|
| `/`, `/health` | Health check |
| `/tables` | Daftar tabel Gold yang tersedia |
| `/price-index` | Indeks harga properti residensial |
| `/price-growth` | Pertumbuhan indeks |
| `/price-trend` | Deret waktu indeks + pertumbuhan |
| `/city-comparison` | Perbandingan antar kota |
| `/backlog` | Kebutuhan perumahan |
| `/housing-condition` | Kondisi perumahan |
| `/socioeconomic` | Konteks sosial ekonomi |
| `/supply` | Proyek perumahan dan supply tercatat |
| `/geo` | Dimensi wilayah |
| `/periods` | Dimensi waktu |
| `/exceptions` | Karantina wilayah |

Semua rute **read-only**; tidak ada rute yang menulis, mengubah, atau menghapus data.
Batas `limit` default 500, maksimum 5.000 baris per respons.

#### Modul Prediksi (Anggota 3)

- **Model:** Ridge regresi multi-horizon (`h=1`, `h=2`, `h=4`), dipilih lewat
  *expanding-window cross-validation* dengan 4 fold. Champion: `Ridge_a1` untuk h=1,
  `Ridge_a10` untuk h=2 dan h=4.
- **8 fitur:** `index_value`, `bi_qoq_pct`, `bi_yoy_pct`, `rolling_mean_bi_qoq_4q`,
  `quarter_sin`, `quarter_cos`, `geography_code`, `building_type`.
- **Model info:** MAE 0,4966 · RMSE 0,7810 (h=1, 126 baris panel); MAE 0,7408 ·
  RMSE 1,0735 (h=2, 119 baris); MAE 0,9829 · RMSE 1,3581 (h=4, 116 baris).
- **API:** FastAPI dengan 4 endpoint — `/health`, `/forecast/predict`,
  `/forecast/model-info`, `/forecast/monitoring`.
- **Adapter cloud:** `azure_prediction_api/` (Azure Functions Python v2, runtime
  `scikit-learn==1.9.1`).
- **Monitoring:** modul deteksi drift dan monitoring performa + retrraining
  terkontrol.

**Filter wajib sebelum model dipakai** (hasil handoff `docs/anggota_3_ml_handoff.md`):

1. Indeks basis 2018 = 100 — **indeks, bukan harga rupiah**.
2. Wajib filter satu `vintage` (2026Q3), jangan gabung dua vintage.
3. Buang 16 baris anomali Samarinda (`is_forecasting_eligible=False`).
4. 256 baris `multi_city_aggregate` bukan entitas kota.
5. 417 baris `qc_flag='carried_forward'` bukan observasi baru.
6. `growth_recomputed_pct` NULL untuk 612 dari 2.448 baris panel kota (25%) — jangan
   dipakai sebagai fitur utama; pakai `growth_value_pct` (publikasi, lengkap).

Panel kota setelah filter: 17 kota × 4 tipe × 18 triwulan (2022Q2–2026Q3) = 971 baris
(qoq terisi 903, target h4 701). Model harus berbasis *feature-based panel regression*,
bukan *time-series deep learning*.

#### Modul Penyajian Dashboard (Anggota 2)

Aplikasi **React + TypeScript + Vite + Tailwind + Recharts**, 5 modul:

| Modul | Isi |
|---|---|
| Ringkasan | KPI makro & nasional |
| Pasar | 17 kota BI, YoY/QoQ |
| Kebijakan | Backlog 1/2, kondisi, BPS |
| Supply | 34.470 proyek tercatat |
| Prediksi | Integrasi ML Anggota 3 |

Ditambah komponen `GovernanceModal.tsx` (modal Audit Governance), `KpiCard.tsx`, dan
`ProvenanceFooter.tsx`. Frontend membaca Gold API dan Prediction API secara langsung,
dengan *fallback* ke bundel agregat statis (`/data/dashboard_aggregates.json`) saat API
tidak terjangkau. Konfigurasi env: `VITE_DATA_API_URL`, `VITE_PREDICT_API_URL`, dan
`frontend/public/staticwebapp.config.json` untuk Azure Static Web Apps.

#### Modul Orkestrasi

Tiga lapis orkestrasi, dari yang paling sederhana:

**Lokal — 5 tahap berurutan.** `scripts/run_gold_pipeline.py` dengan
`STAGES = ["raw", "silver", "gold", "validate", "finger"]`:

| # | Tahap | Apa yang dilakukan | Prasyarat |
|---|---|---|---|
| 1 | `raw` | Verifikasi checksum 33 file raw vs `data/metadata/checksums.csv` | Manifest ada |
| 2 | `silver` | Hitung digest sha256 per file Silver, deteksi file berubah (tanpa Spark — ringan) | Tanpa Spark |
| 3 | `gold` | Backup artefak Gold lama, lalu build 10 tabel Gold ke Parquet | Tahap `silver` OK |
| 4 | `validate` | Validator kontrak Gold, 128 uji T-* | Parquet Gold ada |
| 5 | `finger` | Fingerprint sha256 tiap file + sha256 konten stabil, bandingkan dengan run sebelumnya | Tahap `gold` OK |

Exit code: `0` sukses, `1` ada tahap gagal, `2` salah pakai argumen.

**Aturan idempotensi.** Tahap `gold` **dilewati** bila digest Silver tidak berubah
dan artefak Gold sudah ada; pakai `--force` untuk rebuild. Silver punya entry point
sendiri dan **dilarang** memakai `--clean`.

**Backup otomatis.** Sebelum Gold ditimpa, artefak lama dicadangkan ke
`backups/ProjectCloud_gold_<YYYYMMDD_HHMMSS>/` berisi `parquet/`, `gold_fingerprint.json`,
`gold_validation.json`, `gold_build_audit.json`. **Backup tidak pernah dihapus** oleh
pipeline. Pemulihan manual: `cp backups/.../parquet/*.parquet data/gold/parquet/`.

**Silver — 8 langkah** (lihat bagian "Modul Silver").

**Cloud — ADF + Synapse** (lihat bagian "Arsitektur Cloud Azure").

#### Modul CI/CD

`.github/workflows/ci.yml` — gate otomatis pada setiap push dan pull request ke
`main`, dengan `concurrency` group yang membatalkan run lama yang masih berjalan.

Dua job:

| Job | Isi | Kenapa tidak ada Spark |
|---|---|---|
| `test` | `python -m pytest tests/ -q` (test suite ML & Prediction API) | — |
| `validate-gold` | `python scripts/run_gold_pipeline.py --stages validate` | Validasi kontrak tidak butuh Spark |

**Tidak ada job Silver penuh di CI** dengan alasan yang eksplisit dan benar: build
Silver butuh pyspark + JDK 17 + jar Delta + unduhan dari BPS/BI, dan kegagalan
biasanya karena jaringan, bukan karena kode. Jalur itu milik ADF di Azure.

Catatan operasional yang sudah dipelajari: `ml/evaluate.py` mengimpor matplotlib di
level modul, tapi `requirements-api.txt` tidak mendaftarkannya — CI memasang
`matplotlib==3.11.0` secara eksplisit. `pytest` juga perlu dipasang eksplisit karena
tidak ada di `requirements`.

---

### Arsitektur Cloud Azure

#### Komponen dan Status Nyata

Subscription **Azure for Students** (`6a6d3716`), tenant `a9f1c4f7`, region
**`francecentral`**. Tabel berikut adalah status **terverifikasi langsung** pada
1 Desember 2026.

| Komponen | Nama | Peran | Status |
|---|---|---|---|
| Resource Group | `rg-projectcloud` | Wadah semua sumber daya | Sudah ada |
| Storage Account | `stgprojectcloud` | ADLS Gen2, HNS aktif, TLS 1.2, public blob access **dimatikan** | Sudah ada |
| Blob container | `bronze`, `silver`, `gold`, `audit`, `metadata` | Satu container per lapis | 5 container ada |
| ADLS Filesystem | `synapse` | Home filesystem Synapse workspace | Sudah ada |
| Synapse Workspace | `ws-projectcloud` | Host Spark pool + notebook | Sudah ada |
| Spark Pool | `sparkpc` | Small, fixed 3 node, auto-pause 5 menit, Spark 3.4, Delta aktif | Sudah ada |
| Key Vault | `kv-projectcloud` | RBAC enabled | Sudah ada |
| Data Factory | `adf-projectcloud` | Orkestrasi pipeline | Sudah ada |
| ADF linked service | `LS_ADLS_Bronze/Silver/Gold`, `LS_Synapse_Workspace` | Koneksi storage (MSI) + workspace Synapse (MSI, tipe `AzureSynapseArtifacts`) | 4 ter-deploy |
| ADF pipeline | `PL_EndToEnd` | Orkestrasi end-to-end Bronze → Silver → Gold dalam satu pipeline | 1 ter-deploy |
| ADF pipeline (smoke, sementara) | `PL_EMPTY`, `PL_SMOKE` | Uji wiring ADF → notebook → Spark → ADLS | Sudah pernah dieksekusi, lalu dihapus setelah pengujian |
| ADF dataset | `DS_Bronze_Raw`, `DS_Silver_Delta`, `DS_Gold_Parquet` | Definisi himpunan data | 3 ter-deploy |
| ADF trigger | `TR_Daily_Refresh` | Harian 02.00 WIB (SE Asia Standard Time) | Ter-deploy, `runtimeState: Started`, eksekusi pertama dijadwalkan 2 Desember 2026 |
| Synapse notebook | `nb_bronze_ingest`, `nb_bronze_verify`, `nb_silver_build`, `nb_gold_build` | Pembungkus pemanggilan script | 4 ter-import |
| Synapse notebook (smoke, sementara) | `nb_smoke`, `nb_root_test` | Uji mount container + penemuan folder repo | Sudah pernah dieksekusi, lalu dihapus |

#### Kenapa 5 container, bukan 3

Bronze/Silver/Gold adalah layer Medallion, sedangkan `audit` dan `metadata` adalah
artefak operasional. Pemisahan ini memungkinkan lifecycle policy diterapkan terpisah:
layer data immutable bisa membeku, sementara `audit`/`metadata` tetap ditulis setiap
run.

#### Kenapa region France Central

Bukan preferensi latency, tapi **batasan Azure Policy**. Policy
`sys.regionrestriction` ("Allowed resource deployment regions") pada subscription ini
hanya mengizinkan lima region: `italynorth`, `germanywestcentral`, `switzerlandnorth`,
`norwayeast`, `francecentral`. `eastasia` dan `indonesiacentral` **ditolak** policy.
Kelima region yang diizinkan semuanya mendukung Synapse workspace, spark pool,
storage account, dan Data Factory (dicek lewat `az provider show`), jadi tidak perlu
request ke Azure support. France Central dipilih di antara lima itu sebagai yang
terdekat dengan lokasi tim (Aix-Marseille), jadi akses portal dan debugging notebook
paling cepat.

**Semua resource harus satu region.** Kalau Synapse dan storage beda region, setiap
commit Delta melewati WAN — Spark menulis ke storage di region lain.

#### Kenapa Spark Pool, bukan Databricks

Keputusan final, sudah dipakai di JSON ADF di repo ini. Alasannya praktis: di
Synapse, Delta Lake sudah aktif di image sehingga tidak perlu jar Delta terpisah,
sedangkan konfigurasi Spark pool + notebook adalah paket yang tersedia langsung di
subscription Azure for Students.

#### Kenapa lima container dipetakan ke subfolder `data/`

Di lokal, semua script menghitung path dari `ROOT`. Di cloud, container di-*mount* ke
subfolder di bawah `PROJECTCLOUD_DATA_ROOT` **dengan nama subfolder yang sama dengan
layout lokal** (`data/raw`, `data/silver`, `data/gold`, `data/audit`, `data/metadata`).
Peta ini ada di `scripts/_cloud_lib.py` dan `config/cloud.json`:

```python
CONTAINERS = {
    "bronze": "raw",
    "silver": "silver",
    "gold": "gold",
    "audit": "audit",
    "metadata": "metadata",
}
```

Dengan begitu script tidak perlu diubah sama sekali untuk berpindah lokasi data.

#### Pemetaan Path Lokal–Cloud

```
Lokal                          Cloud
<repo>/data/raw         ←→     /mnt/projectcloud/data/raw      → abfss://bronze@stgprojectcloud.dfs.core.windows.net
<repo>/data/silver      ←→     /mnt/projectcloud/data/silver   → abfss://silver@...
<repo>/data/gold        ←→     /mnt/projectcloud/data/gold     → abfss://gold@...
<repo>/data/audit       ←→     /mnt/projectcloud/data/audit    → abfss://audit@...
<repo>/data/metadata    ←→     /mnt/projectcloud/data/metadata → abfss://metadata@...
```

**Kenapa tidak memakai `abfss://` langsung sebagai path?** Script Python memakai
`pathlib` untuk membaca file raw (XLSX, ZIP, PDF) dan `openpyxl`/`pandas` untuk
mem-parsingnya. Path `abfss://` hanya bisa dibaca Spark, bukan oleh library file
biasa. Karena Bronze berisi file yang dibaca Python, container harus di-*mount* ke
filesystem node Synapse. Konsekuensinya: script Silver/Gold yang menulis lewat Spark
langsung ke path mount tetap aman, karena Spark menulis lewat driver node yang sama.

#### Empat Jebakan Teknis

#### 1. Subproses = sesi Spark baru tanpa master.
Session Spark Synapse hanya hidup di proses notebook. Kalau `run_silver_pipeline.py`
memanggil `build_silver_bi.py` lewat `subprocess`, subproses itu akan membuat session
sendiri, tidak menemukan master, dan gagal. Solusi: jalankan langkah **in-process**
(`_run_step_inprocess()` di Silver, `_run_script()` di Gold). Ini memengaruhi dua
file: `scripts/run_silver_pipeline.py` dan `scripts/run_gold_pipeline.py`.

#### 2. `relative_to(ROOT)` melempar ValueError.
Kalau `PROJECTCLOUD_DATA_ROOT` menunjuk ke `/mnt/...` (di luar repo),
`path.relative_to(ROOT)` gagal. Helper `rel()` mengembalikan path penuh dalam kasus
itu, path relatif kalau masih di dalam repo. Berlaku di `_pipeline_lib.py`,
`_silver_lib.py`, `_gold_lib.py`.

#### 3. Image Synapse tanpa binary `curl`.
Fungsi `curl()` di `_pipeline_lib.py` punya fallback ke `urllib`. Ditemukan karena
environment Synapse Spark tidak selalu menyertakan binary `curl`.

#### 4. Delta di image Synapse sudah aktif.
Session lokal butuh jar Delta dari `libs/` plus JDK 17. Di cloud, session diambil dari
pool yang sudah membawa Delta, sehingga `spark_session()` melewati konfigurasi
master/jars lokal ketika `PROJECTCLOUD_SPARK_MODE=synapse` diset.

#### Otorisasi

**Semua linked service ADF memakai Managed Identity**, sehingga tidak ada secret
sama sekali di repo — aman untuk Git-sync dari folder `adf/`. Role assignment yang
terpasang (terverifikasi per container `bronze`):

| Principal | Role | Scope |
|---|---|---|
| Synapse workspace MSI (`dec2ba6a-…`) | Storage Blob Data Contributor | 5 container, satu per satu |
| ADF factory MSI (`1f2c3564-…`) | Storage Blob Data Contributor | 5 container, satu per satu |
| ADF factory MSI | Key Vault Secrets User | `kv-projectcloud` |

Peran Storage Blob Data Contributor diberikan **per container**, bukan di seluruh
subscription. Alasan: Contributor biasa tidak cukup — Spark/Synapse menulis Delta dan
Parquet butuh izin *data plane*, bukan *control plane*.

#### Urutan Orkestrasi

```
TR_Daily_Refresh  (harian 02.00 WIB, SE Asia Standard Time)
  └─ PL_EndToEnd
       ├─ Download_All_Sources  → nb_bronze_ingest   (unduh 33 sumber → container bronze)
       ├─ Verify_Checksum       → nb_bronze_verify   (gerbang checksum 33 file raw)
       ├─ Build_Silver          → nb_silver_build     (18 tabel Delta + validate_silver)
       └─ Build_Gold            → nb_gold_build       (10 tabel Parquet + 128 uji + fingerprint)
```

Ketergantungan ditegakkan eksplisit lewat `dependsOn` dengan kondisi `Succeeded`,
sehingga Silver hanya jalan bila Bronze sukses, dan Gold hanya jalan bila Silver
sukses.

**Empat notebook Synapse** (`synapse/notebooks/`), isinya **tidak memuat logika
bisnis** — hanya mount, set env var, panggil script:

| Notebook | Activity di `PL_EndToEnd` | Isi |
|---|---|---|
| `nb_bronze_ingest.ipynb` | `Download_All_Sources` | Unduh 33 sumber → container `bronze` |
| `nb_bronze_verify.ipynb` | `Verify_Checksum` | Gerbang checksum 33 file raw |
| `nb_silver_build.ipynb` | `Build_Silver` | 18 tabel Delta + `validate_silver` |
| `nb_gold_build.ipynb` | `Build_Gold` | 10 tabel Parquet + validator 128 uji |

Tiap notebook punya **sel bootstrap pertama** yang menarik bundle repo dari container
`metadata` bila folder repo tidak ada di node Spark, sehingga Synapse **tidak wajib**
di-*link* ke GitHub. Sel itu mencari folder repo lewat marker `scripts/_cloud_lib.py`
di beberapa kandidat (`PROJECTCLOUD_REPO_ROOT`, `/mnt/projectcloud/repo`,
`/workspace/ProjectCloud`, `/home/code/projectcloud`, plus direktori kerja dan
parent-nya). Kalau gagal menemukan repo, notebook berhenti dengan pesan yang menyebut
`PROJECTCLOUD_REPO_ROOT`.

#### Environment variable di Synapse

| Variable | Nilai | Sumber |
|---|---|---|
| `PROJECTCLOUD_DATA_ROOT` | `/mnt/projectcloud/data` | Pipeline Spark (Configuration) |
| `PROJECTCLOUD_SPARK_MODE` | `synapse` | Pipeline Spark (Configuration) |
| `PROJECTCLOUD_STORAGE_ACCOUNT` | `stgprojectcloud` | Pipeline Spark (Configuration) / `config/cloud.json` |
| `PROJECTCLOUD_REPO_ROOT` | (opsional) | Pipeline Spark (Configuration) |

Env var selalu menang atas `config/cloud.json`, jadi nilai di konfigurasi Spark pool
bersifat opsional.

#### Reproduksi lokal vs cloud

| Aspek | Lokal | Cloud |
|---|---|---|
| Pemicu | `python3 scripts/run_silver_pipeline.py` | ADF trigger harian 02.00 WIB |
| Penyimpanan | `<repo>/data` | ADLS Gen2, 7 container |
| Spark | `local[2]`, JDK 17 + jar Delta di `libs/` | Spark pool Synapse |
| Kode | identik | identik |
| Output Silver | 18 tabel Delta | 18 tabel Delta, **byte berbeda** |
| Output Gold | 10 tabel Parquet | 10 tabel Parquet, isi identik |

Yang **tidak** identik adalah byte Delta. Delta menyimpan state internal
(`_delta_log`) yang berbeda antar write, jadi perbandingan byte Silver lokal vs
cloud tidak valid. Yang valid: skema, jumlah baris, dan isi tabel Gold.

---

### Batas Arsitektur dan Status Eksekusi

#### Tabel Status (sudah dan belum)

| Komponen | Status terverifikasi |
|---|---|
| Pipeline lokal Bronze → Silver → Gold | **Berjalan dan terverifikasi.** Build terakhir: 10 tabel Gold, 49.394 baris; validator 124 PASS / 4 WARNING / 0 FAIL |
| Idempotensi pipeline | **Terbukti.** Tiga run berturut-turut: dua build ulang menghasilkan konten identik, run ketiga tanpa `--force` melewati build (SKIP) |
| API Gold | **Berjalan.** Selftest 14/14 OK; 14 rute read-only |
| CI/CD | **Berjalan.** 2 job pada setiap push/PR ke `main` |
| Mekanisme orkestrasi ADF | **Terbukti berjalan.** 16 pipeline run pada 1 Desember 2026: `PL_EMPTY` 8× Succeeded (pipeline kosong dipicu `ScheduleTrigger`), `PL_SMOKE` 8× Failed (activity `SynapseNotebook` masuk ke runtime Spark, sesi terbentuk, gagal karena `synapseutils` tidak ada di image default) |
| Bronze → Silver → Gold di Azure | **Berjalan dan terverifikasi (2026-12-05).** Run `7cf2ff46-f07f-11f1-a1b7-105107154b0e`: `Download_All_Sources`, `Verify_Checksum`, dan `Build_Silver` `Succeeded`; run `9e62b730-f083-11f1-9c7c-105107154b0e` (`PL_GoldOnly`): `Build_Gold` `Succeeded`. Isi ADLS: bronze 38 blob, processed 33, metadata 13, silver 160, gold 11, audit 23 |
| Trigger `TR_Daily_Refresh` | **Dihentikan** — `runtimeState: Stopped` (dicek ulang 2026-12-05), sengaja dimatikan untuk menekan biaya credit subscription |
| Role assignment | **Terpasang** per container untuk kedua MSI, terverifikasi lewat `az role assignment list` |
| Pembacaan secret Key Vault dari mesin lokal | **Ditolak** (RBAC, caller bukan anggota role). Tidak menghambat ADF karena linked service memakai MSI |
| Backup blob versioning | **Tidak bisa diaktifkan.** Error `FeatureNotSupportedForAccount: Versioning is not supported for the account`. Terbukti empiris: akun tanpa HNS di subscription yang sama versioning-nya **berhasil**. Mitigasi belum dicari |
| Package repo ke ADLS | **Sudah** — `metadata/repo/projectcloud.tar.gz` (173.251 byte) ada di container |

#### Celah Arsitektural Terbuka

**`data/processed/` sudah punya container sendiri; yang belum adalah
otomatisasi langkah penghasilannya.**

Container `processed` sudah ada di ADLS (33 blob CSV turunan) dan sudah
dipetakan di `config/cloud.json`. Notebook Silver menarik container itu ke disk
node sebelum pipeline dijalankan, jadi langkah Silver yang membaca CSV turunan
BPS dan backlog SP2026 punya datanya di cloud.

Yang belum: dua skrip penghasil CSV turunan itu —
`parse_bps_statistics_tables.py` (10 tabel statistik) dan
`extract_sp2026_backlog.py` (backlog Statistik Perumahan 2026) — **bukan**
bagian dari 8 langkah `run_silver_pipeline.py`. Sekarang isinya diunggah dari
mesin lokal, belum dijalankan sendiri di dalam pipeline cloud. Opsi perbaikan:

| Opsi | Cara | Konsekuensi |
|---|---|---|
| A | Upload CSV turunan dari mesin lokal sebelum pipeline jalan | Sudah dilakukan per 2026-12-05; langkahnya manual tapi idempotent |
| B | Masukkan kedua skrip parsing sebagai langkah Silver tersendiri (posisi sebelum `build_silver_bps`) | Pipeline Silver jadi 10 langkah; logika tetap di `scripts/`, bukan notebook |

Keduanya keputusan yang masuk lingkup `docs/cloud_architecture.md` dan
`config/cloud.json`.

#### Batasan Lain

**ADF tidak dapat membuat linked service bertipe `AzureSynapseSpark`.** ARM
api-version 2018-06-01 tidak mengenal tipe tersebut; error yang muncul adalah
`Invalid type 'AzureSynapseSpark' is provided in 'linkedServices'`. Jalur yang dicoba
dan gagal: ARM `PUT` (semua api-version), `az datafactory linked-service create`
(extension 1.0.4 hanya menerima string JSON inline, bukan `@file`), dan ADF data
plane (`adf-projectcloud.francecentral.datafactory.azure.net` — host hidup, tapi 403
karena audience `https://datafactory.azure.net` dan `https://adf.azure.com` tidak
terdaftar di tenant ini; token `https://management.azure.com` ke data plane juga 403).

**Solusi yang sudah diterapkan:** berganti ke tipe `AzureSynapseArtifacts` dengan
autentikasi MSI, dan artefak ADF sekarang berhasil ter-deploy lewat ARM `PUT` dengan
urutan wajib: linked service → dataset → pipeline → trigger. Pipeline mereferensikan
linked service, jadi urutannya tidak boleh dibalik.

**Bentuk activity Synapse Notebook.** ADF Studio menulis activity Synapse Notebook
dengan `referenceName` dibungkus `{"value": ..., "type": "Expression"}`. Bentuk ini
wajib — kalau `referenceName` ditulis sebagai string polos, ARM saat publish mencoba
memvalidasinya sebagai artifact milik factory dan gagal dengan
`invalid reference '<nama>'`. Template di `adf/pipeline/` sudah mengikuti bentuk
resmi tersebut.

**Pipeline data proyek sudah dieksekusi di Azure (5 Desember 2026).**
Mekanismenya dulu dibuktikan lewat smoke run: delapan run `PL_SMOKE` gagal
karena activity Synapse Notebook harus ditulis sebagai nama pendek
`"SynapseNotebook"` (bukan path ARM lengkap, yang ditolak runtime dengan
`Activity 'Run_Smoke' has unrecognized activity type`), dan pustaka
`synapseutils` tidak ada di image Spark Synapse default sehingga
`import synapseutils` gagal di dalam notebook. Keduanya sudah diperbaiki di
sisi yang benar — di `scripts/` dan sel bootstrap notebook, bukan di
konfigurasi ADF.

Run `7cf2ff46-f07f-11f1-a1b7-105107154b0e` lalu membawakan pipeline proyek
menuju `Succeeded` sampai tahap Silver, dan run
`9e62b730-f083-11f1-9c7c-105107154b0e` (`PL_GoldOnly`) menyelesaikan tahap
Gold. Repo dibaca di node Spark lewat bundle `projectcloud.tar.gz` di container
`metadata`, bukan lewat Git sync — jadi ambiguitas nama `LS_Synapse_Workspace`
vs folder `synapse/` tidak menjadi penghalang.

---

### Sumber Verifikasi

#### Repo `hifell/ProjectCloud` (commit `27613c6`)

| Data | Sumber |
|---|---|
| 33 file raw + manifest 33 entri | `data/metadata/checksums.csv` |
| Sebaran file per lembaga | `data/raw/{bank_indonesia,bps,bp_tapera}/` |
| Ukuran lapis (167/42/4,9 MB) | `du -sm data/raw data/silver data/gold` |
| 18 tabel Silver + 8 langkah | `scripts/run_silver_pipeline.py` (`STEPS`, `SILVER_TABLES`) |
| 5 tahap pipeline Gold | `scripts/run_gold_pipeline.py` (`STAGES`) |
| Baris & kolom per tabel Gold | `data/audit/gold/gold_build_audit.json` |
| 128 uji, 124/4/0 | `data/audit/gold/gold_validation.json` (2026-12-01T07:38:33Z) |
| 14 rute API | `scripts/gold_api.py`; `python3 scripts/gold_api.py --selftest` → 14/14 OK |
| `series_type`, `qc_flag`, `decision_status` | Query langsung ke Parquet Gold |
| 17 kota + 2 agregat | `gold_price_index.parquet`, kolom `series_type` |
| 16 anomali Samarinda | `gold_price_growth.parquet`, `qc_flag='anomaly_rebase_2002_2018'` |
| `metric_basis` tunggal | `gold_supply_project_latest.parquet`, nilai unik `latest_recorded_state_not_stock` |
| 26/3/2/1 `jenis_perubahan` | `dim_wilayah_successor.parquet` |
| Status validasi 2.678/553/4 | `dim_geo.parquet`, kolom `validation_status` |
| Model ML + 4 fold CV | `models/ihpr/registry.json` |
| CI/CD | `.github/workflows/ci.yml` |
| Env var + peta container | `scripts/_cloud_lib.py`, `config/cloud.json`, `.env.example` |
| Empat notebook | `synapse/notebooks/*.ipynb` |
| Struktur ADF | `adf/pipeline/`, `adf/dataset/`, `adf/linkedService/`, `adf/trigger/` |
| Manifest repo bundle | `metadata/repo/projectcloud.tar.gz` (173.251 byte) |

#### Subscription Azure (verifikasi live 1 Desember 2026)

| Data | Perintah |
|---|---|
| 5 resource | `az resource list --resource-group rg-projectcloud` |
| 7 container | `az storage container list --account-name stgprojectcloud` |
| Parameter Spark pool | `az synapse spark pool show` → Small, 3 node, auto-pause 5, Spark 3.4 |
| 4 notebook | `az synapse notebook list --workspace-name ws-projectcloud` |
| 4 sesi Spark, state `killed` | `az synapse spark session list --spark-pool-name sparkpc` |
| 4 linked service, 4 pipeline proyek, 3 dataset, 1 trigger | ARM `GET` pada sub-resource ADF |
| 16 pipeline run (8 Succeeded, 8 Failed) | `az datafactory pipeline-run query-by-factory --resource-group rg-projectcloud` |
| Trigger dihentikan | ARM `GET` trigger → `runtimeState: Stopped` |
| Pipeline proyek | ARM `GET` pipelines → `PL_EndToEnd` dan `PL_GoldOnly`, keduanya sudah punya run sukses |
| Isi container | `az storage blob list` → bronze 38, processed 33, metadata 13, silver 160, gold 11, audit 23 blob |
| Role per container | `az role assignment list --scope .../containers/bronze` → 2 principal |
| Key Vault role | `az role assignment list --scope .../vaults/kv-projectcloud` → ADF MSI |
| Baca secret KV | `az keyvault secret list` → Forbidden (RBAC) |
| Subscription & tenant | `az account show` → Azure for Students, tenant `a9f1c4f7` |

#### Guideline

`FinalProject_2026ganjil_Background-Theory_A_6.pdf` — BAB III METODOLOGI (hlm. 28)
menguraikan lima sub-bab dan indikator tiap sub-bab; BAB II untuk pemeriksaan
struktur sub-bab.
