# Simulasi Tanya Jawab — Presentasi Tim

> 30 pertanyaan yang paling mungkin diajukan dosen/penguji, dengan jawaban siap pakai.
> **Aturan main:** kalau tidak tahu, bilang "itu di luar cakupan yang kami kerjakan, tapi here's yang
> kami lakukan" — jangan mengarang angka.

---

## A. Metodologi & Arsitektur

### A1. "Kenapa pilih Medallion Architecture? Kenapa tidak langsung warehouse saja?"

Medallion dipilih karena tiga sumber data punya **siklus_refresh dan struktur yang berbeda**, dan karena
ada **cacat data yang harus dikarantina, bukan dibuang**. Arsitektur Bronze→Silver→Gold memaksa
pemisahan itu eksplisit:

- **Bronze** menyimpan apa adanya + checksum, jadi bisa selalu kembali ke sumber.
- **Silver** menyimpan data yang sudah bersih **dan masih bisa dikoreksi** (Delta Lake, time-travel).
- **Gold** menyimpan data yang sudah difilter sesuai kebutuhan consumption — dan hanya itu.

Warehouse tunggal (ODS+EDW) akan memaksa semuacacat itu ikut terbawa ke tabel yang dikonsumsi user.
Medallion memungkinkan Silver menyimpan 13 baris pengecualian **tanpaRpenghapusan**, sehingga
`gold_geography_exceptions` tetap bisa diaudit.

**Bukti:** `docs/gold_layer_design.md`, `docs/silver_layer_stack.md`.

---

### A2. "Kenapa Silver pakai Delta Lake, tapi Gold pakai Parquet?"

Keduanya punya alasan berbeda, dan alasannya **bukan_'_'tetap**:

- **Silver → Delta**: butuh **ACID transaction** (Silver dibangun dalam 8 langkah; kalau langkah 5 gagal,
  tabel tidak boleh setengah jadi), **time-travel** (bisa baca ulang versi tabel Silver kapan pun untuk
  audit), dan **schema evolution** (saat remediasi Silver v2 menambah kolom, data lama tetap terbaca).
- **Gold → Parquet**: consumer-nya dashboard dan API yang **cuma baca**. Tidak perlu transaksi, tidak perlu
  update. Yang dibutuhkan adalah **ukuran kecil dan baca cepat tanpa Spark** — 10 tabel, 49.394 baris,
  total **4,9 MB**, bisa dibuka langsung oleh `pandas.read_parquet`.

Delta di Gold akan jadi over-engineering: menambah bobot metadata tanpa manfaat.

---

### A3. "Apa itu idempotensi dan bagaimana Anda membuktikannya?"

Idempotensi = menjalankan pipeline berulang kali dengan input sama menghasilkan **output konten yang identik**.
Tanpa itu, hasil antar run tidak bisa dibandingkan, artefak tidak bisa di-backup dengan aman, dan
"pipeline berhasil" jadi tidak berarti apa-apa.

**Bukti kami:**
- 3 run berurutan (G rebuild, H rebuild, I tanpa `--force`) → **konten identik**.
- Yang dibandingkan **sha256 per tabel**, bukan file — kolom waktu build dikecualikan.
- **Silver 18/18 identik** baseline pasca-CACM; 33 checksum file raw cocok setiap run.
- **420 file digest** Silver terekam di `data/audit/gold/silver_digest.json`.
- Run tanpa `--force` **SKIP** build — jadi pipeline tidak pernah menimpa hasil yang sudah benar.

---

### A4. "Bagaimana Anda memastikan tidak ada skrip yang merusak data hulu?"

Tiga lapis:

1. **Struktur kode** — Silver punya entry point sendiri (`run_silver_pipeline.py`), pipeline Gold
   **tidak pernah memanggil** entry point Silver. Jadi Gold tidak punya jalur tulis ke Silver.
2. **Audit grep** — dicek bahwa **tidak ada skrip Gold yang menulis ke `data/silver/` atau `data/raw/`**.
3. **Checksum** — 33 file raw dicek sha256 tiap run. Silver tidak pernah berubah tanpa `--force`.

Perubahan Silver v2 (remediasi 7 bug) dilakukan dengan **rebuild penuh**, bukan penambalan in-place.

---

### A5. "Kenapa Silver dibangun ulang dari nol, bukan diperbaiki sebagian?"

Karena sebagian dari 7 bug itu bersifat **semantik**, bukan baris-level:
- Tanggal korup dan label pecahan harus diperbaiki **di transformasi**, bukan di data.
- Rekonsiliasi geografi CACM harus tertanam **di registry**, bukan di hasil akhir.

Perbaikan baris-per-baris akan menyisakan data yang "sudah cleaned tapi-atcara-yang-salah" — sulit
dideteksi dan sulit dipertanggungjawabkan. Rebuild penuh dengan registry CACM tertanam menghasilkan
Silver yang **reproducible**: run berikutnya dari sumber yang sama menghasilkan output yang sama.

---

## B. Kualitas Data

### B1. "Kenapa validator Anda 100% hijau? Apa tidak ada yang ditutup-tutupi?"

Empat keputusan **domain** yang dulu menghambat sudah **ditandatangani manusia** pada
7 Desember 2026, lalu masuk ke kode dan Gold dibangun ulang:

| ID | Isu | Keputusan manusia | Efek ke data |
|---|---|---|---|
| **D1-f** | Primary key final `dim_geo` | disetujui — `geo_key` surrogate per `key_basis` | 3.235/3.235 unik, 0 NULL |
| **D2** | Kontrak backlog: `geography_status`, `coverage_denominator`, `coverage_note` | disetujui | tidak mengubah data |
| **D3 / D3-g** | Tabel proyek supply + kosakata `metric_basis` | disetujui | `latest_recorded_state_not_stock` |
| **D4** | Aturan anomali rebase 2002–2018 | disetujui | 16 baris Samarinda dikeluarkan dari `is_forecasting_eligible` |

Validator sekarang **132 PASS / 0 WARNING / 0 SKIPPED / 0 FAIL**, dan setiap tabel Gold tetap
mencantumkan status keputusannya sendiri di kolom `decision_status` — jadi statusnya terbaca
langsung dari data, bukan dari klaim.

Semua 16 butir checklist (P1–P16) di `docs/gold_human_decision_review.md` dicentang, dan
cross-document consistency check lulus 23/23.
**Silver tidak perlu dibangun ulang.**

---

### B2. "Test regresi backlog Anda 16/17, ada yang FAIL. Berarti ada bug?"

Tidak — dan ini perlu dijelaskan dengan hati-hati. FAIL itu karena **baseline pembanding dibuat
sebelum remediasi CACM**, sementara Silver dibangun ulang 30 November dengan registry CACM tertanam.

**7 tabel yang "berubah" memang berubah disengaja** saat CACM — itu justru hasil yang diharapkan.
Yang salah adalah baseline-nya yang usang, bukan datanya.

Tindakan: **perbarui baseline pasca-CACM**. Data tidak diubah untuk membuat test hijau — kalau
melakukan itu, baru itu bug.

---

### B3. "13 baris geography exception. Kenapa tidak dipaksa terpetakan?"

Karena pemetaan yang keliru lebih berbahaya daripada baris yang karantina. 13 baris itu mencakup
`unmapped_truncated_source_label` (mis. "Kab. Bolaang Mongondow" terpotong), `ambiguous_multi_region`,
`known_source_anomaly`, `settlement_type_not_mappable`.

Yang dilakukan: dicatat di `gold_geography_exceptions` dengan **alasan, source file, vintage, dan
jumlah baris terdampak (833 total)**. Fail yang bisa diinvestigasi jauh lebih berguna daripada
terpetakan yang keliru.

---

### B4. "Bagaimana Anda menangani NULL? Kenapa NULL bukan nol?"

Karena keduanya berbeda secara makna dan punya konsekuensi berbeda:

- **NULL** = tidak ada informasinya (mis. 9 wilayah tidak punya backlog 1 tahun 2026, 18 baris).
- **0** = informasinya ada dan nilainya nol.

Menyamakan keduanya menghasilkan statistik yang salah — dan untuk backlog, menghitung "0" bisa berarti
"tidak ada ATSR di sana" (tidak ada wilayah) yang sangat berbeda dari "nol ATSR" (semua sudah punya).

Aturan ini sudah masuk kontrak, diuji validator, dan ditampilkan di dashboard (496/514 valid + 18 NULL).

---

### B5. "Apa itu fanout join dan bagaimana Anda mencegahnya?"

Fanout = satu baris di tabel kiri jadi banyak baris di hasil join karena baris kanan tidak unik.
Untuk `merge` pandas, penyebab paling umum: **kunci NULL bertemu NULL** — pandas considers `NaN == NaN`
sebagai join, sehingga baris tanpa kode ikut cocok dengan baris tanpa kode lain.

**Pencegahan berlapis:**
1. Filter `is_official_code=True` dan `notna()` **sebelum** `merge`.
2. Join pakai **satu-satu relasi** (bukan many-to-many).
3. **Uji anti-fanout otomatis** di pipeline Anggota 2 — **6/6 PASS** pada 10 tabel Gold:
   jumlah baris sebelum join = jumlah baris sesudah join.

Bukti: `analysis/outputs/eda_summary.json` → `join_integrity`.

---

### B6. "Index harga itu tidak additive. Bagaimana Anda mencegah salah pakai di dashboard?"

Aturannya ada di kontrak dan handoff: **dilarang `sum`/`avg` antar kota**, dan **wajib filter satu
`vintage`** (jangan gabung 2025Q3 dan 2026Q3).

Diimplementasikan berlapis:
- **Gold API** — `/price-trend` punya parameter `vintage`; `/city-comparison` wajib satu `period`.
- **Frontend** — komponen KPI dan chart membaca satu vintage; badge "Vintage 2026Q3" selalu tampil.
- **Handoff** — aturan tertulis di `docs/anggota_2_data_handoff.md` dan
  `docs/anggota_3_ml_handoff.md`, supaya kedua sisi tahu batasannya.

Ada PR lanjutan yang jujur dicatat: `/price-trend` belum menyaring `vintage` (tergabung 2025Q3 &
2026Q3) — sudah dimitigasi di frontend, slated untuk-azureFunctions.

---

## C. Hasil Analisis (Anggota 2)

### C1. "Kenapa backlog 1 dan backlog 2 tidak dijumlahkan?"

Karena keduanya **unit, definisi, dan(always) cakupan yang berbeda**:
- `backlog_1` = **kepemilikan** — rumah tangga yang **tidak memiliki** rumah sendiri.
- `backlog_2` = **kelayakan** — rumah tangga yang **rumahnya tidak layak huni**.

Menjumlahkannya berarti menghitung rumah tangga yang tidak punya rumah **dan** tidak layak huni —
yaitu irisan, bukan penjumlahan. Untuk **irisan** Anda butuh data yang menandai kedua status pada
rumah tangga yang sama, dan itu tidak ada di sumber ini. Menjumlahkan akan **menggandakan** taksiran.

Karena itu kuadran memakai **dua sumbu terpisah** dengan median masing-masing (10,88% dan 24,80%),
dan aturannya dipaksakan di UI lewat banner eksplisit.

---

### C2. "Kenapa pakai median sebagai pembagi kuadran, bukan rata-rata?"

Median lebih tahan terhadap pencilan, dan yang kami gunakan adalah **distribusi rasio backlog per
provinsi**, yang skew ke kanan (beberapa provinsi sangat tinggi). Median 10,88% dan 24,80% dipakai supaya
setiap provinsi berada di sisi yang **wajar secara proporsi** terhadap BASISdata, bukan terhadap
provinsi dengan backlog ekstrem.

Konsekuensinya: kuadran ikut bergerak kalau basis data berubah — dan itu memang kami inginkan,
karakteristik kuadran bukan label permanen.

---

### C3. "Apa insight paling menarik dari hasil analisis?"

Tiga yang bisa dipertanggungjawabkan:

1. **Pasar nasional datar, pasar kota bergerak.** Indeks nasional 2026Q3 = **111,02** (2018=100),
   YoY hanya **+0,6%**. Tapi 17 kota BI ranged dari **+12,40%** kumulatif (Pontianak) sampai
   **+0,66%** (Manado). Artinya makro nasional hampir tidak bisa dipakai untuk membaca dinamika lokal.

2. **Bebanema withheld di kota bukan di desa.** Q1 Tekanan Ganda (10 provinsi) mencakup
   DKI Jakarta dan Jawa Barat — bahkan di provinsi paling padat, tekanan kepemilikan dan
   kelayakan sama-sama di atas median.

3. **Staleness supply itu besar.** Dari 34.470 proyek tercatat, **16.361 (47,5%) berstatus
   >12 bulan** (stale). Konsekuensinya: membaca "supply" tanpa memeriksa `state_as_of` bisa menyesatkan
   — dan dashboard kami memisahkan "Proyek Segar (≤12 bulan)" = **18.109** sebagai KPI tersendiri.

---

### C4. "Mengapa hanya 17 kota, padahal Indonesia ada hundreds kota?"

Cakupan determined oleh **sumbernya**: SHPR Bank Indonesia hanya mensurvei kota-kota tertentu,
dan itu yang jadi cakupan alami IHPR. Kami **tidak mengarang cakupan** — 17 kota + agregat nasional
adalah seluruh yang ada di sumber.

Perleftrightarrow, scope lain (BPS backlog, Tapera supply) cakupannya jauh lebih luas: **38 provinsi**,
514 kab/kota. Jadi kalau butuh analisis seluruh Indonesia, yang tersedia adalah sisi kebijakan
dan supply — bukan sisi harga.

---

## D. Machine Learning (Anggota 3)

### D1. "Kenapa Ridge, bukan XGBoost/LSTM? nowadays itu lebihgenerational."

Alasan metodologis, bukan sekadar"]: lebih mudah dipilih":

1. **Data kecil & terstruktur.** 650 baris train (h=1), 17 kota, 4 tipe bangunan, panel time-series
   dengan pola **lag-only**. XGBoost pada 650 baris dengan 8 fitur akan overfit; LSTM butuh
   ribuan baris dan urutan yang jauh lebih panjang.
2. **Selectivity via CV, bukan asumsi.** Ridge menang **secara empiris** di expanding-window CV
   (4 fold) — dan itu yang jadi dasar pilihan, bukan asumsi teoritis.
3. **Interpretabilitas.** Untuk platform kebijakan, koefisien Ridge bisa dibaca: fitur apa yang
   mendorong perubahan indeks. Untuk presentasi ke pihak berwenang, ini bukan nilai tambah kecil.
4. **Baseline adalah tolok ukur yang jujur.** Ridge harus menang **melawan Naive Persistence**,
   bukan cuma mel another's model. Ini yang membuat evaluasi h=1 bermakna.

Kalau cakupan data bertambah (misalnya lebih banyak kota, atau frekuensi bulanan), Lasso/GBM layak diuji ulang
dengan protokol yang sama.

---

### D2. "Bagaimana Anda memastikan tidak ada data leakage?"

**Protokol yang dipakai:**
1. **Split berbasis waktu**, bukan random: train `target ≤ 2025Q4`, test `2026Q1–Q3`. Random split
   untuk time-series = leakage, karena model bisa "melihat" masa depan.
2. **Expanding-window CV** (4 fold: 2025Q1→Q2→Q3→Q4) **seluruhnya di train**. Semua pilihan —
   feature set, formulasi target, algoritma, hyperparameter — diambil **hanya** dari CV ini.
3. **Test set dievaluasi sekali**, setelah konfigurasi beku.
4. **Anomali & karantina dikeluarkan sebelum training** — 16 baris Samarinda
   (`is_forecasting_eligible=False`), `vintage` tunggal, `latest_recorded_state` untuk supply.

Bukti: `data/ml/model_summary.md` §"Protokol Seleksi Model" — kalimatnya eksplisit
"sepenuhnya ... sebelum menyentuh test set".

---

### D3. "Di h=1 model Anda kalah dari naive. Kenapa masih dipakai?"

**Ya, kami akui itu.** MAE Ridge_a1 = 0,4966 vs naive 0,4652 (lebih buruk ~6,7%).
Tapi **RMSE Ridge_a1 = 0,7810 vs naive 0,7877** (lebih baik).

Mengapa tetap dipakai: h=1 memang horizon tersulit (hanya 1 triwulan maju, informasi paling sedikit),
dan Naive Persistence adalah baseline yang **kuat untuk data yang trennya stabil** — yang memang
kasus di 13 dari 17 kota.

Yang penting: **kami tidak memilih metrik** untuk membuat model terlihat bagus. Kalau MAE jadi
metrik tunggal, yang benar secara metodologis adalah **memakai naive untuk h=1** — dan itu
rekomendasi yang jujur untuk produksi sampai ada vintage baru.

---

### D4. "Apa itu feature drift dan kenapa Statusnya drift_detected?"

`feature_drift = drift_detected` artinya **distribusi fitur input sudah bergeser** dibanding data
training. Di sini penyebabnya teridentifikasi dan **bukan bug**: vintage terbaru (2026Q3) menambah
kota dan tipe bangunan, serta data yang **carried forward** (17–51% baris per kota) punya pola
berbeda dari observasi asli.

**Kenapa tidak langsung retrain?** Rekomendasi sistemnya `keep_champion_no_new_vintage`, karena
**belum ada target baru yang terlabel** (target dilatar 1–4 triwulan ke depan). Retraining tanpa
label baru = melatih model untuk menebak labelnya sendiri.

Tindakan yang benar: tunggu vintage 2026Q4+, evaluasi ulang dengan protokol CV yang sama, dan
bandingkan ke champion sebelum promoting.

---

### D5. "Kenapa bukan 17 kota untuk semua horizon?"

karena **baris `carried_forward` dikeluarkan** dari training/test untuk mencegah imputasi menjadi sinyal.
Konsekuensinya cakupan test berbeda per horizon: h=1 → 16 kota, h=2 → 15 kota, h=4 → 14 kota.

Ini limitation yang **kami nyatakan eksplisit** di `data/ml/model_summary.md` §1, dan akan hilang
begitu data observasi asli cukup panjang.

---

## E. Cloud & Arsitektur Azure

### E1. "Pipeline-nya sudah jalan di Azure belum?"

**Sudah, dan sekarang jalan rutin tiap hari.** Yang **terbukti**:
- 5 resource Azure `Succeeded` (ADLS Gen2, Synapse workspace, Spark pool, Key Vault, ADF factory).
- ADF **proven jalan**: `PL_PROBE` Succeeded **4× berturut-turut** setelah perbaikan ARM.
- 89 pipeline run, 8 sesi Spark terbentuk, 4 notebook ter-deploy.
- 4 linked service, 3 dataset, 5 pipeline, trigger harian ter-deploy.
- Pipeline data proyek: run `7cf2ff46-f07f-11f1-a1b7-105107154b0e` menjalankan
  `Download_All_Sources`, `Verify_Checksum`, dan `Build_Silver` sampai `Succeeded`; run
  `9e62b730-f083-11f1-9c7c-105107154b0e` (`PL_GoldOnly`) menjalankan `Build_Gold` sampai `Succeeded`.
- **Jadwal otomatis terverifikasi** (7 Desember 2026): run `01ce9e44-bd84-45cf-86db-82a20dce6ac2`
  `PL_EndToEnd` **Succeeded** dengan `invokedBy.invokedByType = ScheduleTrigger`; keempat activity
  (Download_All_Sources → Verify_Checksum → Build_Silver → Build_Gold) `Succeeded`.
- Isi ADLS sekarang: bronze 38 blob, processed 33, metadata 13, silver 160, gold 11, audit 23.

**Bukti apa yang memastikan ini jalan, bukan cuma artefak ter-deploy?**
1. Status activity per run, bukan cuma status pipeline.
2. Jumlah blob per container yang dibaca ulang dari ADLS.
3. Field `invokedBy` pada run — menyatakan pemicunya `ScheduleTrigger`, bukan klik manual.
4. Snapshot yang bisa diaudit: `data/audit/cloud/azure_evidence_20261205.json`.

Biaya tetap dijaga: trigger jalan **sekali per hari**, bukan loop.

---

### E2. "Kenapa tidak menjalankan pipeline di Azure tiap hari saja, biar lebih otomatis?"

Sekarang pipeline **sudah** dijalankan di Azure **dan dijadwalkan rutin** — trigger harian
`TR_Daily_Refresh` (02:00 WIB) berstatus `Started` dan sudah terbukti menjalankan `PL_EndToEnd`
penuh sampai `Succeeded` (7 Desember 2026). Yang kami Societieskan:
- Satu run Silver + Gold butuh **Spark 3 node Small 30–60 menit**, jadi dijadwalkan **sekali per
  hari** pada jam atribut paling sepi, bukan loop.
- Trigger **tidak pernah** dijalankan dua kali/day dan tidak pernah jalan otomatis tanpa izin.
- Semua pipeline data juga sudah terverifikasi di lokal dengan hasil identik, jadi
  menjalankan dua kali tidak menambah bukti.

Semua pengumpulan bukti status cloud diambil **read-only** (`az resource list`,
`az datafactory activity-run query-by-pipeline-run`, `az storage blob list`,
`az synapse spark session list`) — **nol credit terpakai** untuk pengumpulan bukti.

---

### E3. "Apa saja jebakan cloud yang Anda temukan, dan bagaimana cara belajarnya?"

Delapan jebakan ditemukan lewat eksekusi nyata (bukan dari dokumentasi):

| Jebakan | Gejala | Perbaikan |
|---|---|---|
| Tipe activity Synapse Notebook | `Activity 'Run_Smoke' has unrecognized activity type` | `"type": "SynapseNotebook"` — nama pendek, bukan path ARM |
| `referenceName` tanpa Expression | `invalid reference '<nama>' saat publish ARM` | `{"value": ..., "type": "Expression"}` |
| Firewall Synapse tertutup untuk ADF | `Operation on target Run_Probe failed: Processed HTTP request failed.` | Rule `0.0.0.0/0` + rule IP tim |
| Subproses = sesi Spark baru tanpa master | Langkah Silver/Gold gagal di cloud | Silver/Gold jalan sebagai subproses Spark mode `local`, driver dan executor satu proses |
| `path.relative_to(ROOT)` | `ValueError` untuk path di luar repo (`/mnt/projectcloud/data`) | Helper `rel()` di 3 lib |
| Image Synapse tanpa binary `curl` | Unduhan gagal | Fallback `urllib` di `curl()` |
| `synapseutils` tidak ada di image default (dan tidak pernah ada di PyPI publik) | `ModuleNotFoundError` | Berhenti mount FUSE; file disalin lewat Hadoop FileSystem API (`scripts/_adls_io.py`) |
| Pasang library via ARM PUT spark pool | `Provisioning > 35 menit` | `az synapse spark pool update`, bukan ARM PUT |
| `SPARK_HOME` kosong di node | `FileNotFoundError: ././bin/spark-submit` | Set `SPARK_HOME=/opt/spark` sebelum menjalankan subproses |
| `fs.defaultFS` node Synapse = `abfss://` | File hasil tulis mendarat di ADLS, driver melaporkan "tidak ada file csv hasil tulis" | Paksa `spark.hadoop.fs.defaultFS=file:///` |
| Pandas di node lebih lama | `TypeError: ... got an unexpected keyword argument 'include_groups'` | Hitung ulang tanpa `groupby.apply(include_groups=...)` |

Pelajaran intinya: **semua diperbaiki di `adf/` dan `synapse/notebooks/`, bukan di notebook ad-hoc** —
supaya ADF tetap sinkron dengan pipeline lokal, dan masalahnya tidak muncul lagi di run berikutnya.

---

### E4. "Apa batasan cloud yang belum terpecahkan?"

- **Versioning blob tidak bisa ON** di akun HNS —
  `FeatureNotSupportedForAccount: Versioning is not supported for the account`.
  Mitigasi belum dicari.
- **ADF tak bisa membuat linked service bertipe `AzureSynapseSpark`** via ARM api-version 2018-06-01.
  Solusi yang dipakai: bertipe `AzureSynapseArtifacts` dengan autentikasi MSI.
- **Jalur ADF data plane ditolak token** karena audience `https://datafactory.azure.net` tidak
  terdaftar di tenant. Karena itu artefak ADF di-deploy lewat ARM `PUT` dengan urutan
  linked service → dataset → pipeline → trigger.
- **Dua skrip parsing belum jadi langkah Silver.** `parse_bps_statistics_tables.py` dan
  `extract_sp2026_backlog.py` masih di luar 8 langkah Silver. Container `processed` sendiri sudah
  ada (33 blob) dan sudah dipetakan di `config/cloud.json`, jadi data turunannya tersedia di cloud.
  Yang tersisa adalah menjadwalkannya di dalam pipeline — **keputusan yang masih terbuka** dan masuk
  lingkup `docs/cloud_architecture.md` + `config/cloud.json`.

---

## F. Limasi & Kejujuran

### F1. "Apa kelemahan utama proyek ini?"

Lima, diurutkan dari yang paling mengganggu:

1. **Perbandingan fingerprint hasil cloud dengan lokal belum dilakukan.** Pipeline sendiri sudah
   jalan otomatis tiap hari (trigger harian `Started`, run `PL_EndToEnd` `Succeeded` via
   `ScheduleTrigger`, 7 Desember 2026) — yang belum adalah mencocokkan isi tabel Gold di ADLS
   dengan Gold lokal.
2. **Baseline regresi backlog usang** (16/17) → perlu diperbarui pasca-CACM.
3. ~~**Empat keputusan governance belum ditandatangani**~~ → **sudah ditutup 7 Desember 2026**,
   validator 132 PASS / 0 WARNING / 0 FAIL.
4. **Cakupan harga cuma 17 kota.** Backlog dan supply 38 provinsi, harga tidak. Analisis harga
   tidak bisa diperluas tanpa sumber baru.
5. ~~**`461` proyek Kepulauan Riau masih `province_code='14'`.**~~ **Sudah diperbaiki (6 Desember
   2026)**: `province_code` kini diambil dari `dim_geo` (pemetaan BPS), jadi 461 baris itu
   ber-`province_code='21'`. Akar masalah pemetaan Tapera juga sudah dikoreksi, dan dua validator
   baru (`T-SPL-19`, `T-SPL-20`) menjaga nilai tetap benar.

---

### F2. "Apa kontribusi utama proyek ini?"

- **Pipeline yang bisa diaudit**: setiap angka di dashboard bisa ditelusuri sampai file sumber,
  lengkap dengan checksum, fingerprint, dan log run.
- **Pemetaan geografi Indonesia lintas 3 lembaga** (BI, BPS, Tapera) dengan pendekatan confidence
  bertingkat + karantina — ini yang paling mahal dan paling reusable.
- **Pemisahan semantik yang tegas** (indeks vs satuan, status proyek vs stok, backlog 1 vs 2,
  NULL vs 0) — yang membuat data aman dipakai tanpa perlu orang yang tahu konteksnya.
- **Bukti, bukan klaim**: 132 uji kontrak, 69 pytest, 3 run idempotensi, 28 pemeriksaan live ALL PASS.

---

### F3. "Kalau diberi waktu satu minggu lagi, apa yang Anda kerjakan?"

Urutan bynilai:

1. **Bandingkan fingerprint hasil cloud dengan lokal** — pipeline sudah jalan otomatis di Azure ADLS,
   tapi perbandingan isi tabel Gold cloud vs lokal belum dilakukan. Estimasi: 1 hari.
2. **Perbarui baseline regresi pasca-CACM** → 17/17. Estimasi: 1 jam.
3. **Otomatiskan pembaruan baseline regresi** saat pipeline harian selesai, supaya tidak basi lagi.
   Estimasi: 1 jam.
4. **Audit coverage fingerprint cloud vs lokal** per tabel Gold (bukan hanya file sha256). Estimasi: 2 jam.
5. ~~**Tutup 4 keputusan governance**~~ — **sudah selesai 7 Desember 2026**.

Semua ada di daftar PR tim di `README.md` §2, sudah diprioritaskan.

---

## G. Pertanyaan Umum /_plot twist

### G1. "Apakah ini hanya memakai data yang sudah tersedia, atau Anda mengoleksi sendiri?"

Semua data **diunduh dari sumber resmi** (Bank Indonesia, BPS, BP Tapera) lewat URL yang tercatat
di `docs/Source_Registry.md` — beserta lisensi, format, periode, dan catatan akses. **Tidak ada data
yang dikumpulkan manual.** Yang kami tambahkan sendiri adalah **derivasi**: transformasi Silver,
penyatuan, dan validasi.

---

### G2. "Kenapa bahasa Indonesia semua? Untuk apa dashboard?"

Data danAudiencenya Indonesia, dan domain terminologinya spesifik (backlog 1/2, IHPR, Tapera) —
mengikuinya dalam bahasa yang sama mengurangi risiko salah tafsir. Istilah teknis (IHPR, Delta Lake,
expanding-window CV) tetap dalam bahasa Inggris sesuai standar.

Dashboard ini **Layer Gold tervalidasi** — sudah live di Azure Functions
(https://func-ihmi.azurewebsites.net/), dengan modal **Audit Governance & QA** yang menampilkan
provenance 10 tabel dan 13 exception. Setiap angka punya sumbernya.

---

### G3. "Berapa lama pipeline dari awal sampai selesai?"

- **Lokal**: pipeline Gold 5 tahap, **51,85 detik** (`gold_build_audit.json` → `duration_seconds`).
  Pipeline Silver butuh Spark session, beberapa menit.
- **Azure**: 30–60 menit per run penuh (3 node Small + start-up Spark).
- Yang **bukan** waktu komputasi tapi **waktu keputusan**: 4 governance sign-off adalah blocker
  yang tidak bisa dipercepat dengan komputasi.

---

### G4. "Siapa yang punya dan<Response cepat_ kalau ada bug di produksi?"

Semua artefak ada di repo `hifell/ProjectCloud` branch `main`, dengan CI gate otomatis. Setiap tabel
Gold punya baris `decision_status`; setiap angka punya provenance di footer dashboard
(`ProvenanceFooter`). Tim bisa menelusuri bug tanpa perluMeet — dan secara teknis, **tidak ada yang
dimiliki satu orang saja**: handoff obliged.

---

### G5. "Apa yang paling challenging dari proyek ini?"

**Rekonsiliasi geografi.** Bukan karena kodingnya sulit, tapi karena **keputusan_'nya_' ambigu**:
nama wilayah berbeda antar lembaga, kode administrasi tidak seragam, dan beberapa wilayah benar-benar
berubah status (26 dari 32 baris `dim_wilayah_successor` adalah **ganti kode**).

Yang kami pelajari: **kesalahan geografi tidak terlihat di agregat** — ia baru merusak saat join
berikutnya, lalu menjadi polusi yang sulit dilacak. Karena itu keputusan-keputusan ini
perlu **dokumen handoff + reviewer manusia**, bukan sekadar aturan di kode.
