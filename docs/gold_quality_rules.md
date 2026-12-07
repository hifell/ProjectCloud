# Gold Quality Rules

Revisi: **2026-11-18** (tahap *Gold Decision Freeze Preparation*) · Status: **DESIGN ONLY**.

> **Belum ada tabel Gold yang dibuat.** `data/raw` dan `data/silver` **tidak dimodifikasi**
> (Silver v3 = pascaremiasi backlog 2026-11-18; tabel Silver non-backlog tidak berubah).

**Legenda status keputusan:**

| Status | Arti |
|---|---|
| **APPROVED** | bukti memadai **dan** sudah disetujui manusia |
| **PROPOSED** | rekomendasi berbasis bukti, diajukan sebagai usulan — **belum** disetujui manusia |
| **OPEN** | bukti belum cukup |

> **Per 2026-12-07: D1 (master wilayah), D2 (bentuk backlog), D3 (grain supply latest), dan D4
> (anomali Samarinda) berstatus APPROVED** — disetujui manusia setelah butir P1–P16 diverifikasi
> terhadap artefak repo (`docs/gold_human_decision_review.md` §0). Semua aturan turunan keempat
> keputusan tersebut sudah dieksekusi; Gold = 10 tabel Parquet, 49.394 baris; validator
> 132 PASS / 0 WARNING / 0 FAIL.
> Sumber angka: `data/audit/gold_design/silver_schema_freeze.{json,md}`,
> `docs/silver_backlog_remediation_report.md`, `docs/gold_open_decisions.md`.

Severity: **ERROR** = build Gold gagal · **WARNING** = build lanjut, artefak dilaporkan ·
**PASS** = terpenuhi.
Ambang berbasis angka terverifikasi dari Silver (lihat `data/audit/gold_design/`).

---

## 1. Aturan Gerbang Lintas Tabel (G-)

| ID | Severity | Aturan | Aus | Tindakan bila gagal |
|---|---|---|---|---|
| G-01 | ERROR | Setiap baris Gold harus punya `source_table` dan `source_row_key` yang tidak NULL | 100% baris | Build gagal |
| G-02 | ERROR | Tidak boleh ada kolom Gold yang menyimpan nilai stringified-null (`'NA'`, `'null'`, `'None'`, `'<NA>'`) | 0 nilai | Build gagal |
| G-03 | ERROR | Tidak boleh ada `geography_code` yang tidak ada di `dim_geography` **dan** tidak ditandai `is_official_code=false` | 0 | Build gagal |
| G-04 | ERROR | Tidak boleh ada kode geografi karangan: setiap `geography_code` non-NULL di Gold harus persis ada di `dim_geography` | 0 | Build gagal |
| G-05 | ERROR | `dim_geo` harus bebas duplikasi pada `(geography_level, geography_code)` untuk kode non-NULL | 0 grup | Build gagal |
| G-06 | ERROR | Tidak boleh ada baris Gold yang menggabungkan dua sumber berbeda dalam satu tabel tanpa kolom `metric_basis`/`panel_id` | 0 | Build gagal |
| G-07 | ERROR | Tiap join wajib melaporkan 3 angka (baris kiri, kanan, sesudah). Baris sesudah ≠ baris kiri → fan-out | 0 selisih | Build gagal |
| G-08 | ERROR | Nilai `index_value`, `growth_value_pct`, `value`, `total_units_recorded` tidak boleh NULL | 0 | Build gagal |
| G-08b | ERROR | Pengecualian G-08 untuk backlog: `value_pct` dan `households_thousand` **boleh NULL** hanya pada 36 baris yang berstatus nilai sumber hilang (`qc_flag='source_value_missing'`). NULL **tidak boleh** di-coerce menjadi 0 | 36 baris | Build gagal |
| G-09 | WARNING | Semua tabel Tapera harus punya `metric_class`, `metric_basis`, `is_stock_snapshot` dan `is_stock_snapshot=false` | 100% | Laporan |
| G-10 | ERROR | Tidak boleh ada tabel Gold yang berisi kolom `is_stock_snapshot=true` | 0 | Build gagal |
| G-11 | WARNING | Total baris Gold per tabel harus cocok dengan angka rekonsiliasi di `gold_layer_design.md` §11 (selisih ≤ jumlah duplikat yang diputuskan) | ≤ toleransi yang disetujui | Laporan |
| G-12 | ERROR | `base_year` pada `gold_price_index` dan `gold_price_growth` tidak boleh NULL dan harus > 0 | 100% | Build gagal |
| G-13 | ERROR | `vintage` tidak boleh NULL; satu tabel Gold tidak boleh mencampur dua vintage **tanpa** kolom `vintage` | 100% | Build gagal |
| G-14 | ERROR | Tidak boleh ada join `gold_price_index` ⟂ `gold_price_growth` pada `area` (lihat `gold_join_matrix.md` §3) | 0 | Build gagal |
| G-15 | ERROR | `gold_housing_backlog` tidak boleh menggabungkan `backlog_1` dan `backlog_2` ke dalam satu nilai teragregasi | 0 | Build gagal |
| G-16 | WARNING | Semua baris Silver yang tidak lolos ke Gold harus tercatat di `gold_geography_exceptions` | 100% | Laporan |
| G-17 | ERROR | Setiap agregasi wajib memeriksa `metric_basis` lebih dulu. Menjumlahkan atau menggabungkan baris dengan `metric_basis` berbeda (`event_sum_not_stock` vs `latest_recorded_state_not_stock`) | 0 | Build gagal |
| G-18 | ERROR | Tidak boleh ada kode wilayah baru yang dibuat. `dim_wilayah_successor` **tidak boleh** memetakan nama → kode (Pasangkayu→7605 dan Kepulauan Tanimbar→8101 **dilarang**); `dim_regency` (514 kode) tidak boleh diubah | 0 | Build gagal |
| G-19 | WARNING | Setiap aturan atau metadata yang bergantung pada D1–D4 harus mencantumkan status keputusan dan tidak boleh dieksekusi sebelum ada persetujuan manusia | 100% | Laporan |

---

## 2. `gold_price_index` (V-01 … V-06)

| ID | Severity | Aturan | Nilai terverifikasi |
|---|---|---|---|
| V-01 | ERROR | Grain unik `(area, building_type, period, vintage)` | 0 duplikat di Silver (2.680 baris) |
| V-02 | ERROR | `base_year` = 2018 untuk **seluruh** baris (dari Silver) | 1 nilai distinct |
| V-03 | ERROR | `index_type` = `IHPR_Primer` dan `market_segment` = `primer` untuk seluruh baris | 1 nilai distinct |
| V-04 | ERROR | `index_value` > 0 dan tidak NULL | Silver: 0 null |
| V-05 | WARNING | Jumlah baris `qc_flag='carried_forward'` harus dilaporkan per vintage dan **tidak boleh dihapus** | 417 total (164 / 253) |
| V-06 | ERROR | `GABUNGAN 18 KOTA` harus punya `is_official_code=false` dan `series_type='multi_city_aggregate'` | 128 baris |

---

## 3. `gold_price_growth` (V-07 … V-12)

| ID | Severity | Aturan | Nilai terverifikasi |
|---|---|---|---|
| V-07 | ERROR | Grain unik `(area, building_type, period, vintage, growth_type)` | 0 duplikat (4.864 baris) |
| V-08 | ERROR | `growth_type` ∈ {`qoq`,`yoy`}; keduanya harus punya jumlah baris sama per seri | 2.432 / 2.432 |
| V-09 | ERROR | **[v3, D4 APPROVED 2026-12-07]** 16 baris anomali Samarinda (8 `qoq` 2022Q3 + 8 `yoy` 2023Q2) **wajib** punya `anomaly_flag='anomaly_rebase_2002_2018'` (nama flag disetujui manusia) | 16 baris dari `docs/gold_pre_freeze_audit.md` §4.2 |
| V-10 | ERROR | Tidak boleh ada baris dengan `anomaly_flag='none'` yang berada di (SAMARINDA, 2022Q3, building_type mana pun, growth_type mana pun) | 0 baris |
| V-11 | ERROR | Baris dengan `is_excluded_aggregate_fragment=true` harus punya `join_eligible=false` dan tidak boleh masuk agregasi dashboard | 256 baris |
| V-12 | WARNING | `qc_flag='carried_forward'` harus dilaporkan dan dipertahankan | 184 baris |
| V-67 | ERROR | **[v3, D4 APPROVED 2026-12-07]** 16 baris anomali Samarinda wajib punya `is_forecasting_eligible=false` → **dikecualikan dari fitur forecasting** | 16 baris |
| V-68 | ERROR | Nilai sumber 16 baris anomali **wajib dipertahankan apa adanya** — tidak boleh di-rescale, diimputasi, atau dihapus | 0 perubahan nilai |
| V-69 | WARNING | Selisih `published_growth_pct` vs `recomputed_growth_pct` pada 16 baris anomali wajib dilaporkan | 0,0823–0,3481 poin persen |

---

## 4. `gold_housing_backlog` (V-13 … V-19, V-70 … V-78)  ·  [D2 **APPROVED**] [D1 **APPROVED**]

| ID | Severity | Aturan | Nilai terverifikasi |
|---|---|---|---|
| V-13 | ERROR | Grain unik `(geography_level, geography_code, geography_name, backlog_type, observation_year, geography_name_occurrence)` | 0 duplikat (**2.212 baris, Silver v3**) |
| V-14 | ERROR | `observation_year` ∈ {2025, 2026}; `frequency` = `tahunan`; `observation_period_type` = `annual` | 2 nilai |
| V-15 | ERROR | `backlog_type` ∈ {`backlog_1`,`backlog_2`} dan `indicator_definition` harus **dipecah per tipe** | 2 tipe |
| V-16 | WARNING | **[v3]** Cakupan per tipe harus dinyatakan eksplisit: `coverage_denominator` = **514 wilayah kab/kota per tipe** + 39 baris provinsi per tipe (angka lama 494/509 sudah usang) | 514 + 39 per tipe |
| V-17 | ERROR | Baris dengan `is_national_aggregate=true` (nama `Indonesia`) tidak boleh dihitung sebagai provinsi | 2 baris |
| V-18 | WARNING | **[v3]** 8 nama `Kab. X NA NA` **sudah diperbaiki di Silver v3** (`qc_flag='source_label_repaired'` → 0 baris tersisa, D-8 **APPROVED**) | 0 baris |
| V-19 | ERROR | `unit_households` = `ribu rumah tangga` dan `unit_pct` = `persen` harus selalu menyertai nilai; tidak boleh ada baris tanpa unit | 100% |
| V-70 | ERROR | **[v3]** Nilai NULL pada `value_pct`/`households_thousand` **tidak boleh** di-coerce menjadi 0 pada tahap mana pun (build, agregasi, view) | 36 baris |
| V-71 | ERROR | **[v3]** Jumlah baris NULL harus **36 per kolom** (`value_pct` dan `households_thousand`), **18 per tahun** (2025 dan 2026), semuanya `backlog_type='backlog_1'` | 36 / 36 · 18 + 18 |
| V-72 | WARNING | **[v3]** **21 baris wilayah sumber dengan celah nilai** (15 tanpa nilai + 6 parsial) **wajib** disebut eksplisit di `coverage_note` setiap tipe | 21 baris |
| V-73 | ERROR | **[v3]** `coverage_denominator` = 514 (kab/kota) per tipe dan 39 (provinsi) per tipe; kolom ini **bukan** kunci join | 514 / 39 |
| V-74 | ERROR | **[v3]** 28 baris label PDF terpotong **tetap karantina**: `qc_flag='ambiguous_truncated_source_name'`, `geography_code` NULL, `candidate_codes` hanya jejak — tidak boleh dipetakan ke kandidat mana pun. Routed ke `gold_geography_exceptions` (`exception_category='unmapped_truncated_source_label'`) | 28 baris |
| V-75 | ERROR | **[v3]** 36 baris tanpa `geography_code` (8 struktural: Pasangkayu, Kepulauan Tanimbar; + 28 terpotong) **tidak boleh** dipaksakan ke kode mana pun; `is_official_code=false`, `join_eligible=false` | 36 baris |
| V-76 | ERROR | **[v3]** Kolom jejak `source_page`, `source_line`, `source_text` harus **non-empty pada setiap baris** | 2.212/2.212 |
| V-77 | ERROR | **[v3]** Penanda nilai hilang harus konsisten: `qc_flag='source_value_missing'` (dan/atau `is_source_value_missing`) tepat pada 36 baris yang NULL; status sel ∈ {`value`, `missing_source_na`, `missing_source_dash`, `missing_source_ellipsis`, `missing_source_empty`, `approx_zero_source`} | 36 baris |
| V-78 | WARNING | **[D2 APPROVED 2026-12-07]** (a) nama kolom penanda: `is_source_value_missing` (dipakai di Gold); (b) 21 baris wilayah dengan celah nilai **dibawa sebagai baris NULL** + status sumber, bukan cukup disebut di `coverage_note` | 36 baris NULL, `is_source_value_missing=true` |

---

## 4B. `dim_wilayah_successor` (V-79 … V-84)  ·  [D1 **APPROVED**] — tabel metadata

| ID | Severity | Aturan | Nilai terverifikasi |
|---|---|---|---|
| V-79 | ERROR | Tabel **tidak boleh** membuat kode wilayah baru. `kode_lama` (7605, 8101, 1206) adalah acuan historis dan **tidak boleh** menjadi nilai `geography_code` di Gold | 0 kode baru |
| V-80 | ERROR | Pemetaan hanya **berbasis nama**: satu-satunya join ke tabel ini pada `nama_baru` (= `geography_name_source` Silver, cocok persis). Join pada kode, dan join ke `dim_regency` pada nama, **dilarang** (26 grup nama duplikat) | 3 baris |
| V-81 | ERROR | `cakupan_tidak_terdefinisi` = **true** pada seluruh baris: sumber tidak menyatakan apakah nilai pada kode lama mencakup entitas lama, entitas baru, atau keduanya | 3/3 baris |
| V-82 | ERROR | Jumlah baris tabel harus **tepat 3** (`Pasangkayu`←`Mamuju Utara`, `Kepulauan Tanimbar`←`Maluku Tenggara Barat`, `Toba`←`Toba Samosir`) | 3 baris |
| V-83 | ERROR | `dim_regency` (514 kode, master v1) **tidak boleh** diubah atau di-upgrade in-place; upgrade hanya sebagai versi baru bila master resmi BPS diperoleh | 514 kode |
| V-84 | WARNING | **[D1 APPROVED 2026-12-07]** (a) nama status `unmapped_vintage_2026_renamed` (dipakai di Gold); (b) tabel ini **masuk Gold** sebagai tabel metadata baru (`dim_wilayah_successor`, 32 baris) | 32 baris |

---

## 5. `gold_housing_condition` (V-20 … V-25)

| ID | Severity | Aturan | Nilai terverifikasi |
|---|---|---|---|
| V-20 | ERROR | Grain unik `(geography_level, geography_name, indicator_code, observation_year)` | 0 duplikat (1.148 baris) |
| V-21 | ERROR | `observation_year` ∈ {2019, 2025}; baris 2019 harus ditandai `is_outlier_year=true` dan tidak boleh dibandingkan langsung dengan 2025 | 3 baris |
| V-22 | ERROR | 3 baris `geography_level='settlement_type'` harus dipisah ke `settlement_type` dan tidak boleh di-join ke wilayah | 3 baris |
| V-23 | ERROR | `unit` = `persen` untuk seluruh baris | 1 nilai |
| V-24 | ERROR | 16 baris dengan `name_match_method='ambiguous'` tidak boleh menerima kode wilayah | 16 baris |
| V-25 | WARNING | `is_official_code=true` harus jauh lebih tinggi daripada Silver (target: ≥ 95% baris wilayah terpetakan, Silver hanya 198/1.148) | target |

---

## 6. `gold_socioeconomic` (V-26 … V-31)

| ID | Severity | Aturan | Nilai terverifikasi |
|---|---|---|---|
| V-26 | ERROR | Grain unik **harus** menyertakan `indicator_subcategory` | 35 grup duplikat hilang dengan subcategory |
| V-27 | ERROR | [v2] `entity_type` = `geography_level` Silver (sudah diturunkan dari `kode_mentah`); verifikasi `geography_code ∈ dim_geography` | 623/623 baris socio punya kode; 0 salah level |
| V-28 | ERROR | `unit` harus konsisten per `indicator_code`; `pengeluaran_per_kapita` ≠ `persen` | 2 unit |
| V-29 | ERROR | Kedua indikator punya `observation_year` berbeda (2026 vs 2023) → `panel_id` wajib membedakan; tidak boleh dijumlahkan | 2 panel |
| V-30 | ERROR | Baris `geography_name='INDONESIA'` harus `entity_type='national'`, `is_national_aggregate=true` | 3 baris |
| V-31 | WARNING | 18 baris `name_match_method='ambiguous'` harus dilaporkan | 18 baris |

---

## 7. `gold_supply_project_event` (V-32 … V-39)

| ID | Severity | Aturan | Nilai terverifikasi |
|---|---|---|---|
| V-32 | ERROR | `bulan_ym` harus =~ `^\d{4}-\d{2}$` pada 100% baris | 274.825/274.825 pulih dari `event_id` |
| V-33 | ERROR | `bulan_ym` hasil parsing **wajib** dibandingkan dengan `YEAR`/`MONTH` dari kolom `bulan` Silver (koreksi 0-based +1); selisih harus 0 | 0 mismatch dari 274.825 |
| V-34 | ERROR | `month_recovery_method` tidak boleh NULL | 100% |
| V-35 | ERROR | `is_stock_snapshot` = false dan `metric_class` = `administrative_status_record` | 100% |
| V-36 | WARNING | `Σ total_units_recorded` harus = 3.390.013 (atau 3.390.013 + 6 bila `event_id` duplikat tidak di-dedup) | 3.390.013 |
| V-37 | ERROR | 6 baris `event_id` duplikat harus ditandai `is_duplicate_event_id=true` | 3 grup |
| V-38 | WARNING | 79 baris `duplicate_grain_flag=true` harus dilaporkan | 79 baris |
| V-39 | ERROR | Tidak boleh ada agregasi `total_units_recorded` lintas bulan di Gold maupun di view dashboard | 0 |

---

## 7B. Aturan Lintas Tabel Supply / `gold_supply_project_latest` (V-85 … V-90)  ·  [D3 **APPROVED**]

| ID | Severity | Aturan | Nilai terverifikasi |
|---|---|---|---|
| V-85 | ERROR | `metric_basis` wajib **non-NULL pada 100% baris** setiap tabel supply; nilainya hanya boleh `event_sum_not_stock` atau `latest_recorded_state_not_stock` | 100% |
| V-86 | ERROR | **Jumlah event tidak boleh dipublikasikan sebagai "stok".** `Σ event_*` = 3.390.013 adalah jumlah rekaman administratif, bukan unit; hanya boleh disajikan dengan label "jumlah rekaman" | 3.390.013 |
| V-87 | ERROR | **State terakhir yang tercatat tidak boleh dipublikasikan sebagai "stok".** Label wajib "status terakhir yang tercatat" / "rekaman status", tidak boleh "stok", "persediaan", "belum terjual", "unbuilt units" | 100% |
| V-88 | ERROR | `state_year` adalah **kohort** pembaruan terakhir tiap proyek, bukan waktu. Tidak boleh dipakai sebagai sumbu waktu atau filter "kondisi supply tahun X" | 100% |
| V-89 | WARNING | **[OPEN — tetap terbuka]** **[D3]** Integrasi `SUP-002` (38 provinsi) dan `SUP-003` (457 kabupaten): keduanya **belum ada di Silver** (snapshot resmi tanpa tanggal) → aturan integrasi belum dapat ditetapkan | OPEN |
| V-90 | WARNING | **[D3 APPROVED 2026-12-07]** `gold_supply_project_latest` grain proyek = **34.470 baris = 34.470 kombinasi unik** `(perumahan, pengembang, tipe_rumah)`; **33.870 = jumlah *nama* proyek distinct** (436 nama punya 2–7 baris); label kohort wajib `cohort_basis='last_update_year'`; `state_source_row_id` menunjuk event asal | 34.470 / 33.870 |
| V-91 | ERROR | **[D3, audit 2026-11-18]** `event_id` **tidak unik** di `fact_supply_event`: 274.822 distinct untuk 274.825 baris (3 grup dobel / 6 baris) → tabel event Gold **wajib** memakai surrogate key sendiri; `event_id` hanya boleh sebagai atribut/jejak, bukan PK | 3 grup dobel / 6 baris |
| V-92 | WARNING | **[D3-g APPROVED 2026-12-07]** `metric_basis` dan `state_year` **tidak ada** di Silver tabel proyek (`fact_supply_project_latest`, `fact_supply_event`) → keduanya kolom **turunan Gold**; Silver menyimpan `metric_basis` hanya di 5 tabel agregat, dengan nilai `'latest_recorded_state'` → Gold **menormalkan** ke `'latest_recorded_state_not_stock'` | 0 baris Silver; 100% baris Gold |

### 7C. Aturan Revisi Final D1–D4 (V-93 … V-99)  ·  [semua **APPROVED 2026-12-07**]

| V-93 | ERROR | **[D3 APPROVED 2026-12-07]** Kunci tabel event Gold: `supply_event_key` **wajib unik** (274.825 distinct dari 274.825 baris). Bukti kandidat yang **gagal**: `event_id` 274.822, identitas-8 Silver 274.818, fingerprint ternormalisasi Silver 274.823; fingerprint baris penuh **sumber** 274.825 (0 duplikat byte). PK fallout `event_id` → ERROR | 274.825 / 274.825 |
| V-94 | WARNING | **[D3 APPROVED 2026-12-07]** Baris dengan `is_duplicate_event_id=true` **wajib** punya `duplicate_class` ∈ {`source_whitespace_normalization` (4 baris), `event_id_collision_distinct_location` (2 baris)}. **Tidak boleh** ada baris yang dihapus atau digabung tanpa bukti sumber | 6 baris / 3 grup |
| V-95 | WARNING | **[D3 APPROVED 2026-12-07]** Penamaan metrik wajib eksplisit: `project_combo_row_count` = 34.470, `distinct_project_name_count` = 33.870, `multi_row_project_name_count` = 436. Larangan memakai "jumlah proyek unik"/"unique projects" untuk 33.870 (itu jumlah **nama** distinct, bukan grain baris) | 34.470 / 33.870 / 436 |
| V-96 | ERROR | **[D4 APPROVED 2026-12-07]** Flag anomali pertumbuhan **wajib dihitung algoritma**: rekomputasi pertumbuhan dari `fact_price_index` (`base_year=2018`) dengan basis `qoq` = triwulan sebelumnya (Q1 → Q4 tahun sebelumnya), `yoy` = triwulan sama tahun sebelumnya; flag bila `|published − recomputed| ≥ 0,05` poin persen. **Validator wajib mencakup `qoq` DAN `yoy`** | 16 baris terflag |
| V-97 | ERROR | **[D4 APPROVED 2026-12-07]** Semua baris terflag wajib `is_forecasting_eligible=false`, dan **nilai asli wajib dipertahankan** (tanpa rescale/imputasi/penghapusan); indeks asli dan seluruh baris Samarinda tidak boleh dihapus | 16 baris |
| V-98 | ERROR | **[D2 APPROVED 2026-12-07]** `coverage_note` pada `gold_housing_backlog` **wajib memuat kalimat persis**: "21 baris wilayah sumber menghasilkan 36 baris fact dengan kedua kolom NULL, atau 72 sel kosong." Cakupan dihitung dari **jumlah baris**, bukan penjumlahan nilai. Ledger rekonsiliasi (`data/audit/backlog_reconciliation.csv`, **2.224 baris** union before/after) **tidak boleh** diperlakukan sebagai isi tabel Silver (**2.212 baris**) | 1 kalimat per baris |
| V-99 | ERROR | **[D1 APPROVED 2026-12-07]** `dim_wilayah_successor`: baris dengan `join_eligible=false` (2 kandidat + 26 entri Papua `ganti_kode`) **dilarang** dipakai sebagai kunci join wilayah; hanya metadata | 28 baris non-join |

---

## 8. `gold_supply_province_monthly` (V-40 … V-43)

| ID | Severity | Aturan | Nilai terverifikasi |
|---|---|---|---|
| V-40 | ERROR | Grain unik `(province_code, bulan_ym, tipe_rumah)` setelah dedup | 78 grup dobel dibuang |
| V-41 | ERROR | `metric_basis` = `event_sum_not_stock`; `is_stock_snapshot` = false | 100% |
| V-42 | WARNING | `Σ event_*` harus ≈ 3.386.479 (99,89% dari 3.390.013); selisih harus dijelaskan sebagai baris tanpa `regency_code` | 3.386.479 |
| V-43 | ERROR | Tidak boleh menjumlahkan `event_*` lintas bulan | 0 |

---

## 9. `gold_supply_province_latest` (V-44 … V-47)

| ID | Severity | Aturan | Nilai terverifikasi |
|---|---|---|---|
| V-44 | ERROR | Grain unik `(province_code, tipe_rumah)` | **[v3]** Silver 287 baris; jumlah grup dobel Silver v3: **OPEN — perlu verifikasi** |
| V-45 | ERROR | `state_as_of_ym` harus =~ `^\d{4}-\d{2}$` pada 100% baris (Silver korup) | **[v3]** 287/287 |
| V-46 | ERROR | `state_year` harus terisi; Silver `state_as_of` berupa teks `YYYY-MM` (bukan kolom tahun, D-1 **APPROVED**) → `state_year` diturunkan. Nilainya adalah **kohort** pembaruan terakhir, bukan waktu stok (lihat V-88) | **[v3]** 287/287 |
| V-47 | ERROR | `metric_basis` = `latest_recorded_state_not_stock`; label di dashboard wajib menyebut "status terakhir yang tercatat", bukan "stok" | 100% |

---

## 10. `gold_supply_regency_latest` (V-48 … V-51)

| ID | Severity | Aturan | Nilai terverifikasi |
|---|---|---|---|
| V-48 | ERROR | [v2] Grain unik `(regency_code, tipe_rumah, state_year)` | 2.014 baris, unik |
| V-49 | ERROR | [v2] `state_as_of_ym` terisi (teks `YYYY-MM`) dan `state_year` terisi di Silver | 2.014/2.014 |
| V-50 | ERROR | 453 `regency_code` harus ada di `dim_regency` | 0 kode asing |
| V-51 | WARNING | Cakupan kabupaten: 453 dari 514 (88%) harus dinyatakan | 453/514 |

---

## 11. `gold_supply_developer_latest` (V-52 … V-54)

| ID | Severity | Aturan | Nilai terverifikasi |
|---|---|---|---|
| V-52 | ERROR | Grain unik `(pengembang, provinsi, tipe_rumah)` | 6 grup dobel dibuang → 15.090 baris |
| V-53 | ERROR | Tabel tidak punya kode wilayah → join ke `dim_geo` hanya untuk label; `join_eligible` untuk wilayah = false | 100% |
| V-54 | WARNING | 3 nama provinsi tanpa padanan (`DAERAH ISTIMEWA YOGYAKARTA`, `KEPULAUAN BANGKA BELITUNG`, `KEPULAUAN RIAU`) harus dilaporkan | 3 nama |

---

## 12. `gold_geography_exceptions` (V-55 … V-57)

| ID | Severity | Aturan | Nilai terverifikasi |
|---|---|---|---|
| V-55 | ERROR | Setiap `exception_type` harus punya `exception_reason` dan `source_row_key` non-NULL | 100% |
| V-56 | WARNING | Jumlah baris per `exception_type` harus sama dengan angka di `gold_data_contracts.md` §Q | 13 kategori |
| V-57 | ERROR | Tabel ini tidak boleh punya baris yang tidak berasal dari Silver | 0 |

---

## 13. `dim_geo` (V-58 … V-63)

| ID | Severity | Aturan | Nilai terverifikasi |
|---|---|---|---|
| V-58 | ERROR | Kode unik pada `(geography_level, geography_code)` untuk kode non-NULL | 0 duplikat |
| V-59 | ERROR | `is_official_code` true **hanya** bila `geography_code` ada di `dim_geography` dengan `validation_status='verified'` | 553 baris verified |
| V-60 | ERROR | `join_eligible` = false untuk seluruh `geography_level='district'` | 2.682 baris |
| V-61 | ERROR | Tidak boleh ada `district_code` yang bukan NULL | 2.682 NULL |
| V-62 | WARNING | 26 grup nama kab/kota ternormalisasi duplikat harus terdaftar di karantina | 26 grup |
| V-63 | ERROR | `geography_name_key` (normalisasi) harus deterministik dan bisa dihitung ulang | 100% |

---

## 14. `dim_period` (V-64 … V-66)

| ID | Severity | Aturan | Nilai terverifikasi |
|---|---|---|---|
| V-64 | ERROR | Kunci unik `(period_type, period_key)` | 35 triwulan + 78 bulan + 4 tahun (2019, 2023, 2025, 2026) = **117** |
| V-65 | ERROR | `period_index` baru harus dimulai dari 1 **per `period_type`**; `period_index` Silver (mulai 8073) tidak boleh dipakai apa adanya | Silver min 8073 |
| V-66 | ERROR | Tabel fact BPS annual **tidak boleh** punya kolom `period_key` triwulan; wajib `observation_year` + `observation_period_type='annual'` | 3 tabel |

---

## 15. Aturan Metodologis (M-) yang Berlaku Lintas Tabel

| ID | Severity | Aturan |
|---|---|---|
| M-01 | ERROR | Indeks harga tidak boleh ditampilkan sebagai harga (`index_value` ≠ rupiah). Label wajib memuat kata "indeks" |
| M-02 | ERROR | `gold_price_index` dan IHPP BPS tidak boleh berada pada satu sumbu/series. Base year, konstruktor, dan frekuensi wajib tampil berdampingan |
| M-03 | ERROR | Tidak boleh ada rescaling IHPR↔IHPP tanpa metode harmonisasi yang terdokumentasi dan disetujui manusia |
| M-04 | ERROR | Base 2002=100 tidak boleh direkonstruksi. Satu-satunya jejaknya (Samarinda 2022Q3) harus tetap ber-flag |
| M-05 | ERROR | Tabel Tapera tidak boleh diberi label "stok", "persediaan", "belum terjual", atau "unbuilt units". Label yang diizinkan: "rekaman status", "status terakhir yang tercatat" |
| M-06 | ERROR | Tidak boleh membuat snapshot stok historis. Tabel dengan `metric_basis='latest_recorded_state_not_stock'` **tidak boleh** diberi kolom waktu historis |
| M-07 | ERROR | Pencegahan double counting Tapera: `total_units_recorded` dan `event_*` hanya boleh dijumlahkan **dalam satu bulan**. Setiap label agregat multi-bulan wajib memuat kata "jumlah rekaman" |
| M-08 | ERROR | Data tahunan BPS tidak boleh dikonversi menjadi triwulanan, baik maupun di tabel maupun di view dashboard |
| M-09 | ERROR | Tidak boleh mengimputasi wilayah yang hilang. Cakupan harus dinyatakan sebagai pembilang/penyebut per tipe (**514 of 514** untuk kedua tipe, **+ 21 baris wilayah sumber dengan celah nilai** — 15 tanpa nilai + 6 parsial) |
| M-10 | ERROR | `backlog_pct` tidak boleh dijumlahkan dengan `backlog_households_thousand`, dan tidak boleh dijumlahkan dengan unit Tapera |
| M-11 | ERROR | Tidak boleh ada baris Gold dengan `geography_code` NULL yang dipakai di visualisasi geografis |
| M-12 | WARNING | Setiap tabel Gold harus punya metadata `metric_semantics` yang bisa dibaca manusia dalam 1 kalimat |
| M-13 | ERROR | Baris anomali tidak boleh dihapus; harus ditandai dan tetap dihitung |
| M-14 | WARNING | Nama metrik di dashboard wajib berasal dari kamus metrik (tidak boleh ditulis bebas di query) |
| M-15 | ERROR | **[D4 APPROVED 2026-12-07]** 16 baris anomali Samarinda (`qoq` 2022Q3 + `yoy` 2023Q2) boleh ditampilkan sebagai nilai sumber, tetapi **tidak boleh** menjadi input model, peramalan, benchmark, atau deret waktu |
| M-16 | ERROR | **[D2 APPROVED 2026-12-07]** Tabel backlog tidak boleh melaporkan cakupan seolah seluruh 514 wilayah terisi: 21 baris wilayah sumber dengan celah nilai wajib dinyatakan di `coverage_note`, dan NULL tidak boleh disamarkan sebagai 0 |
| M-17 | ERROR | **[D3 APPROVED 2026-12-07]** Kohort `state_year` tidak boleh dipakai sebagai filter waktu supply; penjumlahan event dan state terakhir tidak boleh dilabeli sebagai "stok" |

---

## 16. Ringkasan Ambang yang Terverifikasi

| Metrik | Nilai | Sumber |
|---|---|---|
| Baris Silver total | 18 tabel | `silver_validation_summary.md` |
| Duplikat `event_id` | 3 grup / 6 baris | probe Spark |
| Baris `duplicate_grain_flag=true` | 79 | probe Spark |
| Grup dobel `province_latest` | **[v3]** OPEN — perlu verifikasi (Silver v3: 287 baris) | `silver_schema_freeze.md` |
| Grup dobel `developer_latest` | 6 | probe Spark |
| Grup dobel `province_monthly` | 78 | probe Spark |
| Baris `bulan` korup | [v2] 0 (semua 328.310 baris) | probe Spark |
| Mismatch parsing bulan vs `event_id` | **0** dari 274.825 | probe Spark |
| Sel anomali Samarinda | 16 baris (`qoq` 2022Q3 + `yoy` 2023Q2) | `docs/gold_pre_freeze_audit.md` §4.2 |
| **[v3]** Baris Silver `bps/fact_housing_backlog` | **2.212** = (514 + 39) × 2 tipe × 2 tahun | `silver_schema_freeze.md` |
| **[v3]** Cakupan backlog per tipe | **514 wilayah per tipe** (angka lama 494/509 usang) + 39 baris provinsi per tipe | T11 |
| **[v3]** Baris wilayah sumber dengan celah nilai | **21** (15 tanpa nilai + 6 parsial) | T04 |
| **[v3]** Baris fact Silver dengan nilai NULL | **36** per kolom (18 per tahun, semua `backlog_1`) | T08 |
| **[v3]** Baris backlog tanpa `geography_code` | **36** = 8 struktural (2 wilayah × 2 tipe × 2 tahun) + 28 label terpotong | T12 |
| **[v3]** Baris karantina label terpotong | **28** (Bolaang Mongondow ×4, Ogan Komering Ulu ×3) | T12 |
| **[v3]** Baris Silver dengan jejak sumber tak tertelusur | **0** (2.212/2.212 punya `source_page`/`source_line`/`source_text`) | T14 |
| **[v3]** Regression test remediasi Silver | **17/17 PASS**; checksum raw **33/33**; tabel Silver non-backlog **tidak berubah** (17 dari 18) | `backlog_regression_report.md` |
| Baris `carried_forward` | 417 (index) + 184 (growth) | `silver_validation_summary.md` |
| `Σ total_units_recorded` | 3.390.013 | probe Spark |
| `Σ event_*` type monthly | 3.390.013 | probe Spark |
| `Σ event_*` province monthly | 3.386.479 | probe Spark |
| `Σ` status province latest | 395.434 (11,7% dari rekaman) | probe Spark |
| Grup nama regency duplikat | 26 | probe Spark |
| Baris `dim_district` tanpa kode | 2.682 / 2.682 | probe Spark |
| **[v3]** Baris `fact_supply_project_latest` | **34.470** (33.870 proyek distinct) | `silver_schema_freeze.md` |
| **[v3]** `SUP-002` / `SUP-003` di Silver | **0** (38 provinsi / 457 kabupaten, snapshot tanpa tanggal) — status **OPEN** | `gold_open_decisions.md` B6/B7 |
| Resolve nama backlog → regency | **[v3: usang]** join backlog berbasis nama ke `dim_regency` tidak lagi dipakai (26 grup nama duplikat) → cakupan dinyatakan lewat `coverage_denominator` = 514 per tipe | T11 / `silver_schema_freeze.md` |
| Resolve nama condition → regency | [v2] tidak perlu (level+kode dari `kode_mentah`); 1.145/1.148 punya kode | probe Spark |
| Resolve nama socio → regency | [v2] tidak perlu; 623/623 punya kode, 0 salah level | probe Spark |
| Baris ambigu nama | 18 (socio) + 16 (condition); **[v3]** backlog: 28 `ambiguous_truncated_name` + 8 `unmatched` | probe Spark / T12 |

---

## 17. Urutan Pemeriksaan Build (gate)

**Status gerbang: APPROVED (2026-12-07) — sudah dieksekusi.** Gerbang dijalankan setelah
keputusan tiap fase disetujui manusia (Fase 1: D1; Fase 2: D1+D4; Fase 3: D1+D2; Fase 4: D1+D3);
`data/raw`/`data/silver` tetap utuh. Hasil: validator Gold 132 PASS / 0 WARNING / 0 FAIL.

```
1. G-01..G-05  ( identitas, null, kode karangan, duplikasi dim_geo, fan-out )  → FAIL = STOP
2. V-58..V-66  ( dimensi )                                                    → FAIL = STOP
3. V-01..V-54  ( fact per tabel )                                              → FAIL = STOP
4. G-09..G-19  ( metadata, rekonsiliasi, karantina, metric_basis, kode baru )   → FAIL = STOP
5. M-01..M-17  ( metodologi )                                                  → FAIL = STOP
6. V-67..V-90  ( aturan tambahan 2026-11-18: backlog NULL, dim_wilayah_successor,
6b. V-91..V-99 (kunci surrogate event, duplicate_class, penamaan metrik, algoritma
                 anomali qoq+yoy, kalimat coverage_note, join_eligible D1)    → FAIL = STOP
                 supply/stok, anomali Samarinda )                              → FAIL = STOP
7. Pelaporan WARNING                                                             → lanjut + artefak
```

**Blokir sebelum build:** per fase — Fase 1: D1 (butir P1–P4) + **D1-f** (PK `dim_geo`);
Fase 2: D4; Fase 3: D2; Fase 4: D3. Semuanya **APPROVED** (2026-12-07), termasuk item tambahan
D1-e, D3-f, D3-g. V-78 dan V-84 sudah ditutup; V-89 tetap **OPEN** (SUP-002/SUP-003 belum ada
di Silver — cakupannya di luar Gold v1).
Tinjauan manusia: `docs/gold_human_decision_review.md` (D1–D4 **APPROVED** 2026-12-07).
