# Silver Remediation Report — Indonesia Housing Market Intelligence Platform

Status: **Silver v2 selesai diremifikasi & divalidasi ulang**. Tidak ada tabel Gold yang dibuat.
Tanggal: 2026-11-17
Ruang lingkup: Silver layer saja (`data/silver/`). `data/raw/` tidak disentuh (checksum diverifikasi
sebelum & sesudah rebuild). Tidak ada deploy Azure, tidak ada forecasting.

Artefak pendukung:

| Artefak | Isi |
|---|---|
| `data/audit/silver_remediation/before_state.json` | snapshot **sebelum** remediasi (semua cacat terukur) |
| `data/audit/silver_remediation_reconciliation.csv` | tabel rekonsiliasi before → after per temuan |
| `data/audit/silver_validation_summary.md` / `.json` | hasil validasi Silver penuh setelah rebuild |
| `data/audit/silver_quality_report.xlsx` | lembar: checks, reconciliation, schema, delta read-back, inventory, mapping audit |
| `docs/silver_readiness_for_gold.md` | keputusan kesiapan Silver → Gold |

---

## 1. Ringkasan eksekutif

Silver v1 lolos validasi otomatis (176 PASS / 11 WARNING / 0 ERROR) tetapi **lolos dengan 5 cacat
transformasi semantik** yang tidak tertangkap aturan validasi yang ada. Setelah remediasi:

- **7 bug transformasi Silver diperbaiki** (A1–A8): tanggal Tapera, level geografis BPS,
  pemetaan agregat BI, fragmen label BI, `state_year` tabel latest-state, label sumber rusak,
  serta 2 regresi yang tertangkap validasi v2.
- **Tidak ada baris sumber yang hilang.** Semua perubahan bersifat *re-label*, *re-derive*, atau
  *quarantine-with-flag* — tidak ada baris yang dihapus tanpa jejak.
- **1 karantina** (28 baris backlog) dan **12 baris perbaikan label** (dengan teks mentah disimpan).
- **0 ERROR** pada validasi Silver v2 (**210 PASS / 11 WARNING / 0 ERROR**); Delta read-back di
  Spark session baru OK untuk 18/18 tabel; checksum `data/raw` 33/33 cocok.

---

## 2. Klasifikasi temuan (A/B/C/D)

| Kode | Temuan | Klasifikasi | Tindakan |
|---|---|---|---|
| A1 | Tanggal Tapera korup (`java.util.GregorianCalendar`, bulan 0-based) | **A** — bug transformasi Silver | Diperbaiki di Silver |
| A2 | 509 dari 623 baris sosioekonomi salah label `geography_level` | **A** — bug transformasi Silver | Diperbaiki di Silver |
| A3 | `GABUNGAN 18 KOTA` dipetakan ke kode nasional `'99'` | **A** — bug transformasi Silver | Diperbaiki di Silver |
| A4 | 3 label area terpecah di `fact_price_growth` | **A** — bug transformasi Silver | Diperbaiki di Silver |
| A5 | 6 label sumber rusak `Kab. X NA NA` | **A** — artefak ekstraksi PDF, dapat dipulihkan | Diperbaiki di Silver (mentah disimpan) |
| A6 | 2 label sumber terpotong (`Kab. Bolaang Mongondow`, `Kab. Ogan Komering Ulu`) | **A/B** — satu label untuk beberapa wilayah, tidak dapat dipetakan 1-satu | **Karantina** + daftar kandidat kode |
| A7 | `state_year` NULL di tabel latest-state Tapera | **A** — bug transformasi Silver | Diperbaiki di Silver |
| A8 | 2 regresi yang diperkenalkan remediasi v2 sendiri (kolom BI tertukar; kandidat wilayah terpotong) | **A** — bug transformasi Silver | Diperbaiki di Silver (tertangkap validasi v2) |
| B1 | Inkonsistensi label BI sendiri: "18 kota" (header blok) vs "16 kota" (label baris) | **B** — limitasi sumber |Dicatat di `area_source_note`, bukan diubah |
| B2 | 2 wilayah BPS (Pasangkayu, Kepulauan Tanimbar) tidak ada di master `dim_regency` | **B** — beda vintage master BPS vs PDF | Baris tetap tanpa kode, ditandai `unmatched` |
| B3 | Cakupan `backlog_1` (494 label) ≠ `backlog_2` (509 label) | **B** — beda cakupan sumber | Dilaporkan per tipe, tidak direkayasa |
| B4 | `dim_regency` punya 26 grup nama ternormalisasi duplikat | **B** — limitasi master | Join wajib berbasis kode |
| B5 | Anomali Samarinda 2022Q3 (rebase 2002→2018) | **B** — limitasi sumber (BI) | Tidak diubah; tetap jadi keputusan Gold |
| C1 | Normalisasi canonical label agregat BI | **C** — keputusan bisnis | Disetujui manusia 2026-11-17: `GABUNGAN 18 KOTA (Rekomendasi)` → dipakai `GABUNGAN 18 KOTA` + label asal disimpan |
| C2 | Pemetaan `NASIONAL` ke `'99'` | **C** — keputusan bisnis | Disetujui manusia 2026-11-17 → `'99'` (nasional), agregat 18 kota dipisah |
| C3 | Status BPS IHPP | **C** — keputusan bisnis | Disetujui manusia 2026-11-17 → **tidak** masuk Silver/Gold v1, didokumentasikan sebagai limitasi |
| C4 | Perlakuan baris berlabel terpotong | **C** — keputusan bisnis | Disetujui manusia 2026-11-17 → **karantina di dalam tabel + flag** |
| D1–D8 | Aturan implementasi Gold (grain, join, karantina, flag) | **D** | lihat `docs/gold_layer_design.md` §0 (revisi 2026-11-17) |

---

## 3. Detail per temuan yang diperbaiki

### A1 — Tanggal Tapera korup (7 tabel, 328.310 baris)

**Gejala.** `bulan` dan `state_as_of` berisi literal
`java.util.GregorianCalendar[2020-06-01T00:00:00,MONTH=5,YEAR=2020,...]` — bukan tanggal.

**Root cause (terverifikasi, bukan dugaan).** `scripts/_silver_lib.py:spark_df()` memetakan kolom
pandas bertipe `datetime64` ke `StringType`. PySpark lalu menserialisasi objek tersebut sebagai
`java.util.GregorianCalendar[...]`, yang pada kolom `MONTH` memakai **bulan 0-based** (Januari = 0).
Perbaikan bukan di parser, tapi di pemetaan tipe: `datetime64` → `TimestampType`.

**Bukti pemulihan.** Kolom `event_id` memuat bulan bersih `YYYY-MM`. Setelah koreksi +1 pada bulan
0-based, `event_id` cocok dengan `bulan` pada **274.825/274.825 baris (0 mismatch)**.

**Perubahan.**

| File | Perubahan |
|---|---|
| `scripts/_silver_lib.py` | `datetime64` → `TimestampType` (sebelumnya `StringType`) |
| `scripts/analyze_tapera_semantics.py` | `bulan` tidak boleh gagal parse (raise), nilai mentah sumber disimpan di `bulan_source_date` (`YYYY-MM-DD`), `bulan` ditulis sebagai teks `YYYY-MM` |
| `scripts/build_silver_tapera.py` | `state_year` diturunkan dari teks `bulan` (`F.substring`), bukan `F.year()` yang mengembalikan NULL pada kolom teks |
| `scripts/validate_silver.py` | cek baru: `bulan_valid_month_format`, `state_as_of_valid_month_format`, `event_id_matches_bulan`, plus `java.util.GregorianCalendar` masuk scan string generik |

**Jejak sumber.** Kolom `bulan_source_date` menyimpan tanggal sumber apa adanya (`YYYY-MM-DD`),
sehingga nilai teks `'YYYY-MM'` Silver bisa ditelusuri balik ke baris CSV asli.

**Data hilang / karantina / dipulihkan:** 0 baris hilang · 0 karantina · 328.310 baris dipulihkan
(7 tabel: event, project_latest, province/regency/developer_latest_state, province/type_monthly_events).

---

### A2 — Level & kode geografis BPS salah (509 dari 623 baris sosioekonomi)

**Gejala.** `geography_level` dihitung dengan heuristik jumlah kata
(`len(nama.split()) <= 3 dan "KAB" not in nama → province`). Pada Silver v1 `fact_socioeconomic`
memuat 615 baris berlabel `province` — padahal hanya **106** yang benar-benar provinsi; 509 baris
adalah entitas kabupaten/kota (termasuk 3 baris `INDONESIA` yang ikut salah label).
Distribusi v1 → v2: `province` 615 → 106, `regency` 5 → 514, `national` 3 → 3.
(Angka "571 dari 668" yang muncul di dokumen Gold lama berasal dari analisis join berbasis nama,
bukan dari hitung level; angka terukur di sini adalah yang dipakai untuk perbaikan.)

**Root cause.** Heuristik berbasis nama tidak pernah bisa membedakan "SUMATERA BARAT" (provinsi)
dengan "KOTA BANDUNG" (kota) secara deterministik.

**Bukti sumber yang benar.** Tabel statistik BPS menyertakan `kode_mentah` (kunci payload). Kunci itu
terbentuk dari kode wilayah: `[0:2]` = kode provinsi, `[2:4]` = kode kabupaten dalam provinsi
(`'00'` = baris tingkat provinsi, `'99'+'99'` = agregat nasional).

**Perubahan.** `scripts/build_silver_bps.py` kini menurunkan `geography_level` **dan** `geography_code`
dari `kode_mentah`, mengisi `matched_official_name` dari `dim_regency`/`dim_province`, dan menyimpan
kunci sumber mentah di `source_geography_key` untuk audit.

**Validasi.** 514/514 kode kabupaten dan 38/38 kode provinsi hasil turunan ada di master geografi
(`dim_regency` / `dim_province`). Cek otomatis baru `geography_level_from_source_key` dan
`geography_code_from_source_key` = 0 baris tidak cocok.

**Efek samping (penting).** Master `dim_regency` ternyata **tidak memuat** Pasangkayu dan Kepulauan
Tanimbar, padahal keduanya muncul sebagai baris pada PDF Statistik Perumahan 2026 → 4 baris Silver
tetap tanpa `geography_code` dan berstatus `unmatched` (lihat B2).

**Dampak pada kode wilayah (v1 → v2).**

| Tabel | `geography_code` NULL (v1) | (v2) | `unmatched` (v1 → v2) |
|---|---|---|---|
| `bps/fact_socioeconomic` | 524 | **0** | 524 → 0 |
| `bps/fact_housing_condition` | 950 | **3** (baris `settlement_type`, memang non-geografis) | 950 → 3 |
| `bps/fact_housing_backlog` | 20 | 36 (28 karantina + 8 baris wilayah di luar master) | 20 → 36 |

---

### A3 — `GABUNGAN 18 KOTA` salah dipetakan ke kode nasional `'99'`

**Gejala.** Silver v1 memetakan `GABUNGAN 18 KOTA` (agregat 18 kota) ke `geography_code='99'`
(= `dim_geography` "Indonesia"). Akibatnya baris "Indonesia" di tabel harga BI berisi agregat
18 kota — kesalahan fatal untuk dashboard publik.

**Perubahan.** `scripts/map_tapera_geography.py` kini memakai entitas **non-geografis**:

| area | `geography_code` | `geography_level` | `validation_status` |
|---|---|---|---|
| `NASIONAL` | `'99'` | `national` | `matched` |
| `GABUNGAN 18 KOTA` | `NULL` | `aggregate_group` | `non_geographic_aggregate` |

Keputusan manusia (2026-11-17): `NASIONAL` → `'99'`; agregat 18 kota → entitas terpisah non-wilayah.

**Data hilang:** 0 baris. 128 baris indeks + 256 baris pertumbuhan agregat tetap ada, kini tanpa kode.

---

### A4 — 3 label area terpecah di `fact_price_growth`

**Gejala.** `fact_price_growth` memuat `GABUNGAN 16 KOTA` (64), `(TERMASUK JABODEBEK` (64),
`DAN BANTEN)` (128) — tiga "area" berbeda secara baris.

**Investigasi (bukan dugaan).** Parser lama mengambil label baris per baris sel. Pada workbook
`shpr_series_2026Q3.xlsx`, TABEL 3 baris 97–101:

```
97:  (header blok, kolom D) 'GABUNGAN 18 KOTA'
98:  (label baris, kolom C) 'GABUNGAN 16 KOTA'   + (kolom D) 'KECIL'
99:  (label baris, kolom C) '(Termasuk Jabodebek ' + (kolom D) 'MENENGAH'
100: (label baris, kolom C) 'dan Banten)'        + (kolom D) 'BESAR'
101: (kolom D) 'TOTAL'
```

TABEL 2 (indeks) memakai header blok identik `GABUNGAN 18 KOTA` / `COMPOSITE IN 18 CITIES`, dan
cermin Inggrinya `COMPOSITE OF 16 CITIES (including Jabodebek and Banten)` (baris 99–101 kolom 23).
Grid nilainya persis satu seri penuh per tipe bangunan (14×4×2 = 112 baris untuk vintage 2025Q3;
18×4×2 = 144 untuk 2026Q3).

**Kesimpulan.** Ketiga label adalah **satu seri** yang label barisnya terbelah antar baris Excel.
Bukti tambahan: jumlah baris label yang terpecah (256) persis sama dengan jumlah baris satu blok
agregat dalam kedua vintage — tidak ada baris yang hilang atau diduplikasi.

**Perubahan.** Parser TABEL 3 (`scripts/audit_shpr.py`) kini bekerja per blok: header blok (kolom D)
= nama kanonik; label baris sumber (kolom C) disimpan di `area_label_variant` + `area_label_source`.

**Efek.** 21 label area → 19 label area; baris 4.864 → **4.864** (tidak ada baris hilang, tidak ada
baris yang digabung/deduplikasi).

**Koreksi terhadap dokumen Gold lama.** Klaim "komposisi kota berbeda → tidak bisa dipasangkan"
**salah** dan sudah dikoreksi di `docs/gold_layer_design.md` §0. Yang berbeda hanya label (16 vs 18),
dan itu inkonsistensi milik BI sendiri (klasifikasi **B**), bukan dua seri.

---

### A5 — 6 label sumber rusak `Kab. X NA NA` (PDF Statistik Perumahan 2026)

**Gejala.** 6 baris backlog memuat nama wilayah dengan sisa kolom kosong, mis.
`Kab. Bojonegoro NA NA`; kolom jumlah RT juga kosong.

**Tindakan.** Nama dibersihkan (suffix `NA NA` dibuang), teks mentah disimpan di
`geography_name_source`, flag `qc_flag='source_label_repaired'` (12 baris Silver = 6 label × 2 tahun).

**Verifikasi.** Semua 6 label cocok ke `dim_regency`: Bojonegoro, Malaka, Kapuas Hulu,
Konawe Kepulauan, Pegunungan Arfak, Pegunungan Bintang. (Dokumen Gold lama menyebut "8 nama" —
jumlah sebenarnya di sumber adalah **6**.)

---

### A6 — 2 label sumber terpotong → KARANTINA

**Gejala.** `Kab. Bolaang Mongondow` muncul 4× per tipe backlog dengan angka berbeda;
`Kab. Ogan Komering Ulu` muncul 3×. Satu label, beberapa wilayah.

**Bukti.** `dim_regency` memuat `Bolaang Mongondow`, `Bolaang Mongondow Selatan`,
`Bolaang Mongondow Timur`, `Bolaang Mongondow Utara` (4 wilayah) dan `Ogan Komering Ulu`,
`Ogan Komering Ulu Selatan`, `Ogan Komering Ulu Timur` (3 wilayah) — cocok dengan jumlah baris
sumber (4 dan 3). Ekstraksi PDF menggabungkan label itu.

**Tindakan (keputusan manusia: karantina di dalam tabel + flag).** Baris **tetap ada** di
`fact_housing_backlog` dengan `geography_code=NULL`, `qc_flag='ambiguous_truncated_source_name'`,
`geography_match_status='ambiguous_truncated_name'`, dan daftar `candidate_codes` kandidat wilayah.
Ditambah `geography_name_occurrence` agar baris dengan label sama tidak saling menimpa.

**Jumlah.** 14 baris sumber → **28 baris Silver** dikarantina. 0 baris dibuang.

---

### A7 — `state_year` NULL di tabel latest-state Tapera

**Gejala.** `state_year` NULL di semua baris `fact_supply_province_latest_state` (51) dan
`fact_supply_regency_latest_state` (483). Penyebabnya `F.year()` pada kolom `bulan` bertipe teks.

**Tindakan.** `state_year` diturunkan dari teks `bulan` (`F.substring(bulan, 1, 4)`).
Grain tabel latest-state kini **provinsi/kabupaten × tipe × tahun** → jumlah baris naik
(51 → 287; 483 → 2.014). Menjumlahkan ulang per tahun mereproduksi total lama secara persis,
jadi tidak ada data yang berubah, hanya dimensi yang dikembalikan.

### A8 — Dua regresi yang tertangkap validasi v2 (diperbaiki sebelum rilis Silver v2)

Validasi Silver v2 sempat memunculkan 1 ERROR. Investigasi menemukan **dua** bug baru yang
diperkenalkan oleh remediasi itu sendiri (bukan bug warisan v1):

| Bug | Gejala | Root cause | Perbaikan |
|---|---|---|---|
| Kolom BI tertukar | `geography_match_status` berisi nama wilayah (`Kota Balikpapan`), `matched_official_name` berisi `matched` | `geo_of()` mengembalikan tuple `(code, official, status, level)` sementara kolom DataFrame expects `(code, status, official, level)` — urutan salah | `scripts/build_silver_bi.py` — `geo_of()` kini mengembalikan `(code, status, official, level)` |
| Kandidat wilayah terpotong | Baris karantina hanya menyebut 5 kandidat (2 OKU + 3 BM), padahal 7 wilayah tercakup | `Official.prefix_candidates()` mengecualikan kecocokan nama persis, padahal label PDF kehilangan sufiks pembeda (`Ogan Komering Ulu` + `…Selatan` + `…Timur`) | `scripts/map_tapera_geography.py` — nama persis ikut jadi kandidat → 3 kandidat OKU (1601/1608/1609) + 4 kandidat BM (7101/7107/7110/7111) |

**Cek otomatis baru** (supaya kelas bug ini tidak bisa lolos lagi):
`matched_official_name_holds_a_name` (5 tabel), `national_aggregate_code` (toleran tabel tanpa
area `NASIONAL`), plus `geography_code_from_source_key` / `geography_level_from_source_key`.

---

## 4. Temuan lain (klasifikasi B/C) dan keputusan yang masih terbuka

| # | Temuan | Bukti | Status |
|---|---|---|---|
| B1 | BI inkonsistensi 16 vs 18 kota | TABEL 2 baris 99–101 kolom 23 | Dicatat di `area_source_note`; nilai tidak diubah |
| B2 | `dim_regency` tidak memuat Pasangkayu & Kepulauan Tanimbar | bandingkan label PDF backlog vs 514 nama master | 4 baris Silver tanpa kode, status `unmatched`; butuh master BPS resmi |
| B3 | Cakupan backlog_1 494 label vs backlog_2 509 label | 499 vs 514 baris sumber | Limitasi sumber; dilaporkan, tidak direkayasa |
| B4 | 26 grup nama ternormalisasi duplikat di `dim_regency` | 514 kode → 488 kunci nama | Join wajib berbasis kode |
| B5 | Anomali Samarinda (4 tipe × 2 vintage = 8 sel `qoq` 2022Q3) | selisih 0,082–0,340 pp vs rekomputasi | Silver tidak menandai; **keputusan Gold** (D-6 lama) |

> **Koreksi 2026-11-18 (audit pra-freeze, `docs/gold_pre_freeze_audit.md` §4):** cakupan anomali
> adalah **16 baris**, bukan 8 — 8 baris `qoq` 2022Q3 **dan** 8 baris `yoy` 2023Q2 (keduanya memakai
> basis 2022Q2 yang pra-rebase). Validasi Silver 2026-11-17 hanya membandingkan pasangan `qoq`.
> Rentang selisih sebenarnya 0,0823–0,3481 pp. Nilai sumber tidak diubah.
| B6 | BPS IHPP | tabel terekstraksi tanpa dimensi wilayah, 1 titik waktu | **Limitasi eksplisit** (keputusan manusia 2026-11-17), tidak masuk Silver v1 |
| B7 | `dim_district.district_code` NULL 100% (2.682 baris) | tidak ada sumber kode kecamatan di lingkungan ini | Kecamatan tidak boleh dipakai sebagai kunci join |
| B8 | 28 baris backlog tanpa identitas (2 label terpotong + 2 wilayah di luar master) | karantina | Karantina, bukan estimasi |

**Keputusan yang masih membutuhkan persetujuan manusia** (tidak diambil dalam remediasi ini):

1. Master `dim_regency` — apakah Silver boleh memakai daftar 514 wilayah dari BPS Statistics Table,
   atau harus menunggu master BPS resmi yang memuat Pasangkayu & Kepulauan Tanimbar (B2)?
2. Bentuk kanonik tabel backlog — satu tabel dengan kolom cakupan per tipe, atau dua tabel terpisah?
3. Grain tabel `gold_supply_*_latest` — pertahankan `state_year` (287 / 2.014 baris) atau agregasi
   ke "tahun terakhir" saja?
4. Cakupan publikasi backlog — `{coverage_denominator=514}` dengan 507+2 karantina, atau tunggu
   API BPS untuk 15 wilayah yang hilang di backlog_1?

---

## 5. Rekonsiliasi before → after

Lihat `data/audit/silver_remediation_reconciliation.csv` (47 baris terukur). Ringkas:

| Tabel | Before | After | Perubahan |
|---|---|---|---|
| `bp_tapera/fact_supply_event` | 274.825 | 274.825 | kolom tanggal dipulihkan (0 baris hilang) |
| `bp_tapera/fact_supply_project_latest` | 34.470 | 34.470 | idem |
| `bp_tapera/fact_supply_province_latest_state` | 51 | **287** | dimensi `state_year` dikembalikan |
| `bp_tapera/fact_supply_regency_latest_state` | 483 | **2.014** | idem |
| `bp_tapera/fact_supply_developer_latest_state` | 15.096 | 15.096 | kolom tanggal dipulihkan |
| `bp_tapera/fact_supply_province_monthly_events` | 3.238 | 3.238 | kolom tanggal dipulihkan |
| `bp_tapera/fact_supply_type_monthly_events` | 147 | 147 | kolom tanggal dipulihkan |
| `bank_indonesia/fact_price_index` | 2.680 | 2.680 | 128 baris agregat kehilangan kode `'99'` (semua jadi NULL) |
| `bank_indonesia/fact_price_growth` | 4.864 | 4.864 | 21 label → 19 label; 256 baris terpecah jadi 1 seri |
| `bps/fact_socioeconomic` | 623 | 623 | baris tetap; 509 label level diperbaiki, `geography_code` NULL 524 → 0 |
| `bps/fact_housing_condition` | 1.148 | 1.148 | baris tetap; `geography_code` NULL 950 → 3 (baris non-geografis) |
| `bps/fact_housing_backlog` | 2.162 | **2.182** | 20 baris pulih (baris berlabel terpotong tidak lagi ter-collapse) |

---

## 6. Hasil validasi

`data/audit/silver_validation_summary.json` (2026-11-17T05:41:19Z) — **210 PASS / 11 WARNING / 0 ERROR**
(status: 173 LOLOS_VALIDASI, 18 BERHASIL_DIBANGUN, 18 BERHASIL_DIBACA_KEMBALI, 12 LOLOS_DENGAN_CATATAN).
Delta read-back di Spark session baru: **18/18 tabel OK**. Checksum `data/raw`: **33/33 cocok**.

Pemeriksaan remediasi baru (semua PASS):

| Cek | Tabel | Hasil |
|---|---|---|
| `bulan_valid_month_format` | 5 tabel Tapera | 0 nilai di luar `YYYY-MM` |
| `state_as_of_valid_month_format` | 5 tabel Tapera | 0 nilai di luar `YYYY-MM` |
| `event_id_matches_bulan` | `fact_supply_event` | 0 baris beda (274.825/274.825 cocok) |
| `geography_level_from_source_key` | 3 tabel BPS | 0 baris tidak cocok dengan `kode_mentah` |
| `geography_code_from_source_key` | 3 tabel BPS | 0 baris tidak cocok dengan `kode_mentah` |
| `source_key_code_resolvable` | 3 tabel BPS | 0 kode wilayah sumber di luar master |
| `quarantined_rows_have_no_code` | `fact_housing_backlog` | 28 baris karantina, 0 punya kode |
| `source_label_repair_traced` | `fact_housing_backlog` | 12 baris label diperbaiki, teks mentah tersimpan |
| `matched_official_name_holds_a_name` | 5 tabel | 0 baris (regresi tertangkap, lihat A8) |
| `composite_aggregate_not_mapped_to_code` | 2 tabel BI | 128 + 256 baris agregat, 0 punya kode |
| `no_fragmented_area_labels` | 2 tabel BI | 0 baris berlabel terpecah |
| `national_aggregate_code` | `fact_price_index` | `['99']` |

11 WARNING — semuanya **limitasi yang sudah diketahui**, bukan cacat:

| # | Tabel | Warning | Alasan |
|---|---|---|---|
| 1 | `fact_price_index` | `geography_code` NULL 256 | agregat 18 kota (128) + JABODEBEK-BANTEN (128) — memang non-wilayah |
| 2 | `fact_price_growth` | `geography_code` NULL 512 | idem (256 + 256) |
| 3 | `fact_price_index` / `growth` | `area_label_variant` NULL | hanya baris agregat yang punya label baris sumber |
| 4 | `fact_housing_backlog` | `geography_code` NULL 36 | 28 karantina + 8 wilayah di luar master |
| 5 | `fact_housing_condition` | `geography_code` NULL 3 | baris `settlement_type` (non-geografis) |
| 6 | `fact_supply_event` | 3 grup duplikat `event_id` | warisan sumber, 6 baris |
| 7 | `fact_supply_event` | `regency_code` NULL 284 | warisan sumber |
| 8 | `dim_district` / `dim_geography` | `geography_code` NULL 2.682 | kode kecamatan tidak tersedia di lingkungan ini |
| 9 | `fact_housing_backlog` | cakupan 509 vs 514 | beda cakupan PDF StatPer (lihat B3) |
| 10 | `fact_supply_province_monthly_events` | 1,735× vs sumber | penjumlahan event lintas bulan memang menghitung ulang unit (lihat semantik Tapera) |
| 11 | `fact_price_growth` | label area 21 → 19 | 3 fragmen digabung 1 seri (A4) |

Daftar lengkap per pemeriksaan: `data/audit/silver_validation_summary.md`.

---

## 7. Reproibilitas

```bash
python3 scripts/run_silver_pipeline.py --clean     # 8 langkah, termasuk audit_shpr
python3 scripts/validate_silver.py                 # bisa dijalankan ulang
python3 scripts/build_silver_remediation_report.py # rekonsiliasi CSV
```

Pipeline berhenti otomatis bila checksum `data/raw` berubah. Tidak ada skrip yang menulis ke
`data/raw/`.
