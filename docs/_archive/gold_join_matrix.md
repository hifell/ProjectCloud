# Gold Join Matrix

Revisi: **2026-11-18** (tahap *Gold Decision Freeze Preparation*) · Status: **DESIGN ONLY**.

> **Belum ada tabel Gold yang dibuat.** `data/raw` dan `data/silver` **tidak dimodifikasi**
> (Silver v3 = pascaremiasi backlog 2026-11-18; tabel Silver non-backlog tidak berubah).

**Legenda status keputusan:**

| Status | Arti |
|---|---|
| **APPROVED** | bukti memadai **dan** sudah disetujui manusia |
| **PROPOSED** | rekomendasi berbasis bukti, diajukan sebagai usulan — **belum** disetujui manusia |
| **OPEN** | bukti belum cukup |

> **D1 (master wilayah), D2 (bentuk backlog), D3 (grain supply latest), dan D4 (anomali Samarinda)
> berstatus PROPOSED.** Aturan/join yang diturunkan dari keempat keputusan tersebut **tidak boleh
> dieksekusi** sebelum ada persetujuan manusia eksplisit.
> Sumber angka: `data/audit/gold_design/silver_schema_freeze.{json,md}`, `docs/silver_backlog_remediation_report.md`,
> `docs/gold_open_decisions.md`.

Semua kardinalitas di bawah **dihitung**, bukan diasumsikan: Silver Delta dibaca di Spark session
baru dan di-join ke tabel Silver yang relevan untuk mengukur efek fan-out.

---

## 1. Ringkasan Risiko Join

| # | Risiko | Dampak | Mitigasi di Gold |
|---|---|---|---|
| J-1 | `dim_geography` punya `geography_code` NULL pada 2.682 dari 3.235 baris (83%) | Join NULL-vs-NULL menghasilkan fan-out besar dan diam-diam | `join_eligible` boolean; join **hanya** `geography_code IS NOT NULL AND is_official_code` |
| J-2 | `dim_regency` 514 kode → **488 kunci nama ternormalisasi** (26 grup duplikat) | Join berbasis nama ke `dim_regency` menggandakan baris | Join geografi **hanya** berbasis kode; join berbasis nama hanya ke tabel *lookup* yang sudah di-dedup |
| J-3 | ~~`fact_price_growth` punya label area pecahan~~ **[v2: SUDAH DIPERBAIKI]** | Silver v2 menggabungkan 3 fragmen jadi 1 seri kanonik `GABUNGAN 18 KOTA` (baris 4.864 tetap, tanpa duplikasi semantik) | Tidak perlu karantina fragmen; seri agregat tetap non-wilayah (`geography_code IS NULL`) |
| J-4 | ~~`GABUNGAN 18 KOTA` → `geography_code='99'`~~ **[v2: SUDAH DIPERBAIKI]** | Silver v2: `GABUNGAN 18 KOTA` → `geography_code=NULL`, `geography_level='aggregate_group'`; `NASIONAL` → `'99'` | Join hanya pada `geography_code IS NOT NULL` → agregat tidak pernah ikut join geografi |
| J-5 | ~~`geography_level` salah label~~ **[v2: SUDAH DIPERBAIKI]** | Silver v2 menurunkan level + kode dari `kode_mentah`; 0 baris tidak cocok (`geography_level_from_source_key` PASS) | Gold memverifikasi `geography_code ∈ dim_geography`, tidak menebak ulang |
| J-6 | `fact_supply_province_monthly_events` punya **78 grup duplikat** pada `(province_code, bulan, tipe_rumah)` | Fan-out saat join ke `dim_geo` | Dedup pada kunci, sisanya masuk karantina |
| J-7 | **[v3]** `fact_supply_province_latest_state` **287 baris** (angka lama 51 sudah usang); jumlah grup dobel pada kunci Silver v3: **OPEN — perlu verifikasi** | Baris ganda saat join | Dedup pada kunci |
| J-8 | `fact_supply_developer_latest_state` 15.096 baris → 15.090 kombinasi (6 grup dobel) | Baris ganda | Dedup pada kunci |
| J-9 | `fact_supply_event` 3 grup `event_id` duplikat (6 baris; 274.822 distinct dari 274.825 baris) | Baris ganda saat join ke `dim_geo` | `is_duplicate_event_id` + `duplicate_class` (4 baris `source_whitespace_normalization`, 2 baris `event_id_collision_distinct_location`) + surrogate `supply_event_key`; **tidak boleh** dihapus/digabung tanpa bukti (D3, PROPOSED) |
| J-10 | **[v2]** 6 nama `Kab. X NA NA` diperbaiki ke nama sebenarnya (teks mentah di `geography_name_source`, `qc_flag='source_label_repaired'`); 2 label terpotong (`Kab. Bolaang Mongondow`, `Kab. Ogan Komering Ulu`) tidak bisa dipetakan 1-satu | 28 baris karantina tanpa `geography_code` | Karantina `unparseable_source_label` / `ambiguous_truncated_source_name` + daftar `candidate_codes` |
| J-11 | **[v3]** Backlog `backlog_1` vs `backlog_2`: cakupan sumber **identik 514 wilayah per tipe** (angka lama 494 vs 509 sudah usang — itu artefak ekstraksi Silver v2 yang sudah diperbaiki). Selisih yang tersisa adalah **21 baris wilayah sumber dengan celah nilai** (15 tanpa nilai + 6 parsial) | Cakupan salah dibaca 494/509; baris tanpa nilai dianggap hilang | Satu tabel `gold_housing_backlog` + kolom `backlog_type` + `coverage_denominator`/`coverage_note` (D2, **PROPOSED**) |
| J-12 | `dim_period` Silver hanya triwulan BI | BPS tahunan & Tapera bulanan tidak punya kunci periode | `dim_period` unified dengan `period_type` |
| J-13 | 16–24 baris nama cocok ke regency **dan** provinsi | Ambigu tanpa pilih acak | `name_match_method='ambiguous'` + karantina |
| J-14 | `JABODEBEK-BANTEN` = multi-wilayah | Join ke satu wilayah = salah | `join_eligible=false`; tetap tampil sebagai seri non-wilayah |
| J-15 | ~~`fact_socioeconomic` 3 baris national punya `geography_code` NULL~~ **[v2: SUDAH DIPERBAIKI]** | Silver v2: baris national → `geography_code='99'`, `geography_level='national'` (terhubung ke `dim_geography`) | Tidak perlu kota khusus; tetap tandai `is_national_aggregate=true` |
| J-16 | **[v3]** 36 baris backlog tanpa `geography_code` = 9 wilayah: 2 struktural (Pasangkayu, Kepulauan Tanimbar → 8 baris) + 7 dari 2 label PDF terpotong (→ 28 baris) | Memaksa kode = data yang tidak didukung sumber | Semua masuk `gold_geography_exceptions`; `geography_code` tetap NULL, `join_eligible=false` (D1, **PROPOSED**) |
| J-17 | **[v3]** 16 baris pertumbuhan SAMARINDA (8 `qoq` 2022Q3 + 8 `yoy` 2023Q2; masing-masing 4 `building_type` × 2 `vintage`) anomali basis 2002=100 vs indeks 2018=100 | Sel ikut terpotong ke fitur forecasting/deret waktu | `anomaly_flag='anomaly_rebase_2002_2018'` + `is_forecasting_eligible=false`; sel **tetap ada** di tabel (D4, **PROPOSED**). Flag **dihitung algoritma**: rekomputasi pertumbuhan dari `fact_price_index` (`base_year=2018`), basis `qoq` = triwulan sebelumnya (Q1 → Q4 tahun sebelumnya), `yoy` = triwulan sama tahun sebelumnya; flag bila selisih ≥ 0,05 poin persen; validator wajib mencakup `qoq` **dan** `yoy` |

---

## 2. Matriks Join yang Diizinkan

Format: `Tujuan ← Sumber [join] → Dimensi [kondisi] [kardinalitas terukur]`

### 2.1 `gold_price_index`

```
gold_price_index ← bank_indonesia/fact_price_index            (2.680 baris)
  ├─ LEFT JOIN dim_geo  ON geography_code = dim_geo.geography_code
  │     AND dim_geo.is_official_code = true
  │     → 2.304 baris match (17 kota), 376 baris tanpa match
  │     → kardinalitas 1:1 (tidak ada duplikasi kode di dim_geography untuk level regency)
  ├─ LEFT JOIN dim_period ON period = dim_period.period_key
  │     → 2.680 match; dim_period mencakup 2018Q1–2026Q3 (35 triwulan)
  │     → 1:1 (period unik)
  └─ LEFT JOIN dim_property_type ON building_type = dim_property_type.building_type
        → 2.680 match; 1:1 (4 tipe)
```

**Tidak ada join** ke `dim_district` (tidak ada kolom district di fact).

### 2.2 `gold_price_growth`

```
gold_price_growth ← bank_indonesia/fact_price_growth          (4.864 baris)
  ├─ LEFT JOIN dim_geo ON geography_code = dim_geo.geography_code AND is_official_code
  │     → 4.352 match, 512 tanpa match
  ├─ LEFT JOIN dim_period ON period = dim_period.period_key     → 1:1
  └─ DERIVED  anomaly_flag dari data/audit/silver_bi_validation.json
        (16 baris: SAMARINDA × 4 building_type × 2 vintage × (qoq 2022Q3 + yoy 2023Q2))
        → [v3, D4 PROPOSED] anomaly_flag='anomaly_rebase_2002_2018',
          qc_flag='anomaly_rebase_2002_2018', is_forecasting_eligible=false
        → 8 sel DIKECUALIKAN dari fitur forecasting, TETAP ADA di tabel dan tetap
          boleh ditampilkan sebagai nilai sumber (tidak ada rescale/imputasi/hapus)
  └─ DERIVED  is_excluded_aggregate_fragment  [v2: TIDAK PERLU — Silver sudah menggabungkan]
        → Silver v2: 256 baris berada pada satu seri kanonik 'GABUNGAN 18 KOTA';
          label asal ada di area_label_variant / area_label_source
```

### 2.3 `gold_housing_backlog`  ·  [D2 **PROPOSED**] [D1 **PROPOSED**]

```
gold_housing_backlog ← bps/fact_housing_backlog                (2.212 baris, Silver v3)
  ├─ SATU tabel dengan kolom `backlog_type` ('backlog_1' | 'backlog_2')
  │     → grain: (level, kode/nama, backlog_type, observation_year)
  │     → 2.212 = (514 kab/kota + 39 baris provinsi) × 2 tipe × 2 tahun
  │     → cakupan per tipe: backlog_1 = 514 wilayah, backlog_2 = 514 wilayah (identik)
  ├─ LEFT JOIN dim_geo ON geography_code = dim_geo.geography_code AND is_official_code
  │     → 2.176 baris punya geography_code; 36 baris TIDAK (tidak boleh dipaksakan)
  │     → 36 baris tanpa kode = 9 wilayah:
  │         (a) 2 struktural — Pasangkayu, Kepulauan Tanimbar → 8 baris (2 wilayah × 2 tipe × 2 tahun)
  │         (b) 2 label PDF terpotong → 28 baris
  │             (Kab. Bolaang Mongondow ×4 → kandidat 7101/7107/7110/7111;
  │              Kab. Ogan Komering Ulu ×3 → kandidat 1601/1608/1609)
  │     → semua 36 baris TIDAK join-able ke wilayah → routed ke gold_geography_exceptions
  ├─ JOIN ke dim_wilayah_successor — TIDAK ADA (lihat §2.12): tabel suksesor
  │     tidak menghasilkan kode wilayah mana pun
  ├─ (lookup nama ternormalisasi) — DILARANG: 26 grup nama kab/kota ternormalisasi
  │     duplikat di dim_regency → fan-out. Nama TIDAK BOLEH jadi kunci join.
  │     → teks mentah tetap tersedia di geography_name_source; candidate_codes hanya jejak
  ├─ DERIVED  coverage_denominator (514 kab/kota / 39 baris provinsi, per tipe)
  │     → metadata cakupan, BUKAN kunci join
  ├─ DERIVED  coverage_note (cakupan aktual per tipe + 21 baris wilayah sumber dengan celah nilai)
  └─ DERIVED  is_source_value_missing, qc_flag, value_pct_status,
        households_thousand_status (diteruskan apa adanya dari Silver v3)
```

**Anti-fan-out (wajib):** `Kab. Bolaang Mongondow` (4 baris) dan `Kab. Ogan Komering Ulu` (3 baris)
adalah **satu label sumber** yang dapat mewakili **4** resp. **3** wilayah master. Baris-baris ini
**tidak boleh** di-collapse menjadi satu baris wilayah, **tidak boleh** dipetakan ke salah satu
kandidat, dan **tidak boleh** dipakai sebagai kunci join. `candidate_codes` hanya jejak audit.

**Nilai NULL (D2):** 21 baris wilayah sumber dengan celah nilai (15 tanpa nilai + 6 parsial) →
**36 baris fact Silver** dengan `value_pct`/`households_thousand` NULL (18 per tahun, semua
`backlog_1`). Baris NULL **tetap dipertahankan** dan **tidak boleh** diubah menjadi 0.

**DILARANG:** join `backlog_1` ⟂ `backlog_2` pada `geography_code` atau penjumlahan lintas tipe —
kedua tipe kini berada pada **satu tabel** (dibatasi kolom `backlog_type`) dengan definisi berbeda.
Bila tabel pivot dibutuhkan, gunakan `FULL OUTER` + `coverage_note`, bukan `INNER`, dan jangan
mencampur 38 baris provinsi dengan 514 baris kab/kota.

### 2.4 `gold_housing_condition`

```
gold_housing_condition ← bps/fact_housing_condition            (1.148 baris)
  ├─ LEFT JOIN dim_geo ON geography_code = dim_geo.geography_code AND is_official_code
  │     → [v2] 1.145 dari 1.148 baris punya kode resmi (99,7%); 3 sisanya non-geografis
  ├─ (lookup nama ternormalisasi) — TIDAK PERLU lagi:
  │     → [v2] level + kode diturunkan di Silver dari kode_mentah; 0 baris ambigu
  └─ DERIVED  settlement_type untuk 3 baris geography_level='settlement_type' (tahun 2019)
```

**DILARANG:** join 3 baris `settlement_type` ke `dim_geo` mana pun.

### 2.5 `gold_socioeconomic`

```
gold_socioeconomic ← bps/fact_socioeconomic                    (623 baris)
  ├─ LEFT JOIN dim_geo ON geography_code = dim_geo.geography_code AND is_official_code
  │     → [v2] semua 623 baris punya kode resmi (514 regency + 106 province + 3 national)
  ├─ (lookup nama ternormalisasi) — TIDAK PERLU lagi:
  │     → [v2] level + kode diturunkan di Silver dari kode_mentah; 0 baris ambigu
  └─ DERIVED  entity_type dari geography_level Silver (v2: sudah benar, bukan dari hasil lookup)
```

**Peringatan khusus (v1, sudah usang):** Silver v1 menandai 615 baris sebagai
`geography_level='province'`, padahal 509 di antaranya adalah entitas **kabupaten/kota**.
Silver v2 memperbaiki level dari `kode_mentah`; salin apa adanya aman, tapi tetap wajib
memverifikasi `geography_code ∈ dim_geography`.

### 2.6 `gold_supply_project_event`

```
gold_supply_project_event ← bp_tapera/fact_supply_event       (274.825 baris)
  ├─ LEFT JOIN dim_geo ON regency_code = dim_geo.geography_code AND level='regency'
  │     → 454 kode, 0 kode yang tidak ada di dim_regency → 1:1, tanpa fan-out
  │     → 284 baris tanpa regency_code → join_eligible = false
  ├─ LEFT JOIN dim_geo (2) ON province_code = dim_geo.geography_code AND level='province'
  │     → 37 kode; 1 kode dipakai 2 nama provinsi →careful, lihat J-6
  ├─ LEFT JOIN dim_period ON bulan_ym = dim_period.period_key AND period_type='month'
  └─ DERIVED  bulan_ym dari event_id (regexp '\|(\d{4}-\d{2})\|')
        → 274.825/274.825 baris berhasil, 0 gagal
        → bulan kalender Silver cocok 274.825/274.825 setelah koreksi 0-based +1
```

**DILARANG:** join ke `dim_district` memakai nama kecamatan (`dim_district.district_code` NULL 100%).

### 2.7 `gold_supply_province_monthly`

```
gold_supply_province_monthly ← bp_tapera/fact_supply_province_monthly_events (3.238 baris)
  ├─ DEDUP pada (province_code, bulan_ym, tipe_rumah) → 78 grup dobel dibuang
  ├─ LEFT JOIN dim_geo ON province_code = dim_geo.geography_code AND level='province'
  └─ LEFT JOIN dim_period ON bulan_ym = dim_period.period_key AND period_type='month'
```

### 2.8 `gold_supply_province_latest`

```
gold_supply_province_latest ← bp_tapera/fact_supply_province_latest_state (287 baris, Silver v3)
  ├─ DEDUP pada (province_code, tipe_rumah) → jumlah grup dobel Silver v3: OPEN — perlu verifikasi
  ├─ LEFT JOIN dim_geo ON province_code = dim_geo.geography_code
  └─ DERIVED  state_as_of_ym dari parsing Calendar (Silver korup), state_year diturunkan
        → [D3 PROPOSED] metric_basis='latest_recorded_state_not_stock', is_stock_snapshot=false
```

### 2.9 `gold_supply_regency_latest`

```
gold_supply_regency_latest ← bp_tapera/fact_supply_regency_latest_state (2.014 baris) [v2]
  ├─ Kunci (regency_code, tipe_rumah) sudah unik → tanpa dedup
  ├─ LEFT JOIN dim_geo ON regency_code = dim_geo.geography_code AND level='regency'
  │     → 453 kode, 0 fan-out
  └─ DERIVED  state_as_of_ym, state_year
```

### 2.10 `gold_supply_developer_latest`

```
gold_supply_developer_latest ← bp_tapera/fact_supply_developer_latest_state (15.096 baris)
  ├─ DEDUP pada (pengembang, provinsi, tipe_rumah) → 6 grup dobel dibuang → 15.090 baris
  ├─ LEFT JOIN dim_geo ON UPPER(provinsi) = dim_geo.geography_name   ← HANYA label
  │     → 3 nama tidak cocok: 'DAERAH ISTIMEWA YOGYAKARTA', 'KEPULAUAN BANGKA BELITUNG',
  │       'KEPULAUAN RIAU'
  └─ TIDAK ADA join wilayah kode (tabel ini tidak punya province_code)
```

### 2.11 `gold_geography_exceptions`

```
gold_geography_exceptions ← UNION ALL dari 7 fact Silver
  + silver_bi_validation.json (anomali Samarinda)
  + unmatched_geography.csv (jejak mapping asli)
  + [v3, D1/D2 PROPOSED] 36 baris backlog tanpa geography_code
      → exception_category='unmapped_vintage_2026_renamed'   (8 baris struktural: Pasangkayu,
        Kepulauan Tanimbar → 2 wilayah × 2 tipe × 2 tahun)
      → exception_category='unmapped_truncated_source_label'  (28 baris: 2 label PDF terpotong)
```

### 2.12 `dim_wilayah_successor`  ·  [D1 **PROPOSED**] — tabel metadata, bukan tabel fact

```
dim_wilayah_successor ← metadata (tanpa Silver fact) — 3 baris kandidat/metadata + 26 baris D1-e
  ├─ Kolom: nama_baru, nama_lama, kode_lama, jenis_perubahan, confidence,
  │         bukti_sumber, cakupan_tidak_terdefinisi, status_terpetakan,
  │         join_eligible, dampak_join
  ├─ Isi: 'Pasangkayu' ← 'Mamuju Utara' (7605)         join_eligible=false  (kandidat)
  │        'Kepulauan Tanimbar' ← 'Maluku Tenggara Barat' (8101) join_eligible=false (kandidat)
  │        'Toba' ← 'Toba Samosir' (1206)              metadata-murni (dampak join nol)
  │        + 26 entri Papua jenis_perubahan='ganti_kode'  join_eligible=false  (D1-e)
  └─ TIDAK ADA join kode: tabel ini tidak menghasilkan wilayah/kode baru
```

**Aturan join (wajib):**

1. `dim_wilayah_successor` **tidak pernah** menjadi target join yang menghasilkan `geography_code`.
   `kode_lama` adalah **kode lama acuan**, bukan pemetaan. Tidak ada kode wilayah baru yang dibuat,
   dan `dim_regency` (514 kode, master v1 snapshot BPS 2026-04-30) **tidak** diubah.
2. Satu-satunya penggunaan yang diizinkan adalah **lookup berbasis NAMA**: `nama_baru` (= nama
   wilayah pada sumber/PDF) → `nama_lama` → `kode_lama`, **hanya untuk pelacakan/jejak**.
   Join ke tabel ini **hanya** pada `nama_baru`; **dilarang** join pada kode.
3. `nama_baru` harus cocok dengan `geography_name_source` Silver **persis** (tanpa normalisasi
   tambahan). Join ke `dim_regency` pada nama tetap **DILARANG** (26 grup nama duplikat).
4. Baris wilayah hasil lookup tetap: `geography_code=NULL`,
   `geography_status='unmapped_vintage_2026_renamed'`, `is_official_code=false`,
   `join_eligible=false`, dan masuk `gold_geography_exceptions`
   (`exception_category='unmapped_vintage_2026_renamed'`).
5. `cakupan_tidak_terdefinisi=true` pada **seluruh** baris: sumber tidak menyatakan apakah nilai
   pada kode lama mencakup entitas lama, entitas baru, atau keduanya.
5b. **`join_eligible=false` pada 2 kandidat (Pasangkayu, Kepulauan Tanimbar) dan 26 entri Papua
   (`ganti_kode`)** — baris-baris ini **dilarang** dipakai sebagai kunci join wilayah; tabel
   hanya metadata. Perubahan kode **tidak otomatis berarti pemetaan** (D1-e).
5c. `Toba` = metadata perubahan nama saja — tidak pernah muncul di sumber nilai, dampak join nol.
6. Tabel ini tidak boleh dipakai untuk "menyelesaikan" 8 baris backlog tanpa kode — 8 baris itu
   tetap unresolved dan wajib masuk karantina.

> **OPEN — perlu persetujuan manusia (D1, PROPOSED):** (a) nama status
> `unmapped_vintage_2026_renamed` vs `unmapped_post_2026_split`; (b) apakah
> `dim_wilayah_successor` masuk Gold sebagai tabel baru; (c) apakah `dim_regency` di-upgrade
> in-place bila master resmi BPS diperoleh; (d) bukti cakupan kode 7605 & 8101; (e) cakupan 26
> entri Papua (metadata dulu atau rekodifikasi saat Silver dibangun ulang).
> Detail revisi: `docs/gold_human_decision_review.md` §1.

### 2.13 `gold_supply_project_latest`  ·  [D3 **PROPOSED**] — grain proyek

```
gold_supply_project_latest ← bp_tapera/fact_supply_project_latest   (34.470 baris, Silver v3)
  ├─ Grain = PROYEK: (perumahan, pengembang, tipe_rumah, kecamatan)
  │     → 33.870 proyek distinct; `kecamatan` wajib masuk kunci (22 key Silver ambigu)
  ├─ LEFT JOIN dim_geo ON regency_code = dim_geo.geography_code AND level='regency'
  │     → 34 baris tanpa regency_code → join_eligible=false
  ├─ LEFT JOIN dim_geo (2) ON province_code = dim_geo.geography_code AND level='province'
  ├─ JOIN gold_supply_project_event ON project key
  │     → kunci: (perumahan, pengembang, tipe_rumah, kecamatan)
  │     → 1 event terakhir per proyek → 1 baris project_latest (state_source_row_id)
  └─ DERIVED  state_as_of, age_months, is_stale, metric_basis,
        is_stock_snapshot=false
```

**Aturan join (wajib):**

1. `state_year` pada tabel latest-state adalah **kohort** (tahun pembaruan terakhir tiap proyek),
   **bukan** dimensi waktu. Join ke `dim_period` pada `state_year`, dan penyajian `state_year`
   sebagai "kondisi supply tahun X", **DILARANG**.
2. `metric_basis` **wajib diperiksa sebelum agregasi apa pun**:
   - tabel event/bulanan → `metric_basis='event_sum_not_stock'`
   - tabel latest → `metric_basis='latest_recorded_state_not_stock'`
   - `is_stock_snapshot=false` pada 100% baris.
3. Join `gold_supply_project_latest` ⟂ `gold_supply_project_event` lalu menjumlahkan hasilnya
   **DILARANG** sebagai ukuran stok (lihat §3).
4. Integrasi `SUP-002` (38 provinsi) / `SUP-003` (457 kabupaten) **OPEN** — keduanya **belum ada
   di Silver** (snapshot resmi tanpa tanggal), jadi belum ada join yang boleh didesain.

---

## 3. Matriks Join yang DILARANG

| Join | Alasan |
|---|---|
| `gold_price_index` ⟂ `gold_price_growth` | Keduanya punya `area` yang **tidak identik**: index punya `GABUNGAN 18 KOTA` + `NASIONAL`; growth punya `GABUNGAN 16 KOTA` + 3 label pecahan dan **tidak punya** seri nasional. Menggabungkan keduanya pada `area` menghasilkan subset yang tidak sengaja |
| `gold_price_index` ⟂ `gold_socioeconomic` | Keduanya punya `geography_code`; `join_eligible` berbeda. Indeks 17 kota; sosio-ekonomi 514 kab/kota. Tidak ada entitas yang sama |
| `gold_housing_backlog` ⟂ `gold_supply_regency_latest` | Satuan berbeda (ribu **rumah tangga** vs **unit**) dan level berbeda (kab/kota vs kab/kota) — menggabungkan keduanya pada `regency_code` menghasilkan rasio yang tidak bermakna |
| `gold_housing_backlog` ⟂ `gold_housing_condition` | Keduanya kunci `(regency_code, observation_year)` → fan-out 514 × 2. Bila tetap_join, harus `agg` dulu ke satu baris per (wilayah, tahun) |
| `gold_housing_condition` ⟂ `gold_socioeconomic` | Keduanya punya `indicator_code` & `observation_year` yang **tumpang tindih** pada 2025 (condition) vs 2026 (socio) — titik pertemuan hanya pada `observation_year`, bukan pada indikator |
| `gold_supply_*` ⟂ `gold_supply_project_event` | `metric_basis` berbeda (`event_sum_not_stock` vs `latest_recorded_state_not_stock`). Join keduanya mengarang "stok" |
| `gold_supply_project_latest` ⟂ `gold_supply_project_event` (dijumlahkan) | Sama seperti di atas secara eksplisit: penjumlahan state terakhir + event = "stok" yang tidak ada di sumber. `metric_basis` wajib dicek lebih dulu |
| `gold_supply_project_latest` ⟂ `dim_period` pada `state_year` | `state_year` = kohort pembaruan terakhir tiap proyek, bukan waktu stok |
| `gold_supply_*` ⟂ `SUP-002` / `SUP-003` | **OPEN** — keduanya belum masuk Silver (snapshot resmi tanpa tanggal); tidak ada join yang boleh didesain sekarang |
| `gold_housing_backlog` ⟂ `dim_regency` pada nama | 26 grup nama kab/kota ternormalisasi duplikat → fan-out. Backlog berbasis nama: nama **tidak boleh** jadi kunci join |
| `gold_housing_backlog` ⟂ `dim_wilayah_successor` pada kode | Tabel suksesor tidak menghasilkan kode; `kode_lama` bukan pemetaan. Join ke tabel ini hanya berbasis `nama_baru`, untuk pelacakan |
| `gold_housing_backlog` ⟂ `dim_geo` pada `coverage_denominator` | `coverage_denominator` (514/39) adalah metadata cakupan, bukan kunci wilayah |
| `gold_housing_backlog` ⟂ ledger rekonsiliasi | `data/audit/backlog_reconciliation.csv` = **2.224 baris** union before/after (2.170 `TIDAK_BERUBAH` + 36 `TIDAK_BERUBAH_MISSING` + 12 `HILANG` + 6 `BARIS_BARU`) ≠ isi tabel Silver **2.212 baris** = (514 + 39) × 2 tipe × 2 tahun. Kedua angka level berbeda, tidak boleh dicampur |
| `gold_supply_province_monthly` ⟂ `gold_supply_type_monthly` | Keduanya `event_sum_not_stock`; menjumlahkan keduanya menghitung unit dua kali |
| Semua fact ⟂ `dim_district` pada kode | `district_code` NULL 100% (2.682/2.682) |
| Semua fact ⟂ `dim_regency` pada nama | 26 grup nama ternormalisasi duplikat → fan-out |
| `gold_price_index` ⟂ IHPP BPS | Konstruktor, basis (2018=100 vs Maret 2019=100), frekuensi (triwulanan vs tahunan), dan cakupan berbeda |
| `gold_housing_backlog` dengan `period` triwulanan | Sumber backlog tahunan; memaksa triwulan = interpolasi |

---

## 4. Aturan Anti-Fan-Out (wajib diimplementasikan)

1. **Join geografi selalu di LEFT JOIN dengan syarat `is_official_code = true`**, tidak pernah
   `INNER JOIN` tanpa melihat jumlah baris hilang.
2. **Setiap join diverifikasi dengan 3 angka:** baris kiri sebelum, baris kanan sebelum, baris
   sesudah. Jika baris sesudah ≠ baris kiri → fan-out → **build gagal**.
3. **Tabel lookup berbasis nama harus didedup** lebih dulu: `SELECT name_key, MIN(code) ... GROUP BY name_key`
   dengan daftar `name_key` yang punya >1 kode masuk daftar karantina (26 untuk dim_regency).
4. **Agregasi selalu terjadi sebelum join**, bukan sesudah. Kalau butuh satu baris per
   (wilayah, tahun), agregasi dulu.
5. **Semua join ke `dim_geo` menyertakan `geography_level`**, karena kode bisa tumpang tindih antar level
   (mis. `99` national vs kode provinsi).
6. **Kecamatan tidak pernah jadi kunci join**, hanya label.
7. **Tidak ada join tanpa kunci alami yang eksplisit.** Setiap join ditulis di `gold_join_matrix.md`
   dan punya padanan pemeriksaan di `gold_quality_rules.md`.
8. **Baris tanpa `geography_code` tidak boleh dipaksakan ke kode mana pun** — 36 baris backlog
   (8 struktural + 28 label terpotong) hanya boleh masuk `gold_geography_exceptions`.
9. **Nama wilayah tidak boleh jadi kunci join** ke `dim_regency` (26 grup nama duplikat). Satu label
   sumber terpotong yang mewakili 4 atau 3 wilayah master **tidak boleh** di-collapse menjadi satu
   baris dan tidak boleh dipetakan ke salah satu kandidat.
10. **`coverage_denominator` / `coverage_note` bukan kunci join** — keduanya metadata cakupan.
11. **`metric_basis` wajib diperiksa sebelum agregasi apa pun.** `state_year` adalah kohort
    pembaruan terakhir, bukan sumbu waktu; tidak boleh di-join ke `dim_period`.
12. **[v3, D4 PROPOSED]** 16 baris anomali SAMARINDA (`qoq` 2022Q3 + `yoy` 2023Q2) **dikecualikan dari fitur forecasting**
    (`is_forecasting_eligible=false`) tetapi **tetap ada** di tabel dan tetap boleh ditampilkan
    sebagai nilai sumber — tidak boleh dihapus, di-rescale, atau diimputasi.

---

## 5. Bukti Kardinalitas (ringkas)

| Join | Kiri | Kanan | Sesudah | Fan-out? |
|---|---|---|---|---|
| index ⟂ dim_geo (kode) | 2.680 | 553 (verified level regency) | 2.680 | Tidak |
| growth ⟂ dim_geo (kode) | 4.864 | 553 | 4.864 | Tidak |
| backlog ⟂ dim_geo (kode) | 2.212 | 553 | 2.212 | Tidak (36 tanpa kode: 8 struktural + 28 label terpotong) |
| condition ⟂ dim_geo (kode) | 1.148 | 553 | 1.148 | Tidak (3 tanpa kode) |
| socio ⟂ dim_geo (kode) | 623 | 553 | 623 | Tidak (0 tanpa kode) |
| event ⟂ dim_geo (regency) | 274.825 | 514 | 274.825 | Tidak (0 kode asing) |
| regency_latest ⟂ dim_geo | 2.014 | 514 | 2.014 | Tidak |
| province_latest ⟂ dim_geo | 287 | 553 | 287 | Tidak |
| province_monthly ⟂ dim_geo | 3.238 | 553 | 3.238 | Tidak |
| developer_latest ⟂ dim_geo (nama) | 15.096 | 38 | 15.096* | *hanya bila nama ternormalisasi; 3 nama tidak resolve |
| dim_geo ⟂ dim_regency (nama) | 514 | 514 | 514 | **Ya, 26 grup** → butuh dedup |
| project_latest ⟂ dim_geo (regency) | 34.470 | 514 | 34.470 | Tidak (34 baris tanpa `regency_code`) |
| project_latest ⟂ project_event (kunci proyek) | 34.470 | 274.825 | 34.470 | Tidak (1 event terakhir per proyek) |

**Catatan anomali Samarinda (D4 — PROPOSED):** 16 baris `SAMARINDA` (8 `qoq` 2022Q3 + 8 `yoy` 2023Q2;
masing-masing 4 `building_type` ×
2 `vintage`) **tetap berada di dalam** `gold_price_growth` — tidak dihapus, tidak di-rescale, tidak
diimputasi — dengan `anomaly_flag='anomaly_rebase_2002_2018'` dan
`is_forecasting_eligible=false` (dikecualikan dari fitur forecasting). Selisih
`published_growth_pct` vs `recomputed_growth_pct` = 0,082–0,340 poin persen.

---

## 6. Rantai Join yang Direkomendasikan untuk Dashboard Publik

```
gold_price_index (join_eligible = true)
   └─ JOIN dim_geo ON geography_code            → nama wilayah resmi
   └─ JOIN dim_period ON period_key             → label triwulan
   └─ JOIN dim_property_type ON building_type   → label tipe
   └─ LEFT JOIN gold_geography_exceptions        → hanya untuk audit, bukan tampilan
```

```
gold_housing_backlog + gold_housing_condition + gold_socioeconomic
   └─ JOIN dim_geo ON geography_code            → nama wilayah resmi
   └─ JOIN dim_period ON 'observation_year'     → TIDAK: fact annual tidak punya period_key
   └─ [D2 PROPOSED] filter backlog_type          → 2 definisi berbeda, tidak boleh dijumlahkan
   └─ [D2 PROPOSED] tampilkan coverage_note      → 514 cakupan per tipe + 21 baris wilayah
                                                    sumber dengan celah nilai
   └─ [D1 PROPOSED] LEFT JOIN dim_wilayah_successor ON nama_baru = geography_name_source
                                                 → hanya jejak (3 baris); TIDAK memberi kode
```

```
gold_supply_project_latest (grain proyek)              [D3 PROPOSED]
   └─ JOIN dim_geo ON regency_code            → nama wilayah (34 baris tanpa kode)
   └─ JOIN gold_supply_project_event ON kunci proyek → state_as_of / jejak event asal
   └─ JOIN dim_period ON 'state_year'         → TIDAK: state_year = kohort pembaruan terakhir
   └─ TIDAK dijumlahkan dengan event_*         → metric_basis berbeda, bukan "stok"
```

**Penting:** tabel BPS annual **tidak** joins ke `dim_period` versi triwulan. Tabel BPS memakai
`observation_year` + `observation_period_type='annual'`. Menyebutnya "Q1 2025" adalah kesalahan
tidak dapat dibenarkan dan harus di-block oleh quality rule.

**Status rantai:** seluruh rantai di atas masih **PROPOSED** sampai D1–D4 disetujui manusia; tabel
Gold-nya sendiri belum ada.
