# Teks Usulan Keputusan Gold — Decision Freeze (2026-11-18)

> **Dokumen ini berisi TEKS USULAN** (D1–D4) yang diajukan ke manusia pada 2026-11-18.
> Revisi final kontrak (2026-11-18, tahap tinjauan manusia): `docs/gold_human_decision_review.md`.
> Audit pendukung: `docs/gold_pre_freeze_audit.md`.
>
> **Status 2026-12-07: D1, D2, D3, D4 APPROVED** (beserta D1-e, D1-f, D3-f, D3-g). Teks di
> bawah adalah teks usulan yang **kini telah disetujui**; isinya tidak berubah saat persetujuan.
> Catatan keputusan (bukti, opsi, status per butir) di `docs/gold_open_decisions.md` (§0.1 dan §9).
> Sumber angka tunggal: Silver v3 (`data/audit/gold_design/silver_schema_freeze.{json,md}`).

Status tiap keputusan: **APPROVED** (bukti memadai + sudah disetujui manusia) ·
**PROPOSED** (rekomendasi berbasis bukti, diajukan sebagai usulan, **belum** disetujui manusia) ·
**OPEN** (bukti belum cukup).

Sumber kebenaran angka: Silver v3 (`data/audit/gold_design/silver_schema_freeze.{json,md}`),
`docs/silver_backlog_remediation_report.md`, `data/audit/backlog_reconciliation.csv`,
`data/audit/backlog_regression_report.md` (17/17 PASS), `docs/gold_open_decisions.md`.

> Tidak ada tabel Gold yang dibuat. `data/raw` dan `data/silver` tidak boleh diubah.

---

## 1. Angka final backlog (harus konsisten di semua dokumen)

Dua angka yang sebelumnya tercampur: **36** dan **21**. Keduanya benar, tapi mengukur
**level yang berbeda** dan **satuan yang berbeda**.

| Kategori | Angka | Definisi tepat | Cakupan |
|---|---|---|---|
| **Baris wilayah sumber dengan celah nilai** | **21** | baris pada tabel hasil ekstraksi PDF (satu baris = satu wilayah × satu tipe backlog, memuat 4 sel: persen+RT untuk 2025 dan 2026) yang punya ≥1 sel kosong | 21 baris, **semua `backlog_1`, semua level kab/kota**; `backlog_2` = 0, provinsi = 0 |
| — di antaranya: seluruh 4 sel kosong | **15** wilayah | 15 wilayah tanpa nilai sama sekali di kedua tahun | Deiyai, Dogiyai, Gianyar, Intan Jaya, Kolaka Timur, Konawe Utara, Lanny Jaya, Maybrat, Nduga, Paniai, Puncak, Puncak Jaya, Tolikara, Yalimo, Mamberamo Tengah |
| — di antaranya: 2 dari 4 sel kosong | **6** wilayah | nilai ada untuk 1 tahun, kosong untuk tahun lain | Bojonegoro, Kapuas Hulu, Konawe Kepulauan, Malaka, Pegunungan Arfak, Pegunungan Bintang |
| **Sel kosong di sumber** | **72** | 15×4 + 6×2 | status: `missing_source_na` 54, `missing_source_dash` 18 |
| **Baris Silver (fact) dengan nilai hilang** | **36** | baris fact pada grain (wilayah × tahun × tipe) yang punya ≥1 sel NULL | 18 baris untuk 2025 + 18 baris untuk 2026; **semua `backlog_1`** |
| Baris Silver `value_pct` NULL | **36** | | |
| Baris Silver `households_thousand` NULL | **36** | | |
| Wilayah distinct terdampak | **21** | | 15 tanpa nilai + 6 parsial |
| `qc_flag='source_value_missing'` | **36** | | |

**Hubungan 21 → 36:** 1 baris wilayah sumber diekspansi menjadi 2 baris fact Silver
(tahun 2025 dan 2026). 15 baris wilayah tanpa nilai → 30 baris fact (2 tahun) ;
6 baris wilayah parsial → 6 baris fact (hanya 1 tahun yang kosong).
30 + 6 = **36 baris Silver**. Sel kosong: 72 = 36 baris × 2 kolom.

**Angka final yang dipakai di semua dokumen:** "21 baris wilayah sumber dengan celah nilai
(15 tanpa nilai + 6 parsial)" dan "36 baris fact Silver dengan nilai NULL (18 per tahun,
semua `backlog_1`)". Tidak ada lagi "36 baris hilang" tanpa keterangan level.

**Cakupan per tipe:** `backlog_1` = 514 wilayah dan `backlog_2` = 514 wilayah (identik);
39 baris provinsi per tipe (38 provinsi + 1 `Indonesia`). Baris fact Silver = 2.212
= (514 + 39) × 2 tipe × 2 tahun.
**Catatan level (agar tidak tercampur):** pada level **sumber** satu baris provinsi = satu wilayah
per tipe, yaitu 39 baris (38 provinsi + 1 `Indonesia`); pada level **fact Silver** baris dipecah
per tahun, yaitu 78 baris per tipe = 76 `province` + 2 `national`. Kedua angka benar, level berbeda.

---

## 2. D1 — Master wilayah → **APPROVED** (2026-12-07)

- Master wilayah v1 = **514 wilayah** (`dim_regency`, snapshot BPS 2026-04-30) tetap dipakai
  sebagai **master historis**. Master **tidak** diubah, tidak di-upgrade in-place, tidak ada
  kode wilayah baru, tidak ada konversi ke kode Kemendagri (tidak ada master Kemendagri di
  `data/raw`).
- **Konsep `dim_wilayah_successor` tetap hidup** sebagai tabel metadata, bukan tabel join.
  Kolom wajib: `nama_baru`, `nama_lama`, `kode_lama`, `jenis_perubahan`, `confidence`,
  `join_eligible`, `bukti_sumber`, `dampak_join`.
- **Pasangkayu** (kandidat dari 7605) dan **Kepulauan Tanimbar** (kandidat dari 8101):
  `jenis_perubahan='ganti_nama_gabungan_tanpa_kode_terpisah'`, `confidence='rendah —
  cakupan kode tidak terbukti'`, **`join_eligible=false`**. Bukti: BPS sendiri memberi label
  gabungan (`7605 = "Mamuju Utara / Pasangkayu"`, `8101 = "Maluku Tenggara Barat / Kepulauan
  Tanimbar"`); tidak ada kode terpisah di blok 76/81; blok 62 (Kalimantan Tengah) tidak memuat
  Pasangkayu; Tapera SUP-001 menaruh `KAB PASANGKAYU` di `SULAWESI BARAT`. Klaim lama
  "Pasangkayu = Kalimantan Tengah" **dibatalkan** (`docs/gold_open_decisions.md` §1.0).
- **Toba** (dari 1206): `jenis_perubahan='ganti_nama_metadata_saja'`, `confidence='tinggi'`,
  `join_eligible` tidak berlaku — PDF sumber memakai `Kab. Toba Samosir`/`Kab. Samosir` yang
  keduanya sudah terpetakan; label Toba tidak pernah muncul di sumber nilai → dampak join nol.
- **D1-e (baru)**: 26 entri Papua yang kodenya berubah antar-vintage (payload BPS 2026-11-05
  vs master v1) dicatat `jenis_perubahan='ganti_kode'`, `confidence='sedang'`,
  **`join_eligible=false`**. Tabel lengkap 26 baris di `docs/gold_human_decision_review.md` §1.3.
  **Perubahan kode tidak otomatis berarti pemetaan.** Dampak saat ini nol (Silver konsisten
  master v1; kode baru tidak punya baris data); risiko ke depan bila Silver dibangun ulang dari
  payload terbaru tanpa penyelarasan master.
- 3 perubahan label pemendekan (`3101`, `6302`, `7371`) dicatat
  `jenis_perubahan='label_pemendekan'` — tanpa celah data.
- Wilayah yang belum dapat dipetakan tetap **unresolved**: `geography_code` NULL,
  `geography_status='unmapped_vintage_2026_renamed'`, `is_official_code=false`,
  `join_eligible=false`, masuk `gold_geography_exceptions`.
- Dampak backlog: **8 baris** `gold_housing_backlog` tanpa kode (2 wilayah × 2 tipe × 2 tahun);
  28 baris lain tanpa kode berasal dari 2 label PDF terpotong
  (`exception_category='unmapped_truncated_source_label'`).
- Yang masih perlu persetujuan: (a) bukti cakupan kode 7605 & 8101; (b) cakupan 26 entri Papua
  (metadata dulu atau rekodifikasi saat Silver dibangun ulang); (c) status
  `unmapped_vintage_2026_renamed` vs `unmapped_post_2026_split`; (d) apakah
  `dim_wilayah_successor` masuk Gold sebagai tabel baru; (e) apakah `dim_regency` di-upgrade
  in-place bila master resmi BPS diperoleh.

---

## 3. D2 — Backlog → **APPROVED** (2026-12-07)

- **Satu tabel fakta** `gold_housing_backlog` dengan kolom `backlog_type`
  (`backlog_1` | `backlog_2`). Grain: (level, kode/nama, `backlog_type`, `observation_year`).
- Kolom cakupan wajib: `coverage_denominator` (514 kab/kota, 39 baris provinsi per tipe) dan
  `coverage_note`. **Cakupan dihitung dari jumlah baris**, bukan penjumlahan nilai.
  `coverage_note` **wajib memuat kalimat ini persis**:
  > "21 baris wilayah sumber menghasilkan 36 baris fact dengan kedua kolom NULL, atau 72 sel kosong."
- **NULL tidak pernah dianggap 0.** Baris tanpa nilai sumber tetap NULL dengan
  `is_source_value_missing=true`, `qc_flag='source_value_missing'`, dan status per kolom:
  `value_pct_status` / `households_thousand_status` ∈ {`value`, `missing_source_na`,
  `missing_source_dash`, `missing_source_ellipsis`, `missing_source_empty`,
  `approx_zero_source`}.
- **Agregasi tidak menghitung NULL sebagai nol** — fungsi agregat wajib memfilter status
  missing; setiap KPI menampilkan jumlah sel kosong yang dikecualikan.
- **Level tidak boleh tercampur**: kab/kota, provinsi, dan nasional tidak digabung dalam satu
  baris.
- **Ledger rekonsiliasi ≠ isi tabel Silver.** `data/audit/backlog_reconciliation.csv` =
  **2.224 baris** union before/after (2.170 `TIDAK_BERUBAH` + 36 `TIDAK_BERUBAH_MISSING` +
  12 `HILANG` + 6 `BARIS_BARU`); Silver `fact_housing_backlog` = **2.212 baris**
  = (514 + 39) × 2 tipe × 2 tahun.
- Angka acuan: 2.212 baris fact; 36 baris NULL (18 per tahun, semua `backlog_1`) — **kedua kolom
  NULL pada semua 36 baris** (0 baris satu kolom) → 72 sel; 21 baris wilayah sumber dengan celah
  nilai (15 tanpa nilai + 6 parsial); 28 baris karantina label terpotong; 36 baris tanpa
  `geography_code`.
- Yang masih perlu persetujuan: (a) apakah 21 baris wilayah dengan celah nilai ikut dibawa
  sebagai baris NULL (usulan: ya, dengan status eksplisit) atau cukup disebut di `coverage_note`;
  (b) nama kolom `is_source_value_missing` vs `value_is_missing`.
- **Status APPROVED (2026-12-07)** — verifikasi kontrak dan angka 21/36/72 (audit 2026-11-18)
  bersiap; kenaikan ke APPROVED hanya oleh manusia.

---

## 4. D3 — Supply Tapera → **APPROVED** (2026-12-07)

- **Grain per proyek untuk SUP-001**: `gold_supply_project_event` (event) dan
  `gold_supply_project_latest` (proyek; Silver `fact_supply_project_latest`, 34.470 baris =
  34.470 kombinasi unik `(perumahan, pengembang, tipe_rumah)`; **33.870 = jumlah *nama* proyek
  distinct**, dan 436 nama punya 2–7 baris).
- **Penamaan metrik wajib eksplisit**: `project_combo_row_count` = 34.470,
  `distinct_project_name_count` = 33.870, `multi_row_project_name_count` = 436. **33.870 tidak
  boleh** disebut "jumlah proyek unik"/"unique projects" di dokumen, KPI, atau dashboard.
- **`event_id` tidak boleh jadi PK.** Silver `fact_supply_event`: 274.822 distinct untuk
  274.825 baris → 3 grup dobel / 6 baris. Bukti (audit 2026-11-18):
  - `event_id` (hash 13 field tanpa kolom lokasi): 274.822 distinct → **GAGAL**;
  - identitas-8 Silver (lokasi + proyek + bulan): 274.818 distinct → **GAGAL** (7 grup / 14 baris);
  - fingerprint ternormalisasi Silver (8 identitas + 10 nilai): 274.823 distinct → **GAGAL**
    (2 grup / 4 baris);
  - fingerprint baris penuh sumber CSV (18 kolom apa adanya): 274.825 distinct → **UNIK di
    sumber**, tetapi tidak direkonstruksi dari Silver (Silver mem-trim spasi).
  Silver setara dengan sumber: 274.825 baris, selisih hanya 2.108 baris `asosiasi` kosong
  (CSV) → NULL (Silver).
- **Isi 3 grup dobel** — `duplicate_class`: 4 baris
  `source_whitespace_normalization` (`VILLA TAMARA` 2022-02 dan `HERLITA RESIDENCE` 2024-05:
  sumber memuat nama dengan dan tanpa spasi akhir) dan 2 baris
  `event_id_collision_distinct_location` (`Perumahan Griya Nagita` 2025-09: `KAB BATANG` 3325 vs
  `KAB PEKALONGAN` 3326 — dua rekaman berbeda yang sah). **Tidak ada baris yang dihapus atau
  digabung tanpa bukti.**
- **Kolom turunan Gold (disetujui)**: `record_fingerprint` = sha256 18 kolom sumber apa adanya
  (274.825 distinct, stabil antar refresh); `supply_event_key` = surrogate PK (baris non-kolisi
  = `record_fingerprint`; 4 baris whitespace-kolisi diberi suffix `#2` pada kemunculan kedua);
  `is_duplicate_event_id` (6 baris) + `duplicate_class`.
- **D3-f**: membedakan 4 baris whitespace-kolisi butuh ordinal baris sumber; Silver tidak
  menyimpannya → **butuh persetujuan manusia** apakah Gold boleh membaca ulang file sumber
  yang checksum-nya terverifikasi saat build. Bila ditolak, alternatifnya
  `supply_event_key` = sha256(`event_id` + ordinal dengan urutan stabil Silver) **dengan
  keterbatasan stabilitas antar-refresh didokumentasikan**.
- **Latest recorded state bukan stok aktual**: tabel latest-state wajib
  `metric_basis='latest_recorded_state_not_stock'`, `is_stock_snapshot=false`,
  `state_year` = `year(state_as_of)` (kohort pembaruan terakhir, **bukan** waktu stok).
  `metric_basis` dan `state_year` **tidak ada** di Silver tabel proyek → diturunkan di Gold
  dengan aturan ini. Silver hanya menyimpan `metric_basis` di 5 tabel agregat dengan literal
  `'latest_recorded_state'` → **D3-g**: kosakata final Gold (normalisasi vs pertahankan literal
  Silver) perlu diputuskan manusia.
- **Seluruh event tidak boleh dijumlahkan sebagai stok**: tabel bulanan wajib
  `metric_basis='event_sum_not_stock'`; `Σ event_*` = 3.390.013 adalah jumlah rekaman
  administratif, bukan unit. Tidak boleh muncul sebagai KPI stok.
- **SUP-002 (38 provinsi) & SUP-003 (457 kabupaten)** dievaluasi **terpisah** sebelum
  integrasi — status **OPEN** (belum masuk Silver, snapshot resmi tanpa tanggal).
- Rujukan angka: `fact_supply_event` 274.825 baris; `fact_supply_province_latest_state` 287;
  `fact_supply_regency_latest_state` 2.014; `fact_supply_developer_latest_state` 15.096;
  `fact_supply_province_monthly_events` 3.238; `fact_supply_type_monthly_events` 147.

---

## 5. D4 — Samarinda 2022Q3 → **APPROVED** (2026-12-07)

- **Nilai asli dipertahankan** — tidak ada rescale, tidak ada imputasi, tidak ada penghapusan,
  tidak ada penghapusan indeks asli maupun seluruh baris Samarinda.
- **Cakupan anomali = 16 baris**: 8 `qoq` pada `2022Q3` + 8 `yoy` pada `2023Q2` (masing-masing
  4 `building_type` × 2 `vintage`), area `SAMARINDA`.
- **Flag ditentukan algoritma, bukan daftar hardcode**:
  1. ambil `fact_price_index` (`base_year=2018`) dan `fact_price_growth` untuk area `SAMARINDA`;
  2. hitung ulang pertumbuhan dari indeks — `qoq` → basis triwulan sebelumnya (Q1 memakai Q4
     tahun sebelumnya), `yoy` → basis triwulan sama tahun sebelumnya;
  3. `Δ = published_growth_pct − recomputed_growth_pct`;
  4. **flag bila `|Δ| ≥ 0,05` poin persen** → `anomaly_flag='anomaly_rebase_2002_2018'`,
     `qc_flag='anomaly_rebase_2002_2018'`, `is_forecasting_eligible=false`.
  Dengan ambang ini tepat 16 baris terflag (Δ = 0,0823–0,3481 pp) dan tidak ada baris lain.
- **Validator wajib mencakup `qoq` dan `yoy`.** Validasi Silver 2026-11-17 hanya membandingkan
  pasangan `qoq` (2.432 pasangan) → 8 outlier; pasangan `yoy` menambah 8 outlier lagi.
- **16 baris dikecualikan dari fitur forecasting** (tidak boleh jadi input model/deret waktu);
  sel tetap ada di tabel Gold dan tetap bisa ditampilkan sebagai nilai sumber.
- Akar masalah: BI memublikasikan pertumbuhan Samarinda yang menyentuh triwulan pra-rebase
  **2022Q2** masih berbasis 2002=100 sementara indeksnya 2018=100
  (`data/raw/bank_indonesia/bi_shpr_metadata_2022.pdf` §5.4) → dua kelompok baris terflag
  (`qoq` 2022Q3 dan `yoy` 2023Q2), keduanya basis 2022Q2.
- Yang masih perlu persetujuan: nama flag `anomaly_rebase_2002_2018`; apakah pengecualian
  forecasting cukup di flag atau perlu tabel/kolom terpisah.

---

## 6. Status keputusan lain (untuk label seragam di semua dokumen)

| ID | Keputusan | Status | Catatan |
|---|---|---|---|
| D-1 | Kolom `bulan`/`state_as_of` korup | **APPROVED** | Silver v2 menyimpan teks `YYYY-MM`; event_id cocok 274.825/274.825 |
| D-2 | 3 label pecahan BI | **APPROVED** | digabung jadi 1 seri `GABUNGAN 18 KOTA`; label asal di `area_label_variant` |
| D-3 | Kode kecamatan | **OPEN** | `district_code` NULL 100%; tanpa kode resmi BPS tidak boleh dipakai |
| D-4 | `GABUNGAN 18 KOTA` → kode `'99'` | **APPROVED** | Silver v2: `geography_code=NULL`, `aggregate_group=true` |
| D-5 | `NASIONAL` → `'99'` | **APPROVED** | Silver v2 sudah menempelkan `'99'` |
| D-6 | Cakupan backlog (satu tabel vs dua) | **APPROVED** (2026-12-07) | satu tabel + `backlog_type` + kolom cakupan (lihat D2) |
| D-7 | 28 kab/kota tanpa backlog (label terpotong) | **APPROVED** (2026-12-07) | tetap karantina, bukan dipaksakan; publikasikan 514/514 dengan `coverage_denominator=514` |
| D-8 | Label `Kab. X NA NA` | **APPROVED** | diperbaiki di Silver v3 (nilai & nama); 0 baris tersisa |
| D-9 | Normalisasi nama Silver | **APPROVED** untuk tabel BPS | kode & level dari `kode_mentah`; backlog berbasis nama |
| D-10 | BPS IHPP | **APPROVED** (2026-11-17) | tidak masuk Silver/Gold v1, didokumentasikan sebagai limitasi |
| D-11 | `carried_forward` BI | **APPROVED** (2026-12-07) | pertahankan nilai + `qc_flag` (184 baris `carried_forward`), jangan di-exclude/imputasi |
| D-12 | Definisi "kabupaten/kota" | **APPROVED** (2026-12-07) | pakai `dim_regency` (514 kode terverifikasi) |
| D-13 | Garis waktu dashboard | **APPROVED** (2026-12-07) | `vintage` sebagai filter eksplisit |
| D-14 | Cakupan `gold_supply_project_event` | **PROPOSED** (tetap) | tabel event penuh + tabel bulanan untuk dashboard; tabel event di luar target Gold v1 — `gold_supply_project_latest` (34.470 baris) yang dipakai |
| D-15 | `dim_wilayah_successor` (tabel baru) | **APPROVED** (2026-12-07) | metadata; lihat D1/D2 |
| D1-e | 26 entri Papua ganti kode | **APPROVED** (2026-12-07) | metadata, `join_eligible=false`; sudah masuk `dim_wilayah_successor` (32 baris) |
| D3-f | Ordinal baris sumber untuk surrogate key | **APPROVED** (2026-12-07) | **tidak** baca ulang raw; pakai `record_fingerprint` + suffix `#2` pada 4 baris whitespace-kolisi |
| D3-g | Kosakata `metric_basis` final | **APPROVED** (2026-12-07) | normalisasi Gold → `latest_recorded_state_not_stock` |

## 7. Yang tetap tidak boleh

1. Membuat tabel Gold sebelum keputusan D1–D4 disetujui manusia.
2. Mengubah `data/raw` atau `data/silver` (termasuk `dim_regency`).
3. Membuat kode wilayah baru / memetakan Pasangkayu→7605 / Kepulauan Tanimbar→8101.
4. Mengubah missing menjadi 0, menghapus nilai sumber, atau memaksa baris ke kode yang tidak pasti.
5. Menyatakan "stok" dari Tapera, atau menjumlahkan event sebagai stok.
6. Menghapus 16 baris anomali Samarinda, atau membiarkannya jadi input forecasting.
7. Menghapus atau menggabungkan 6 baris `event_id` dobel tanpa bukti sumber.
8. Memetakan Pasangkayu→7605 atau Kepulauan Tanimbar→8101 sebagai kunci join
   (`join_eligible=false`), atau memetakan 26 entri Papua ganti kode secara otomatis.
9. Membaca ulang `data/raw` saat build Gold tanpa keputusan manusia atas D3-f.
