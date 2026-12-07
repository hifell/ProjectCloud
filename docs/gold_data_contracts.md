# Gold Data Contracts

**Revisi: 2026-11-18** (tahap *Gold Decision Freeze Preparation*) · Basis: **Silver v3**
(post-remediasi backlog 2026-11-18) · Status: **DESIGN ONLY** — kontrak ini belum
diimplementasikan.

> **Tidak ada tabel Gold yang dibuat.** `data/raw` dan `data/silver` **tidak diubah** oleh
> revisi ini (checksum `data/raw` 33/33; 17 tabel Silver non-backlog fingerprint identik).

**Legenda status (dipakai seragam di dokumen ini):**

- **APPROVED** — bukti memadai **dan** sudah disetujui manusia.
- **PROPOSED** — rekomendasi berbasis bukti, diajukan sebagai usulan; **belum** disetujui manusia.
- **OPEN** — bukti belum cukup untuk memutuskan / menunggu persetujuan manusia.

> **D1, D2, D3, D4 berstatus APPROVED (2026-12-07)** — sudah disetujui manusia setelah butir
> P1–P16 diverifikasi terhadap artefak repo (`docs/gold_human_decision_review.md` §0).
> Tabel Gold yang dibangun: 10 tabel Parquet, 49.394 baris; validator 132 PASS / 0 WARNING /
> 0 FAIL. Sumber angka & status (kanonik): `/tmp/decision_freeze.md`,
> `data/audit/gold_design/silver_schema_freeze.{md,json}`, `docs/silver_backlog_remediation_report.md`,
> `docs/gold_open_decisions.md`.

Silver yang dirujuk sudah diverifikasi dengan membaca Delta di Spark session baru
(laporan: `data/audit/gold_design/silver_actual_inspection.json`).

Konvensi yang berlaku untuk **semua** tabel fact Gold:

- Tidak ada kolom `*_id` yang Values karangan. Kunci bisnis = surrogate key deterministik
  (`<prefix>_<hash kolom kunci>`) **dan** kunci alami tetap disimpan sebagai kolom biasa.
- Setiap fact membawa `source_table` (nama tabel Silver), `source_file`, `retrieved_at_utc`,
  `metric_class`, `metric_basis` (bila relevan), `is_stock_snapshot` (bila relevan).
- Semua kolom `*_pct` menyimpan **persen** (bukan fraksi). Semua kolom `*_thousand` menyimpan
  **ribu** unit sesuai `unit_*` yang menyertainya.
- Nilai NULL pada kolom dimensi geografi **berarti "tidak ada kode resmi"**, bukan "nilai nol"
  dan bukan "wilayah tidak ada".
- `qc_flag` dan `qc_note` dari Silver diteruskan apa adanya; Gold tidak pernah menghilangkan flag.

---

## A. `gold_price_index`

**Status: APPROVED** — keputusan sisi Silver sudah disetujui manusia: D-2 (gabungan 3 label
pecahan jadi `GABUNGAN 18 KOTA`), D-4 (`GABUNGAN 18 KOTA` non-geografis, `geography_code=NULL`),
D-5 (`NASIONAL` → `'99'`), D-10 (BPS IHPP dikeluarkan dari Gold v1, 2026-11-17).
Tidak ada keputusan Gold baru yang menunggu pada kontrak ini. Catatan: perlakuan
`carried_forward` (417 baris pada `gold_price_index`) mengikuti D-11 — **APPROVED** (2026-12-07):
pertahankan nilai + `qc_flag`, jangan di-exclude/imputasi.

**Purpose.** Indeks harga propertiprimer (IHPR Primer) Bank Indonesia sebagai seri triwulanan
per wilayah, per tipe bangunan, per vintage publikasi — untuk dashboard harga dan perbandingan
regional.

| Aspek | Kontrak |
|---|---|
| **Source Silver** | `bank_indonesia/fact_price_index` (2.680 baris) |
| **Grain** | satu baris per (seri area, `building_type`, triwulan, `vintage`) |
| **Business key** | `(area, building_type, period, vintage)` — diverifikasi 0 duplikat di Silver |
| **Surrogate key** | `price_index_key` |
| **Dimensions** | `area`, `area_display_name`, `building_type`, `building_type_label`, `period`, `year`, `quarter`, `vintage`, `geography_level`, `geography_code`, `geography_name`, `geography_match_status`, `is_official_code`, `join_eligible`, `series_type` |
| **Measures** | `index_value` (double), `base_year` (int), `index_constructor`, `market_segment`, `index_type` |
| **Join** | `dim_geo` on `geography_code` **hanya** bila `is_official_code=true`; `dim_period` on `period`; `dim_property_type` on `building_type` |
| **Aggregation** | Tidak diagregasi lintas area. Rata-rata indeks antar kota **tidak bermakna** (indeks tidak additive). Yang boleh: `min`, `max`, `count`, `stddev` |
| **Null handling** | `index_value` tidak boleh NULL (Silver: 0 null). `geography_code` NULL jika tidak ada kode resmi. `geography_name` selalu terisi (nama mentah bila tak terpetakan) |
| **Geographic coverage** | 17 kota berkode + `NASIONAL` + `JABODEBEK-BANTEN` (ambigu) + `GABUNGAN 18 KOTA` (semantik aggregate, bukan wilayah) |
| **Time coverage** | Nasional: 2018Q1–2025Q3 (vintage 2025Q3) dan 2019Q1–2026Q3 (vintage 2026Q3). Kota/agregat: 2022Q2–2025Q3 / 2022Q2–2026Q3 |
| **Known limitations** | (1) Hanya 31 triwulan pertama untuk kota; (2) `GABUNGAN 18 KOTA` tidak boleh ditampilkan sebagai wilayah resmi (D-4); (3) `JABODEBEK-BANTEN` multi-wilayah; (4) 417 baris `carried_forward`; (5) indeks **bukan** harga |
| **Validation rules** | V-01 … V-06 (§ `gold_quality_rules.md`) |

**Tambahan kolom Gold (wajib):**

| Kolom | Jenis | Isi | Alasan |
|---|---|---|---|
| `series_type` | string | `national` \| `city` \| `multi_city_aggregate` | membedakan `NASIONAL` dari `GABUNGAN 18 KOTA` |
| `is_official_code` | boolean | false bila kode tidak berasal dari `dim_geography` berstatus `verified` | cegah `99` dipakai sebagai wilayah |
| `join_eligible` | boolean | true hanya bila `is_official_code` | join standar tinggal memfilter kolom ini |
| `index_constructor` | string | konstanta `Bank Indonesia` | pemisahan terhadap BPS IHPP |
| `base_year` | int | 2018 | wajib dipertahankan; tidak boleh default/null |
| `vintage` | string | `2025Q3` \| `2026Q3` | wajib; dua revisi tidak boleh digabung |
| `qc_flag`, `qc_note` | string | dari Silver | flag carry-forward |

---

## B. `gold_price_growth`

**Status: APPROVED (2026-12-07)** — D4 (anomali Samarinda 2022Q3) disetujui manusia; apply
disdiajukan sebagai usulan. Resolusi Silver (D-1 `bulan` korup, D-2 label pecahan) sudah
**APPROVED**.

**Purpose.** Pertumbuhan indeks SHPR (qoq & yoy) per wilayah/tipe, dengan anomali sumber
Samarinda 2022Q3 ditandai eksplisit dan seri agregat terkontaminasi dikuarantin.

| Aspek | Kontrak |
|---|---|
| **Source Silver** | `bank_indonesia/fact_price_growth` (4.864 baris) |
| **Grain** | satu baris per (seri area, `building_type`, triwulan, `vintage`, `growth_type`) |
| **Business key** | `(area, building_type, period, vintage, growth_type)` — 0 duplikat di Silver |
| **Dimensions** | sama seperti `gold_price_index` + `growth_type` |
| **Measures** | `growth_value_pct` (double, **persen**), `base_year`, `index_constructor` |
| **Join** | identik `gold_price_index` |
| **Aggregation** | `sum`/`avg` **dilarang** lintas wilayah. `avg` hanya boleh antar `building_type` **dalam** satu area pada satu triwulan |
| **Null handling** | `growth_value_pct` tidak boleh NULL (Silver: 0 null) |
| **Geographic coverage** | 17 kota + `JABODEBEK-BANTEN` (ambigu). **Tidak ada seri nasional.** Seri agregat pecahan dikuarantin (D-2) |
| **Time coverage** | 2022Q2–2025Q3 (vintage 2025Q3), 2022Q2–2026Q3 (vintage 2026Q3). `qoq` mulai 2022Q3 |
| **Known limitations** | (1) Tidak ada pertumbuhan nasional; (2) 184 baris `carried_forward`; (3) anomali Samarinda 2022Q3; (4) fragmen agregat 256 baris; (5) `GABUNGAN 16 KOTA` ≠ `GABUNGAN 18 KOTA` |
| **Validation rules** | V-07 … V-12 |

**Tambahan kolom Gold (wajib):**

| Kolom | Jenis | Isi | Alasan |
|---|---|---|---|
| `anomaly_flag` | string | `none` \| `anomaly_rebase_2002_2018` | **D4 (APPROVED 2026-12-07)**: anomali bi-processed saat rebase 2002=100 → 2018=100; ada di kedua vintage; **tidak ditandai Silver**, harus diambil dari `data/audit/silver_bi_validation.json`. Nama flag `anomaly_rebase_2002_2018` disetujui manusia |
| `anomaly_detail` | string | teksRingkas (published vs recomputed, selisih pp) | jejak audit |
| `anomaly_severity` | string | `info` \| `warning` \| `error` | anomali Samarinda = `warning` (bukan `error`: data BI valid, hanya basisnya berbeda) |
| `is_forecasting_eligible` | boolean | default `true`; `false` pada 16 baris anomali Samarinda | **D4 (APPROVED 2026-12-07)**: 16 baris (`qoq` 2022Q3 + `yoy` 2023Q2) dikecualikan dari fitur forecasting (input model/deret waktu); baris tetap ada di tabel dan tetap bisa ditampilkan sebagai nilai sumber |
| `qc_flag` | string | dari Silver; pada 16 baris anomali → `anomaly_rebase_2002_2018` | flag tidak pernah dihapus Gold; anomali BI ditambahkan di atas flag Silver |
| `series_type` | string | `city` \| `multi_city_aggregate` | — |
| `is_excluded_aggregate_fragment` | boolean | true untuk `(TERMASUK JABODEBEK`, `DAN BANTEN)`, `GABUNGAN 16 KOTA` | **D-2**: label pecahan. Jika `true`, baris tetap ada (traceability) tetapi `join_eligible=false` dan tidak masuk agregat dashboard |
| `qoq_available` | boolean | false bila triwulan pertama seri | `qoq` tidak ada untuk triwulan pertama |

**Nilai anomali yang harus dipertahankan (dari `silver_bi_validation.json`):**

| Area | Tipe | Periode | published_growth_pct | recomputed_growth_pct | selisih (pp) |
|---|---|---|---|---|---|
| SAMARINDA | BESAR | 2022Q3 | −0,478519 | −0,705996 | 0,227477 |
| SAMARINDA | BESAR | 2022Q3 | −0,480000 | −0,699301 | 0,219301 |
| SAMARINDA | KECIL | 2022Q3 | 1,168534 | 1,085495 | 0,083039 |
| SAMARINDA | KECIL | 2022Q3 | 1,170000 | 1,087695 | 0,082305 |
| SAMARINDA | MENENGAH | 2022Q3 | 0,672003 | 0,332136 | 0,339867 |
| SAMARINDA | MENENGAH | 2022Q3 | 0,670000 | 0,334021 | 0,335979 |
| SAMARINDA | TOTAL | 2022Q3 | 0,273399 | 0,029073 | 0,244325 |
| SAMARINDA | TOTAL | 2022Q3 | 0,270000 | 0,028506 | 0,241494 |

**Aturan D4 (APPROVED 2026-12-07).** Cakupan anomali = **16 baris**: 8 `qoq` pada
periode `2022Q3` + 8 `yoy` pada periode `2023Q2` (masing-masing 4 `building_type` × 2 `vintage`).

**Flag ditentukan algoritma, bukan daftar hardcode:**
1. ambil `fact_price_index` (`base_year=2018`) dan `fact_price_growth` untuk area `SAMARINDA`;
2. hitung ulang pertumbuhan dari indeks — `qoq` → basis triwulan sebelumnya (Q1 memakai Q4 tahun
   sebelumnya), `yoy` → basis triwulan sama tahun sebelumnya;
3. `Δ = published_growth_pct − recomputed_growth_pct`;
4. **flag bila `|Δ| ≥ 0,05` poin persen** → `anomaly_flag='anomaly_rebase_2002_2018'`,
   `qc_flag='anomaly_rebase_2002_2018'`, `is_forecasting_eligible=false`.

Dengan ambang 0,05 pp tepat 16 baris terflag (Δ = 0,0823–0,3481 pp) dan tidak ada baris lain
(bukti: `data/audit/gold_pre_freeze_audit/bi_growth_recomputed.csv`).
**Validator wajib mencakup `qoq` DAN `yoy`** — validasi Silver 2026-11-17 hanya membandingkan
pasangan `qoq` (2.432 pasangan) → 8 outlier; pasangan `yoy` menambah 8 outlier lagi.

Nilai sumber **dipertahankan apa adanya** — tidak ada rescale, imputasi, penghapusan, dan tidak
ada penghapusan indeks asli maupun seluruh baris Samarinda. Sel tetap ada di tabel Gold dan tetap
bisa ditampilkan sebagai nilai sumber, tetapi **dikecualikan dari fitur forecasting**
(`is_forecasting_eligible=false`). Penyebab: BI memublikasikan pertumbuhan Samarinda yang
menyentuh triwulan pra-rebase **2022Q2** masih berbasis 2002=100 sementara indeksnya 2018=100
(`data/raw/bank_indonesia/bi_shpr_metadata_2022.pdf` §5.4).
**OPEN — perlu verifikasi:** nama flag `anomaly_rebase_2002_2018` dan apakah pengecualian
forecasting cukup di flag atau perlu tabel/kolom terpisah.

---

## C. `gold_housing_backlog`

**Status: APPROVED (2026-12-07)** — D2 (satu tabel fakta + `backlog_type` + kolom cakupan) dan
D1 (master wilayah) disetujui manusia (D-6, D-7 ikut APPROVED).
Angka di bawah berasal dari Silver v3 (post-remediasi backlog 2026-11-18).

**Purpose.** Backlog perumahan Indonesia (Backlog 1 dan Backlog 2) per wilayah dan tahun
observasi, sebagai konteks kebutuhan perumahan.

| Aspek | Kontrak |
|---|---|
| **Source Silver** | `bps/fact_housing_backlog` (2.212 baris, Silver v3) |
| **Grain** | satu baris per (level, kode/nama wilayah, `backlog_type`, `observation_year`) |
| **Business key** | `(geography_level, geography_name, observation_year, backlog_type)` — 0 duplikat di Silver |
| **Dimensions** | `geography_level`, `geography_code`, `geography_name`, `geography_name_canonical`, `geography_name_source`, `geography_match_status`, `geography_status`, `backlog_type`, `observation_year`, `year`, `province_code`, `province_name` |
| **Measures** | `value_pct` (double, **persen**), `households_thousand` (double, **ribu rumah tangga**), `unit_pct`, `unit_households` |
| **Expected row count** | **2.212** = (514 kab/kota + 39 baris provinsi) × 2 tipe × 2 tahun. **Ledger rekonsiliasi bukan isi tabel**: `data/audit/backlog_reconciliation.csv` = 2.224 baris union before/after (2.170 + 36 + 12 + 6) |
| **Join** | `dim_geo` via `geography_code` bila `is_official_code=true`; join **nama ternormalisasi** → `dim_regency`/`dim_province` hanya untuk baris yang belum punya kode |
| **Aggregation** | **Hanya** agregasi ke atas (regency → province → national) dan **hanya** dalam `backlog_type` yang sama. **Dilarang** menjumlahkan `backlog_1` dan `backlog_2` (overlap populasi). `sum` `households_thousand` **dilarang** di atas level regency (jumlah rumah tangga ≠ jumlah backlog; yang boleh dijumlahkan hanya `value_pct` dengan bobot populasi, dan bobot itu tidak ada) |
| **Null handling** | `value_pct`/`households_thousand` boleh NULL **hanya** bila `is_source_value_missing=true` (36 baris). NULL **tidak boleh** menjadi 0. `geography_code` NULL = tanpa kode resmi (36 baris: 8 baris 2 wilayah tak terpetakan + 28 baris 2 label PDF terpotong) |
| **Geographic coverage** | **Satu tabel** untuk kedua tipe. `backlog_1`: 514 wilayah + 39 baris provinsi (38 provinsi + 1 `Indonesia`); `backlog_2`: 514 wilayah + 39 baris provinsi. **Cakupan sumber kedua tipe identik (514/514)**. 21 baris wilayah sumber dengan celah nilai (15 tanpa nilai + 6 parsial) → **36 baris fact Silver dengan nilai NULL** (18 per tahun, semua `backlog_1`) |
| **Time coverage** | `observation_year` 2025 dan 2026, `frequency='tahunan'`. **Tidak boleh dipresentasikan sebagai triwulanan** |
| **Known limitations** | (1) 21 baris wilayah sumber dengan celah nilai → 36 baris fact NULL, semua `backlog_1`; (2) 28 baris karantina 2 label PDF terpotong (`Kab. Bolaang Mongondow`, `Kab. Ogan Komering Ulu`); (3) 8 baris tanpa kode untuk 2 wilayah tak terpetakan (Pasangkayu, Kepulauan Tanimbar) — menunggu D1; (4) satuan rumah tangga ≠ unit; (5) `value_pct` Backlog 1 dan 2 punya definisi berbeda → `backlog_type` wajib ada; (6) cakupan per kode = 505 dari 514 wilayah |
| **Validation rules** | V-13 … V-19 |

**Angka final backlog (level & satuan dibedakan — selalu sebut levelnya):**

| Kategori | Angka | Definisi |
|---|---|---|
| Baris wilayah sumber dengan celah nilai | **21** | baris tabel hasil ekstraksi PDF (1 baris = 1 wilayah × 1 tipe backlog, 4 sel: persen + RT untuk 2025 dan 2026) dengan ≥1 sel kosong — 15 tanpa nilai + 6 parsial; semua `backlog_1`, semua level kab/kota |
| Sel kosong di sumber | **72** | 15×4 + 6×2; status `missing_source_na` 54, `missing_source_dash` 18 |
| Baris Silver (fact) dengan nilai NULL | **36** | 18 untuk 2025 + 18 untuk 2026; semua `backlog_1`; `value_pct` NULL = 36, `households_thousand` NULL = 36 |
| `qc_flag='source_value_missing'` | **36** | — |
| Baris fact Silver | **2.212** | (514 + 39) × 2 tipe × 2 tahun |

**Tambahan kolom Gold (wajib):**

| Kolom | Jenis | Isi | Alasan |
|---|---|---|---|
| `backlog_type` | string | `backlog_1` \| `backlog_2` | **kolom kunci**; kedua tipe dipisah di satu tabel (D2, Opsi A). Nilai mengikuti Silver v3 (`backlog_type` 1.106 / 1.106) |
| `coverage_denominator` | int | **514** (kab/kota) per tipe; **39** baris provinsi per tipe (38 provinsi + 1 `Indonesia`) | menyatakan cakupan secara jujur di dashboard |
| `coverage_note` | string | **wajib memuat kalimat ini persis**: "21 baris wilayah sumber menghasilkan 36 baris fact dengan kedua kolom NULL, atau 72 sel kosong." — ditambah konteks cakupan, mis. `"backlog 1: 514 dari 514 wilayah; 21 baris wilayah sumber menghasilkan 36 baris fact dengan kedua kolom NULL, atau 72 sel kosong."`, `"backlog 2: 514 dari 514 wilayah; 0 baris dengan celah nilai"` | teks siap tampil; jujur soal celah nilai, bukan sekadar angka; kalimat dikunci agar sama di semua dokumen |
| `is_source_value_missing` | boolean | true bila `value_pct` atau `households_thousand` NULL karena sumber | membedakan "tidak ada data" dari "nilai nol" |
| `value_pct_status` | string | `value` \| `missing_source_na` \| `missing_source_dash` \| `missing_source_ellipsis` \| `missing_source_empty` \| `approx_zero_source` | status sel sumber, diteruskan apa adanya dari Silver v3 |
| `households_thousand_status` | string | enum yang sama seperti `value_pct_status` | idem |
| `value_pct` | double | NULL bila `value_pct_status` berawalan `missing_`; **NULL tidak pernah menjadi 0** | hanya `approx_zero_source` yang bernilai 0, dan itu pun statusnya eksplisit |
| `households_thousand` | double | NULL bila `households_thousand_status` berawalan `missing_`; **NULL tidak pernah menjadi 0** | idem |
| `source_page` | int | nomor halaman PDF | jejak sumber per baris (Silver v3) |
| `source_line` | int | nomor baris PDF | jejak sumber per baris (Silver v3) |
| `source_text` | string | baris PDF mentah | jejak sumber per baris (Silver v3) |
| `geography_status` | string | `unmapped_vintage_2026_renamed` (2 wilayah tak terpetakan) \| `unmapped_truncated_source_label` (2 label PDF terpotong) \| NULL bila terpetakan | membedakan "belum terpetakan" dari "terpetakan" |
| `join_eligible` | boolean | true hanya bila ada `geography_code` resmi | join standar tinggal memfilter kolom ini |
| `is_national_aggregate` | boolean | true bila nama = `Indonesia` | mencegah `Indonesia` dihitung sebagai provinsi |
| `backlog_type_label` | string | `"Backlog 1 - tinggal di rumah bukan milik sendiri"`, `"Backlog 2 - pemilik rumah tidak layak huni"` | definisi panjang di `indicator_definition` tidak cocok untuk label dashboard |
| `indicator_definition` | string | **dipecah** per `backlog_type`, bukan satu teks gabungan | Silver hanya menyimpan satu `indicator_definition` untuk dua tipe |
| `name_match_method` | string | `official_code` \| `normalized_name` \| `unmatched` | jejak cara pemetaan |
| `source_table` | string | `Tabel 2.1`…`Tabel 2.4` | jejak tabel PDF asal |

**Catatan remediasi Silver (2026-11-18).** Dua cacat Silver lama sudah diperbaiki di Silver
bukan di Gold: 12 baris `backlog_1` dengan kolom tergeser (nilai kini di kolom benar) dan 30 baris
hilang (kembali sebagai NULL + status sumber). 17/17 regression PASS. Angka lama "499 vs 514"
dan "494 vs 509" sudah **obsolet** — cakupan sumber kedua tipe identik 514/514.

**OPEN — perlu verifikasi / menunggu persetujuan manusia:** (a) apakah 21 baris wilayah dengan
celah nilai ikut dibawa sebagai baris NULL atau cukup disebut di `coverage_note`; (b) nama kolom
`is_source_value_missing` vs `value_is_missing`; (c) status `unmapped_vintage_2026_renamed` vs
`unmapped_post_2026_split`; (d) apakah `dim_wilayah_successor` masuk Gold sebagai tabel baru.

---

## D. `gold_housing_condition`

**Status: APPROVED** — seluruh keputusan sisi Silver untuk tabel BPS sudah disetujui manusia:
D-4 (level & kode diturunkan dari `kode_mentah`), D-8 (label `Kab. X NA NA` diperbaiki di
Silver v3, 0 baris tersisa), D-9 (normalisasi nama Silver untuk tabel BPS). Tidak ada
keputusan Gold baru yang menunggu pada kontrak ini.

**Purpose.** Indikator kondisi perumahan (layak huni, luas lantai ≥7,2 m², kepemilikan, sanitasi,
air minum) sebagai konteks kualitaspermalinkhousing.

| Aspek | Kontrak |
|---|---|
| **Source Silver** | `bps/fact_housing_condition` (1.148 baris) |
| **Grain** | satu baris per (wilayah, `indicator_code`, `observation_year`) |
| **Business key** | `(geography_level, geography_name, indicator_code, observation_year)` — 0 duplikat |
| **Dimensions** | `geography_level`, `geography_code`, `geography_name`, `geography_name_canonical`, `geography_match_status`, `indicator_code`, `indicator_subcategory`, `indicator_definition`, `observation_year`, `province_code` |
| **Measures** | `value` (double, **persen**), `unit` |
| **Join** | `dim_geo` via kode bila ada; selain itu via nama ternormalisasi. `indicator_code` **tidak** punya tabel dimensi sendiri — memakai `dim_indicator` (baru) atau literal |
| **Aggregation** | `sum`/`avg` **dilarang** (persen tidak additive). Yang boleh: tampilkan nilai apa adanya, atau `min`/`max` antarwilayah |
| **Null handling** | `value` tidak boleh NULL |
| **Geographic coverage** | [v2] 514 kab/kota (2 indikator) + 38 provinsi + 3 national + 3 baris `settlement_type`. **1.145 dari 1.148 baris punya kode resmi** (level + kode diturunkan dari `kode_mentah`) |
| **Time coverage** | 2025 (1.145 baris); 3 baris `air_minum_layak`(year 2019) |
| **Known limitations** | (1) 950 baris tanpa kode di Silver; (2) 3 baris `settlement_type` tidak mappable ke wilayah; (3) `air_minum_layak` tahun 2019 — **tidak boleh dibandingkan langsung** dengan indikator 2025; (4) 16 baris ambigu nama |
| **Validation rules** | V-20 … V-25 |

**Tambahan kolom Gold (wajib):**

| Kolom | Jenis | Isi | Alasan |
|---|---|---|---|
| `settlement_type` | string | `Perkotaan` \| `Perdesaan` \| `Perkotaan + Perdesaan` \| NULL | 3 baris `geography_level='settlement_type'` dipisah sebagai entitas non-wilayah |
| `is_national_aggregate` | boolean | true untuk `INDONESIA` | mencegah penghitungan sebagai provinsi |
| `observation_period_type` | string | konstanta `annual` | mencegah peny bacaan sebagai triwulanan |
| `name_match_method` | string | `official_code` \| `normalized_name` \| `unmatched` | jejak pemetaan |

---

## E. `gold_socioeconomic`

**Status: APPROVED** — D-9 (normalisasi nama Silver untuk tabel BPS) sudah disetujui manusia;
level & kode diturunkan dari `kode_mentah`. Tidak ada keputusan Gold baru yang menunggu pada
kontrak ini.

**Purpose.** Konteks daya beli (pengeluaran per kapita) dan status kepemilikan (milik sendiri vs sewa)
sebagai konteks sosio-ekonomi permukiman.

| Aspek | Kontrak |
|---|---|
| **Source Silver** | `bps/fact_socioeconomic` (623 baris) |
| **Grain** | satu baris per (wilayah, `indicator_code`, `indicator_subcategory`, `observation_year`) |
| **Business key** | `(geography_level, geography_name, indicator_code, indicator_subcategory, observation_year)` — `indicator_subcategory` **wajib**; tanpa itu 35 grup duplikat muncul |
| **Dimensions** | `geography_level`, `geography_code`, `geography_name`, `geography_name_canonical`, `geography_match_status`, `indicator_code`, `indicator_subcategory`, `indicator_definition`, `observation_year`, `province_code` |
| **Measures** | `value` (double), `unit` (`ribu rupiah/orang/tahun` ATAU `persen` — **ikut indikator, jangan dicampur**) |
| **Join** | sama seperti `gold_housing_condition` |
| **Aggregation** | `sum` **dilarang** (ribu rupiah dan persen tidak bisa dijumlahkan lintas indikator). Perbandingan antarindikator wajib lewat `unit` |
| **Null handling** | `value` tidak boleh NULL |
| **Geographic coverage** | 553 baris `pengeluaran_per_kapita` = 514 kab/kota + 38 provinsi + 1 national; 70 baris `proporsi_milik_dan_sewa` = 34 provinsi (×2 subcategory) + national (×2). **Hanya 99 baris punya kode resmi di Silver** |
| **Time coverage** | `pengeluaran_per_kapita` tahun 2026; `proporsi_milik_dan_sewa` tahun 2023. **Dua panel berbeda — tidak boleh digabung tanpa penanda** |
| **Known limitations** | [v2] (1) `geography_level` Silver **sudah benar** (514 regency + 106 province + 3 national, 0 salah label) dan 0 baris tanpa kode — **tidak perlu diturunkan ulang**; (2) `proporsi_milik_dan_sewa` hanya 34 provinsi; (3) tahun observasi berbeda antarindikator; (4) cakupan 514 kabupaten tidak identik dengan cakupan tabel statistik BPS (106 province + 3 national) |
| **Validation rules** | V-26 … V-31 |

**Tambahan kolom Gold (wajib):**

| Kolom | Jenis | Isi | Alasan |
|---|---|---|---|
| `entity_type` | string | `regency` \| `province` \| `national` | **tipe entitas diturunkan ulang dari hasil join nama**, bukan dari `geography_level` Silver |
| `entity_type_source` | string | `rederived_from_name_match` | menandai bahwa Silver salah label |
| `is_national_aggregate` | boolean | true untuk `INDONESIA` | mencegah penghitungan sebagai provinsi |
| `panel_id` | string | `per_capita_expenditure` \| `ownership_status` | menandai dua panel dengan tahun berbeda |
| `observation_period_type` | string | konstanta `annual` | mencegah peny bacaan sebagai triwulanan |
| `name_match_method` | string | `official_code` \| `normalized_name` \| `ambiguous` \| `unmatched` | jejak pemetaan |

---

## F. `gold_supply_context` → dipecah menjadi F1–F6

**Status: APPROVED (2026-12-07)** — D3 (grain & semantik basis supply) disetujui manusia,
termasuk F6 `gold_supply_project_latest` (tabel baru, sudah dibangun 34.470 baris).
D-14 (cakupan `gold_supply_project_event`) tetap **PROPOSED** — tabel event penuh di luar target
Gold v1; SUP-002 (38 provinsi) & SUP-003 (457 kabupaten) **OPEN** — dievaluasi terpisah, belum
masuk Silver.

**Mengapa dipecah.** Silver menyediakan 3 grain yang tidak kompatibel dengan 2 semantik basis:

| Semantik basis | Grain | Tabel Silver |
|---|---|---|
| `event_sum_not_stock` | proyek × bulan × tipe | `fact_supply_event`, `fact_supply_province_monthly_events`, `fact_supply_type_monthly_events` |
| `latest_recorded_state_not_stock` | wilayah/pengembang × tipe, atau proyek | `fact_supply_*_latest_state`, `fact_supply_project_latest` |

Menggabungkan keduanya dalam satu tabel Gold akan memaksa pembaca mengira `latest_recorded_state`
adalah snapshot stok — pelanggaran yang paling berbahaya di dataset ini. Karena itu usulan F dipecah.

**Aturan semantik wajib (D3, APPROVED 2026-12-07).**

1. Tabel **event** (F1, F2): `metric_basis='event_sum_not_stock'`.
2. Tabel **latest-state** (F3, F4, F5, F6): `metric_basis='latest_recorded_state_not_stock'`,
   `is_stock_snapshot=false`. Silver menyimpan nilai `metric_basis='latest_recorded_state'`; Gold
   **menormalkan** nilainya menjadi `latest_recorded_state_not_stock` agar penandaan eksplisit.
3. **Dilarang menyebut output ini stok.** Tidak boleh ada label, kolom, KPI, atau judul dashboard
   yang menyebut "stok", "stok tersedia", "supply tersedia", atau "per-unit available" untuk tabel
   mana pun di F1–F6. `Σ event_*` = 3.390.013 adalah **jumlah rekaman administratif, bukan unit**.
4. `state_year` = **kohort tahun pembaruan terakhir**, bukan waktu stok. Tidak boleh dipakai sebagai
   sumbu waktu kondisi supply. Aturan turunan: `state_year = year(state_as_of)`, dengan
   `state_as_of` = `bulan` pada 100% baris Silver (78 bulan, 2020-06 … 2026-11). Kolom
   `metric_basis` dan `state_year` **tidak ada** di Silver tabel proyek
   (`fact_supply_project_latest`, `fact_supply_event`) → keduanya kolom turunan Gold.
5. **Kosakata `metric_basis` (D3-g, OPEN).** Usulan Gold: `event_sum_not_stock` (tabel event) dan
   `latest_recorded_state_not_stock` (tabel latest-state). Silver hanya menyimpan `metric_basis`
   di 5 tabel agregat dengan literal `'latest_recorded_state'` → normalisasi Gold perlu
   persetujuan manusia (alternatif: pertahankan literal Silver).
6. **Penamaan metrik wajib eksplisit.** `project_combo_row_count` = 34.470 (kombinasi unik
   `(perumahan, pengembang, tipe_rumah)`), `distinct_project_name_count` = 33.870 (nilai
   `perumahan` distinct), `multi_row_project_name_count` = 436 nama dengan 2–7 baris.
   **33.870 tidak boleh** disebut "jumlah proyek unik"/"unique projects" di dokumen, KPI, atau
   dashboard.

### F1. `gold_supply_project_event`

**Status: semantik D3 APPROVED (2026-12-07)**; cakupan tabel event D-14 tetap **PROPOSED** (tabel ini di luar target Gold v1). Semantik: **event**, bukan stok.

| Aspek | Kontrak |
|---|---|
| **Source Silver** | `bp_tapera/fact_supply_event` (274.825 baris) |
| **Grain** | satu baris per (proyek, `tipe_rumah`, bulan) × status-bucket |
| **Business key** | `supply_event_key` (surrogate, **APPROVED 2026-12-07**) — `event_id` **tidak boleh** jadi PK. Bukti (audit 2026-11-18): `event_id` 274.822 distinct / 274.825 baris; identitas-8 Silver 274.818 distinct; fingerprint ternormalisasi Silver 274.823 distinct; fingerprint baris penuh **sumber** 274.825 distinct (0 duplikat byte) |
| **Dimensions** | `perumahan`, `pengembang`, `asosiasi`, `provinsi`, `province_code`, `kabupaten`, `regency_code`, `kecamatan`, `tipe_rumah`, `bulan_ym` (`YYYY-MM`), `bulan_tahun`, `bulan_bulan` |
| **Measures** | `subsidi_kavling`, `subsidi_pembangunan`, `subsidi_dibooking`, `subsidi_ready`, `subsidi_terjual`, `komersil`, `komersil_pembangunan`, `komersil_dibooking`, `komersil_tersedia`, `komersil_terjual`, `total_units_recorded` |
| **Join** | `dim_geo` via `regency_code` bila ada (454 kode, semua valid); `dim_geo` via `province_code` (37 kode); **kecamatan hanya sebagai label**, tidak pernah sebagai kunci join |
| **Aggregation** | **Dilarang** menjumlahkan `total_units_recorded` lintas bulan → menghasilkan penghitungan ulang unit (inflasi 1,735× terverifikasi di validasi Silver). Yang boleh: agregasi **per bulan** (`sum` dalam satu bulan), `count` event, `countDistinct` proyek. `metric_basis='event_sum_not_stock'` wajib dipertahankan |
| **Null handling** | `asosiasi` NULL 2.108 baris (11,5%) — boleh NULL. `regency_code` NULL 284 baris → `is_official_code=false`. Kolom status boleh 0 (bukan NULL) |
| **Geographic coverage** | 38 nama provinsi / 37 kode; 457 nama kabupaten / 454 kode; 2.571 nama kecamatan (tanpa kode) |
| **Time coverage** | 2020-06 … 2026-11 (78 bulan) |
| **Known limitations** | (1) `bulan` Silver korup (D1) — dipulihkan dari `event_id`; (2) 3 grup `event_id` duplikat / 6 baris — 4 baris `source_whitespace_normalization` (`VILLA TAMARA` 2022-02, `HERLITA RESIDENCE` 2024-05) dan 2 baris `event_id_collision_distinct_location` (`Perumahan Griya Nagita` 2025-09: `KAB BATANG` 3325 vs `KAB PEKALONGAN` 3326); **tidak ada baris dihapus/digabung**; (3) 79 baris `duplicate_grain_flag=true`; (4) 284 baris tanpa kode kabupaten; (5) bukan stok |
| **Validation rules** | V-32 … V-39 |

**Tambahan kolom Gold (wajib):**

| Kolom | Jenis | Isi | Alasan |
|---|---|---|---|
| `bulan_ym` | string | `YYYY-MM` | sumber tanggal yang sudah dipulihkan |
| `bulan_recovery_method` | string | `from_event_id` \| `from_calendar_string` \| `original` | **wajib** sampai D-1 diputuskan; menyatakan bahwa nilai bukan dari kolom Silver `bulan` |
| `metric_class` | string | `administrative_status_record` | mencegah pembacaan sebagai stok |
| `metric_basis` | string | `event_sum_not_stock` | sama |
| `is_stock_snapshot` | boolean | false | sama |
| `month_recovery_verified` | boolean | true bila hasil parsing cocok dengan `event_id` | 0 mismatch dari 274.825 baris (**bukan** 274.825 `event_id` unik: hanya 274.822 distinct → 3 grup dobel / 6 baris) |
| `is_duplicate_grain` | boolean | dari Silver `duplicate_grain_flag` | 79 baris |
| `is_duplicate_event_id` | boolean | true bila `event_id` muncul >1 | 6 baris |
| `duplicate_class` | string | `source_whitespace_normalization` (4 baris) \| `event_id_collision_distinct_location` (2 baris) \| NULL | membedakan duplikasi sumber vs tabrakan kunci; hanya deskriptif, **tidak** memicu penghapusan |
| `record_fingerprint` | string | sha256 18 kolom sumber apa adanya (baris penuh, byte) | 274.825 distinct di sumber; stabil antar refresh; jejak baris sumber |
| `supply_event_key` | string | surrogate PK: `record_fingerprint`; 4 baris whitespace-kolisi diberi suffix `#2` pada kemunculan kedua | `event_id` tidak unik (3 grup / 6 baris) → PK butuh surrogate. **D3-f**: membedakan 4 baris whitespace-kolisi butuh ordinal baris sumber; Silver tidak menyimpannya → Gold harus membaca ulang file sumber checksum-terverifikasi saat build (menunggu persetujuan manusia) |

### F2. `gold_supply_province_monthly`

**Status: semantik D3 APPROVED (2026-12-07)**; cakupan D-14 tetap **PROPOSED**. Semantik: **event bulanan**, bukan stok.

| Aspek | Kontrak |
|---|---|
| **Source Silver** | `bp_tapera/fact_supply_province_monthly_events` (3.238 baris) |
| **Grain** | satu baris per (provinsi, bulan, `tipe_rumah`) |
| **Business key** | `(province_code, bulan_ym, tipe_rumah)` — Silver punya **78 grup duplikat** (1 kode provinsi dipakai 2 nama) |
| **Dimensions** | `province_code`, `provinsi`, `bulan_ym`, `tipe_rumah` |
| **Measures** | `event_subsidi_*` (5), `event_komersil_*` (5), `event_records`, `projects` |
| **Join** | `dim_geo` via `province_code` |
| **Aggregation** | **Dilarang** menjumlahkan `event_*` lintas bulan. `projects` boleh `sum` per bulan. `event_records` = jumlah rekaman, boleh dijumlahkan **hanya** sebagai "jumlah rekaman status" (bukan unit) |
| **Null handling** | Tidak ada NULL di Silver. `province_code` tidak NULL |
| **Geographic coverage** | 38 nama / 37 kode |
| **Time coverage** | 78 bulan (2020-06 … 2026-11) |
| **Known limitations** | (1) `Σ event_*` = 3.386.479 vs 3.390.013 total event (99,89%); (2) 78 grup duplikat kunci; (3) `bulan` korup di Silver; (4) bukan stok |
| **Validation rules** | V-40 … V-43 |

**Tambahan kolom Gold (wajib):**

| Kolom | Jenis | Isi | Alasan |
|---|---|---|---|
| `metric_basis` | string | `event_sum_not_stock` | semantik eksplisit; Silver sudah menyimpan nilai ini |
| `is_stock_snapshot` | boolean | false | mencegah pembacaan sebagai stok |
| `metric_class` | string | `administrative_status_record` | mencegah pembacaan sebagai stok |

### F3. `gold_supply_province_latest`

**Status: APPROVED (D3, 2026-12-07)** — tabel ini di luar target Gold v1. Semantik: **latest recorded state**, bukan stok.

| Aspek | Kontrak |
|---|---|
| **Source Silver** | `bp_tapera/fact_supply_province_latest_state` (287 baris, v2) |
| **Grain** | satu baris per (provinsi, `tipe_rumah`) |
| **Business key** | `(province_code, tipe_rumah)` — Silver: 50 kombinasi unik, 51 baris (**1 grup dobel**) |
| **Dimensions** | `province_code`, `provinsi`, `tipe_rumah`, `state_as_of` (dipulihkan), `state_year` |
| **Measures** | `subsidi_*` (5), `komersil_*` (5), `projects` |
| **Join** | `dim_geo` via `province_code` |
| **Aggregation** | `sum` antarprovinsi **tidak** sama dengan stok (setiap provinsi = state terakhir proyeknya pada tanggal berbeda). **Hanya boleh** dijumlahkan sebagai "rekamam status terakhir yang tercatat" dengan label eksplisit |
| **Null handling** | [v2] `state_as_of` **sudah bersih** di Silver (teks `YYYY-MM`, sumber mentah di `bulan_source_date`); `state_year` **sudah terisi** (diturunkan dari `bulan`) |
| **Geographic coverage** | 51 baris untuk 38 provinsi × 2 tipe (seharusnya 76) → hanya sebagian provinsi yang punya baris tipe |
| **Time coverage** | `state_as_of` 8 nilai berbeda (2022-06 … 2026-10) — **berbeda antar provinsi**, jadi ini bukan snapshot seragam |
| **Known limitations** | (1) **Bukan stok** — status terakhir yang tercatat per proyek; (2) `state_as_of` berbeda antar provinsi; (3) `Σ` status = 395.434, hanya 11,7% dari 3.390.013 rekaman; (4) 1 grup dobel |
| **Validation rules** | V-44 … V-47 |

**Tambahan kolom Gold (wajib):**

| Kolom | Jenis | Isi | Alasan |
|---|---|---|---|
| `metric_basis` | string | `latest_recorded_state_not_stock` | semantik eksplisit; Silver menyimpan `latest_recorded_state` |
| `is_stock_snapshot` | boolean | false | mencegah pembacaan sebagai stok |
| `state_year` | int | tahun pembaruan terakhir (kohort, **bukan** waktu stok) | tidak boleh dipakai sebagai sumbu waktu kondisi |
| `state_as_of_min` | string | min `state_as_of` dalam grup turunan | jejak staleness antar provinsi |
| `state_as_of_max` | string | max `state_as_of` dalam grup turunan | idem |

### F4. `gold_supply_regency_latest`

**Status: APPROVED (D3, 2026-12-07)** — tabel ini di luar target Gold v1. Semantik: **latest recorded state**, bukan stok.

| Aspek | Kontrak |
|---|---|
| **Source Silver** | `bp_tapera/fact_supply_regency_latest_state` (2.014 baris, v2) |
| **Grain** | [v2] satu baris per (kabupaten, `tipe_rumah`, `state_year`) — 2.014 baris |
| **Business key** | `(regency_code, tipe_rumah)` |
| **Dimensions** | `regency_code`, `kabupaten`, `province_code`, `tipe_rumah`, `state_as_of` |
| **Measures** | `subsidi_*` (5), `komersil_*` (5), `projects` |
| **Join** | `dim_geo` via `regency_code` (453 kode, semua ada di `dim_regency`) |
| **Aggregation** | sama F3 — **bukan stok** |
| **Null handling** | `regency_code` tidak NULL. [v2] `state_year` **sudah terisi** di Silver (diturunkan dari teks `bulan`) |
| **Geographic coverage** | 453 dari 514 kabupaten (88%) |
| **Time coverage** | `state_as_of` 30 nilai berbeda (2020-07 … 2026-10) |
| **Known limitations** | (1) Bukan stok; (2) `state_as_of` berbeda antar kabupaten; (3) cakupan 453/514 |
| **Validation rules** | V-48 … V-51 |

**Tambahan kolom Gold (wajib):**

| Kolom | Jenis | Isi | Alasan |
|---|---|---|---|
| `metric_basis` | string | `latest_recorded_state_not_stock` | semantik eksplisit; Silver menyimpan `latest_recorded_state` |
| `is_stock_snapshot` | boolean | false | mencegah pembacaan sebagai stok |
| `state_year` | int | tahun pembaruan terakhir (kohort, **bukan** waktu stok) | tidak boleh dipakai sebagai sumbu waktu kondisi |
| `state_as_of_min` | string | min `state_as_of` dalam grup turunan | jejak staleness antar kabupaten |
| `state_as_of_max` | string | max `state_as_of` dalam grup turunan | idem |

### F5. `gold_supply_developer_latest`

**Status: APPROVED (D3, 2026-12-07)** — tabel ini di luar target Gold v1. Semantik: **latest recorded state**, bukan stok.

| Aspek | Kontrak |
|---|---|
| **Source Silver** | `bp_tapera/fact_supply_developer_latest_state` (15.096 baris) |
| **Grain** | satu baris per (pengembang, provinsi, `tipe_rumah`) |
| **Business key** | `(pengembang, provinsi, tipe_rumah)` — Silver: 15.090 kombinasi, 15.096 baris (**6 grup dobel**) |
| **Dimensions** | `pengembang`, `asosiasi`, `provinsi`, `tipe_rumah`, `state_as_of` |
| **Measures** | `subsidi_*` (5), `komersil_*` (5), `projects` |
| **Join** | **tidak ada join wilayah yang sah** — tabel ini tidak punya `province_code`, hanya `provinsi` (nama). Join ke `dim_geo` hanya lewat nama ternormalisasi dan hanya untuk label |
| **Aggregation** | `projects` boleh dijumlahkan perLiver (bukan stok). Status **tidak boleh** dijumlahkan menjadi "portofolio undeveloped" |
| **Null handling** | `asosiasi` NULL 312 baris (2,1%) |
| **Geographic coverage** | 38 nama provinsi, tanpa kode |
| **Time coverage** | `state_as_of` 76 nilai berbeda (2020-10 … 2026-10) |
| **Known limitations** | (1) Bukan stok; (2) tanpa kode wilayah; (3) 14.622 pengembang distinct untuk 15.096 baris; (4) `state_as_of` berbeda |
| **Validation rules** | V-52 … V-54 |

**Tambahan kolom Gold (wajib):**

| Kolom | Jenis | Isi | Alasan |
|---|---|---|---|
| `metric_basis` | string | `latest_recorded_state_not_stock` | semantik eksplisit; Silver menyimpan `latest_recorded_state` |
| `is_stock_snapshot` | boolean | false | mencegah pembacaan sebagai stok |
| `state_year` | int | tahun pembaruan terakhir (kohort, **bukan** waktu stok) | tidak boleh dipakai sebagai sumbu waktu kondisi |

### F6. `gold_supply_project_latest` (tabel baru)

**Status: APPROVED (D3, Opsi A — tabel inti grain proyek, 2026-12-07)** — sudah dibangun
34.470 baris.

| Aspek | Kontrak |
|---|---|
| **Source Silver** | `bp_tapera/fact_supply_project_latest` (34.470 baris = `project_combo_row_count` = 34.470 kombinasi unik `(perumahan, pengembang, tipe_rumah)`; `distinct_project_name_count` = 33.870 **nama** proyek distinct) |
| **Grain** | satu baris per proyek (state terakhir yang tercatat) |
| **Business key** | `(perumahan, pengembang, tipe_rumah, kecamatan)` — `kecamatan` masuk key untuk mengurangi 22 key proyek yang memuat >1 kecamatan (BARU-6) |
| **Dimensions** | `perumahan`, `pengembang`, `asosiasi`, `provinsi`, `province_code`, `kabupaten`, `regency_code`, `kecamatan`, `tipe_rumah`, `state_as_of`, `state_year` |
| **Measures** | `subsidi_*` (5), `komersil_*` (5), `total_units_recorded` |
| **Join** | `dim_geo` via `regency_code` bila ada; `kecamatan` hanya sebagai label, tidak pernah kunci join |
| **Aggregation** | **Tidak boleh** dijumlahkan menjadi angka stok. Bila butuh tabel turunan per wilayah, turunan itu wajib membawa `unit_coverage_ratio`, `state_as_of_min/max`, `projects_stale_share`, `metric_basis='sum_of_latest_per_project'`, `is_stock_snapshot=false` |
| **Null handling** | `asosiasi` NULL 475 baris; `regency_code` NULL 34 baris → `is_official_code=false` |
| **Geographic coverage** | OPEN — perlu verifikasi: jumlah distinct `province_code` / `regency_code` di `fact_supply_project_latest` tidak tercatat di `silver_schema_freeze` (hanya NULL count 34 `regency_code`) |
| **Time coverage** | `state_as_of` 78 nilai (2020-06 … 2026-11) |
| **Known limitations** | (1) **Bukan stok** — state terakhir per proyek, mewarisi `as_of` berbeda antar proyek; (2) hanya 11,7% dari total rekaman SUP-001; (3) 436 grup proyek dobel (`multi_row_project_name_count` = 436; 34.470 baris vs 33.870 nama proyek distinct) — `duplicate_grain_flag` Silver hanya true pada 4 baris, sehingga grup dobel lain **tidak** ditandai Silver dan harus ditangani di Gold; (4) tanpa `id_lokasi`/`unit_id` → unit tidak dapat ditelusuri |
| **Validation rules** | OPEN — perlu verifikasi (belum ada rentang V- baru; V-32 … V-39 dipakai F1) |

**Tambahan kolom Gold (wajib):**

| Kolom | Jenis | Isi | Alasan |
|---|---|---|---|
| `metric_basis` | string | `latest_recorded_state_not_stock` | semantik eksplisit; Silver `fact_supply_project_latest` **tidak** punya kolom `metric_basis` |
| `is_stock_snapshot` | boolean | false | mencegah pembacaan sebagai stok |
| `state_year` | int | tahun pembaruan terakhir (kohort, **bukan** waktu stok) | kolom `state_year` belum ada di Silver `fact_supply_project_latest` — diturunkan di Gold dari `state_as_of` |
| `age_months` | int | jarak `state_as_of` terhadap `as_of` dataset (2026-11) | mengukur staleness tiap proyek |
| `is_stale` | boolean | `age_months > 12` (ambang **APPROVED 2026-12-07**) | menandai state yang sudah tua |
| `duplicate_grain_flag` | boolean | diteruskan dari Silver, plus flag tambahan untuk **436 grup proyek dobel** | Silver hanya menandai 4 baris; grup dobel lain harus ditandai di Gold |
| `duplicate_group_size` | int | jumlah baris dalam grup dobel | besarnya duplikasi per proyek |
| `state_source_row_id` | string | penunjuk ke baris `fact_supply_event` asal | penelusuran ke rekaman event |

**Aturan SUP-002 / SUP-003 (OPEN).** Snapshot resmi Tapera per wilayah (SUP-002 = 38 provinsi,
SUP-003 = 457 kabupaten) **belum masuk Silver** dan dievaluasi **terpisah** sebelum integrasi;
statusnya **OPEN**. Snapshot tersebut tanpa tanggal (`as_of` tidak diketahui) dan definisi
Tapera-nya adalah jumlah rekaman, bukan inventaris unit unik — jadi tetap **bukan** stok.

---

## Q. `gold_geography_exceptions` (karantina)

**Status: APPROVED (2026-12-07)** — kategori baru dari D1, D2, dan D4 (`unmapped_vintage_2026_renamed`,
`unmapped_truncated_source_label`, `source_value_missing`, `anomaly_rebase_2002_2018`)
disetujui manusia. Isi karantina yang sudah disetujui (D-2, D-4, D-5, D-8) tetap
berlaku apa adanya.

**Purpose.** Menyimpan semua baris Silver yang gagal dipetakan atau memiliki karakter khusus,
sehingga tidak ada data yang hilang diam-diam dan semua keputusan bisa diaudit.

| Aspek | Kontrak |
|---|---|
| **Source Silver** | semua fact Silver (2.680 + 4.864 + 2.212 + 1.148 + 623 + 274.825 + 34.470 + agregat) |
| **Grain** | satu baris per (tabel sumber, kunci baris sumber, alasan pengecualian) |
| **Dimensions** | `source_table`, `source_row_key`, `source_file`, `exception_type`, `exception_reason`, `raw_region_name`, `raw_geography_code`, `source_vintage`, `exception_detected_at_utc` |
| **Measures** | `affected_row_count` (int) |
| **Join** | tidak ada |
| **Aggregation** | `count` per `exception_type` |
| **Null handling** | tidak relevan |
| **Geographic coverage** | seluruh Indonesia |
| **Time coverage** | sesuai sumber |
| **Known limitations** | tabel ini bukan untuk dashboard; hanya untuk QA dan jejak audit |
| **Validation rules** | V-55 … V-57 |

**Kategori pengecualian yang harus ada:**

> Catatan penamaan: dokumen kanonik `/tmp/decision_freeze.md` menyebut kolom ini
> `exception_category`; kontrak ini memakai nama kolom `exception_type` (tetap **OPEN — perlu
> verifikasi** mana yang dipakai di Gold).

| `exception_type` | Isi terverifikasi |
|---|---|
| `ambiguous_multi_region` | BI `JABODEBEK-BANTEN` (128 index + 256 growth) |
| `aggregate_label_fragment` | **0 (v2)** — 3 fragmen digabung jadi 1 seri `GABUNGAN 18 KOTA` di Silver; label asal ada di `area_label_variant`/`area_label_source` (256 baris) |
| `aggregate_mapped_to_national_code` | **0 (v2)** — `GABUNGAN 18 KOTA` kini `geography_code=NULL`, `geography_level='aggregate_group'`; `NASIONAL` → `'99'` |
| `unmatched_geography` | **Silver v3**: backlog **36** baris tanpa `geography_code` = 9 wilayah (2 struktural: Pasangkayu, Kepulauan Tanimbar; 7 dari 2 label PDF terpotong) + condition 3 (`settlement_type` non-geografis) + socio **0**. BI: 256 (index) + 512 (growth) baris tanpa kode, tetapi itu agregat 18 kota + `JABODEBEK-BANTEN` — masuk kategori `aggregate_*` / `ambiguous_multi_region`, bukan `unmatched` |
| `unparseable_source_label` | **Silver v3: 0 tersisa** — 6 nama `Kab. X NA NA` diperbaiki (D-8, **APPROVED**): nama asli pulih, teks mentah di `geography_name_source`, `qc_flag='source_label_repaired'` (12 baris, sudah habis di v3). Sisa: **2 label terpotong** (`Kab. Bolaang Mongondow`, `Kab. Ogan Komering Ulu`) → 28 baris karantina + `candidate_codes` |
| `national_aggregate_in_regency_level` | **0 (v2)** — `Indonesia` kini `geography_level='national'`, `geography_code='99'` (3 baris per tabel BPS) |
| `settlement_type_not_mappable` | 3 baris `air_minum_layak` 2019 |
| `ambiguous_name_match` | **v2: 0 untuk BPS** — level & kode diturunkan dari `kode_mentah`, bukan dari pencocokan nama. Sisanya: 2 label terpotong (28 baris backlog) dikarantina dengan `candidate_codes` |
| `duplicate_event_id` | 3 grup / 6 baris |
| `duplicate_grain_key` | 79 baris `duplicate_grain_flag=true`; 1 grup province_latest; 6 grup developer_latest |
| `null_state_year` | **0 (v2)** — `state_year` diturunkan dari teks `bulan` (province_latest 51→287, regency_latest 483→2.014 baris) |
| `source_date_corrupted` | **0 (v2)** — 328.310 baris dipulihkan: `bulan`/`state_as_of` kini teks `YYYY-MM`, sumber mentah di `bulan_source_date`, `event_id` **terisi pada 274.825/274.825 baris** (274.822 distinct → 3 grup dobel / 6 baris) |
| `known_source_anomaly` | Samarinda, 16 baris (`qoq` 2022Q3 + `yoy` 2023Q2) — **D4 (APPROVED 2026-12-07)**: flag `anomaly_rebase_2002_2018`, `is_forecasting_eligible=false` |
| `unmapped_vintage_2026_renamed` | **D1 (APPROVED 2026-12-07)** — 2 wilayah tak terpetakan (Pasangkayu, Kepulauan Tanimbar) → 8 baris `gold_housing_backlog` (2 wilayah × 2 tipe × 2 tahun) tanpa `geography_code`. Master v1 = 514 wilayah tetap; **tidak ada kode wilayah baru** yang dibuat |
| `unmapped_truncated_source_label` | **D1 (APPROVED 2026-12-07)** — 2 label PDF terpotong (`Kab. Bolaang Mongondow` ×4 wilayah, `Kab. Ogan Komering Ulu` ×3 wilayah) → **28 baris** Silver karantina (`qc_flag='ambiguous_truncated_source_name'`), `geography_code` NULL, `candidate_codes` terisi. Tidak dipaksakan ke satu kode |
| `source_value_missing` | **D2 (APPROVED 2026-12-07)** — 36 baris `bps/fact_housing_backlog` dengan `qc_flag='source_value_missing'` (18 per tahun, semua `backlog_1`); berasal dari 21 baris wilayah sumber dengan celah nilai (15 tanpa nilai + 6 parsial). Nilai **tetap NULL**, tidak pernah 0 |

---

## Kontrak Dimensi

### `dim_geo`

**Status: APPROVED (2026-12-07)** — D1 (master wilayah) disetujui manusia: master v1 +
tabel metadata suksesor. D-1-f (PK `dim_geo` untuk 2.682 baris tanpa kode) ikut disetujui:
surrogate per-`key_basis` (nama mentah + kode induk), 3.235/3.235 unik. Keputusan sisi Silver untuk kode wilayah (D-4, D-9) sudah **APPROVED**.

| Aspek | Kontrak |
|---|---|
| **Source Silver** | `dimensions/dim_geography` + `dim_province` + `dim_regency` + `dim_district` |
| **Grain** | satu baris per (level, `geography_code`) bila kode ada; per (level, `geography_name_norm`) bila tidak |
| **Primary key** | **Belum dapat ditetapkan tegas — menunggu keputusan manusia (D1-f, OPEN).** Kunci yang tertulis sebelumnya (`geo_key` + (level, `geography_code`) / (level, `geography_name_key`)) **tidak unik**: 2.682 baris tanpa kode menghasilkan **91 grup duplikat** pada (level, `geography_name_key`). Bukti kandidat yang unik: (level, `geography_code`) 0 duplikat (553 baris berkode); (`parent_geography_code`, `geography_name` (mentah)) 2.682/2.682 unik; Silver `dimensions/dim_district` (`regency_code`, `district_name`) 2.682/2.682 unik — tetapi kandidat itu memakai **nama mentah**, jadi berbeda dari grain di kontrak, dan memilihannya berarti mengubah grain. Referensi: `docs/gold_implementation_plan.md` §3.13; `docs/gold_implementation_readiness_report.md` §5. |
| **Dimensions** | `geography_level`, `geography_code`, `geography_name`, `geography_name_norm`, `geography_name_key` (kunci normalisasi), `parent_geography_code`, `parent_geography_name`, `province_code`, `province_name`, `geography_status` |
| **Measures** | `is_official_code` (bool), `join_eligible` (bool), `validation_status` (string) |
| **Join** | — |
| **Aggregation** | — |
| **Null handling** | `geography_code` NULL untuk district (2.682) — **wajib**, bukan bug |
| **Geographic coverage** | national 1, province 38, regency 514, district 2.682 |
| **Time coverage** | `valid_from` 2025-01-01 (kode wilayah) / 2026-01-01 (kecamatan); `valid_to` NULL semua |
| **Known limitations** | 26 nama kab/kota ternormalisasi duplikat; 121 kecamatan tanpa kode; `district_code` NULL 100% |
| **Validation rules** | V-58 … V-63 |

`join_eligible` = `is_official_code` AND level ∈ {national, province, regency}. District **tidak pernah** join-eligible.

**Aturan master wilayah (D1 — APPROVED 2026-12-07).**

1. **Master tetap 514 wilayah** — `dim_regency` (514 kode, snapshot BPS **2026-04-30**;
   `validation_status='verified'`) dipakai apa adanya. Master tidak di-upgrade in-place.
2. **Tidak boleh membuat kode wilayah baru.** Tidak ada konversi ke kode Kemendagri (tidak ada
   master Kemendagri di `data/raw`). D1 bukan pemetaan `Pasangkayu`→7605 atau
   `Kepulauan Tanimbar`→8101.
3. **Wilayah yang belum dapat dipetakan tetap unresolved:** `geography_code` NULL,
   `geography_status='unmapped_vintage_2026_renamed'`, `is_official_code=false`,
   `join_eligible=false`, dan masuk `gold_geography_exceptions`
   (`exception_category='unmapped_vintage_2026_renamed'`). Dampak backlog: **8 baris**
   (2 wilayah × 2 tipe × 2 tahun).
4. Relasi suksesor berbasis nama dicatat di tabel metadata terpisah `dim_wilayah_successor`
   (bawah) — bukan di `dim_geo`.

### `dim_wilayah_successor` (tabel metadata baru)

**Status: APPROVED (D1, 2026-12-07)**. Tabel **metadata, bukan fact**; tidak
menghasilkan kode wilayah baru dan tidak menambah baris ke `dim_geo`.

| Aspek | Kontrak |
|---|---|
| **Source** | bukti BPS Statistics Table snapshot 2026-11-05 (`vervar[].label`) + `docs/gold_open_decisions.md` §1.2 (B1–B13) |
| **Grain** | satu baris per **nama wilayah baru** (grain = nama, bukan kode) |
| **Business key** | PK = `successor_key` (surrogate) + (`nama_baru`, `nama_lama`) — `docs/gold_implementation_plan.md` §3.14. **Kunci bisnis sudah tegas**: `nama_baru` unik pada 29 baris (3 kandidat/metadata + 26 D1-e; 29 distinct), dan (`nama_baru`, `nama_lama`) unik 29/29. |
| **Dimensions** | `nama_baru`, `nama_lama`, `kode_lama`, `jenis_perubahan` (`ganti_nama_gabungan_tanpa_kode_terpisah` \| `ganti_nama_metadata_saja` \| `ganti_kode` \| `label_pemendekan`), `confidence` (`rendah` \| `sedang` \| `tinggi`) |
| **Measures** | `bukti_sumber` (string), `cakupan_tidak_terdefinisi` (boolean), `status_terpetakan` (string), `join_eligible` (boolean), `dampak_join` (string) |
| **Join** | ke `dim_geo` **hanya lewat nama** — tidak pernah lewat `kode_lama` sebagai kunci join. `join_eligible=false` untuk kandidat (Pasangkayu, Kepulauan Tanimbar) dan untuk 26 entri Papua (`ganti_kode`) |
| **Aggregation** | — |
| **Null handling** | tidak ada |
| **Row count** | **3 baris kandidat/metadata** (2 kandidat `join_eligible=false` + 1 metadata-murni) + **26 baris `ganti_kode`** (D1-e, metadata saja) |
| **Known limitations** | (1) Sumber tidak menyatakan apakah nilai pada `kode_lama` mencakup entitas lama, baru, atau keduanya — hence `cakupan_tidak_terdefinisi=true`; (2) master dibangun dari snapshot BPS **2026-04-30** (vintage tertua) → ketidaksatuan nama adalah konsekuensi vintage, bukan entri hilang; (3) payload terbaru memuat label gabungan (`Mamuju Utara / Pasangkayu`) sehingga `nama_baru` di sini adalah nama kanonik PDF 2026 |
| **Validation rules** | OPEN — perlu verifikasi (belum ada rentang V- baru) |

| `nama_baru` | `nama_lama` | `kode_lama` | `bukti_sumber` | `cakupan_tidak_terdefinisi` | `status_terpetakan` |
|---|---|---|---|---|---|
| `Pasangkayu` | `Mamuju Utara` | `7605` | BPS Statistics Table 2026-11-05 label (`vervar[7605].label = "Mamuju Utara / Pasangkayu"`) | true | `unmapped_vintage_2026_renamed` |
| `Kepulauan Tanimbar` | `Maluku Tenggara Barat` | `8101` | BPS Statistics Table 2026-11-05 label (`vervar[8101].label = "Maluku Tenggara Barat / Kepulauan Tanimbar"`) | true | `unmapped_vintage_2026_renamed` |
| `Toba` | `Toba Samosir` | `1206` | BPS Statistics Table 2026-11-05 label (`vervar[1206].label = "Toba Samosir / Toba"`) | true | `unmapped_vintage_2026_renamed` |

**Koreksi audit pra-freeze 2026-11-18** (`docs/gold_pre_freeze_audit.md` §1): (a) `Pasangkayu` dan
`Kepulauan Tanimbar` **tetap kandidat** — BPS sendiri memberi label gabungan pada 7605/8101 dan
tidak ada kode terpisah untuk nama baru di blok 76/81, sehingga bukti cakupan kode tidak ada;
(b) `Toba` **tidak pernah muncul** di sumber nilai (PDF memakai `Kab. Toba Samosir` → 1206 dan
`Kab. Samosir` → 1217, keduanya sudah `matched`), jadi baris ini metadata-murni tanpa dampak join;
(c) tabel ini hanya menutup **ganti-nama** — **26 entri Papua** memakai kode berbeda antara master
v1 (2026-04-30) dan payload BPS 2026-11-05 (mis. Merauke 9501→9401, Tolikara 9704→9418); kode
baru tidak punya baris data dan seluruh Silver konsisten memakai master v1 → dampak saat ini nol,
tapi tabel suksesor perlu kolom `jenis_perubahan` atau batasan eksplisit (item terbuka **D1-e**).

**Revisi 2026-11-18 (`docs/gold_human_decision_review.md` §1).** Skema tabel diperluas dengan
`jenis_perubahan`, `confidence`, `join_eligible`, `dampak_join`. Dua baris pertama menjadi
**kandidat dengan `join_eligible=false`** (bukti cakupan kode tidak ada; BPS memberi label
gabungan 7605/8101). Baris `Toba` = metadata perubahan nama saja. Ditambah **D1-e**: 26 entri
Papua dengan `jenis_perubahan='ganti_kode'`, `confidence='sedang'`, `join_eligible=false` —
**perubahan kode tidak otomatis berarti pemetaan**; tabel 26 baris lengkap di
`docs/gold_human_decision_review.md` §1.3.

**OPEN — perlu verifikasi:** nama status `unmapped_vintage_2026_renamed` vs
`unmapped_post_2026_split`; apakah tabel ini masuk Gold sebagai tabel baru; apakah `dim_regency`
di-upgrade in-place bila master resmi BPS diperoleh; bukti cakupan kode 7605 & 8101; cakupan 26
entri Papua (metadata dulu atau rekodifikasi saat Silver dibangun ulang). Catatan bukti: BPS sendiri menaruh Pasangkayu
di blok 76 (Sulawesi Barat) pada kode 7605, dan blok 62 (Kalimantan Tengah) tidak memuat
Pasangkayu — klaim lama "Pasangkayu = Kalimantan Tengah" **dibatalkan**
(`docs/gold_open_decisions.md` §1.0).

### `dim_period` (unified)

**Status: APPROVED** untuk struktur unified `period_type` (sudah konsisten dengan
`docs/gold_layer_design.md` §4); Silver `dim_period` tetap apa adanya (hanya triwulan).

| Aspek | Kontrak |
|---|---|
| **Source Silver** | `dimensions/dim_period` + turunan dari Tapera (`bulan_ym`) dan BPS (`observation_year`) |
| **Grain** | satu baris per (`period_type`, `period_key`) |
| **Primary key** | `period_key_id` (surrogate) + (`period_type`, `period_key`) — **kunci bisnis sudah tegas**: unik untuk **117** baris = 35 triwulan (`dimensions/dim_period`, 35 `period` distinct) + 78 bulan (Tapera `bulan` 2020-06 … 2026-11) + 4 tahun (BPS `observation_year` 2019, 2023, 2025, 2026). Referensi: `docs/gold_implementation_plan.md` §3.15; T-PER-01/T-PER-02; V-64. |
| **Dimensions** | `period_type` (`quarter` \| `month` \| `annual`), `period_key` (`2026Q3` \| `2026-10` \| `2026`), `year`, `quarter`, `month`, `period_label`, `period_index` |
| **Measures** | `is_period_end` (bool) |
| **Known limitations** | Silver `dim_period` hanya triwulan 2018Q1–2026Q3 (35 baris) dengan `period_index` mulai 8073 (bukan 1) — Gold **wajib** menyediakan `period_index` baru yang dimulai dari 1 per `period_type` agar bisa diurutkan |
| **Validation rules** | V-64 … V-66 |

**Ekspansi `period_type`** (sudah ada di kontrak, perluasan diperjelas):

| `period_type` | Sumber periode | Contoh `period_key` | Pemakai |
|---|---|---|---|
| `quarter` | BI SHPR (`period`) | `2026Q3` | `gold_price_index`, `gold_price_growth` |
| `month` | Tapera (`bulan_ym` / `bulan`) | `2026-10` | `gold_supply_project_event`, `gold_supply_province_monthly` |
| `annual` | BPS (`observation_year`) | `2026` | `gold_housing_backlog`, `gold_housing_condition`, `gold_socioeconomic` |

**Aturan penting:** Silver `dim_period` **tidak** boleh diperluas dengan periode bulanan/tahunan tanpa
`period_type`, dan tabel BPS **tidak boleh** dipaksa masuk `dim_period` sebagai triwulan.
