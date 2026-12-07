# Tinjauan Keputusan Manusia — Revisi Final Kontrak Gold D1–D4 (2026-11-18)

> **Status seluruh keputusan: APPROVED (2026-12-07).** Dokumen ini menyiapkan revisi final
> D1–D4 berdasarkan `docs/gold_pre_freeze_audit.md`. Persetujuan manusia diberikan pada
> 2026-12-07 setelah seluruh butir P1–P16 diverifikasi terhadap artefak repo.
>
> Batasan yang dipatuhi saat revisi ini: `data/raw` dan `data/silver` tidak diubah; tidak ada
> mapping wilayah maupun primary key yang dibuat tanpa bukti.
>
> Bukti audit: `docs/gold_pre_freeze_audit.md` (verdict D1 WARNING, D2 PASS, D3 WARNING,
> D4 ERROR cakupan sel), `data/audit/gold_pre_freeze_audit/audit_evidence.json`,
> `data/audit/gold_pre_freeze_audit/bi_growth_recomputed.csv`.

---

## 0. Ringkasan status

| ID | Keputusan | Status sebelum | Status sekarang | Syarat becoming APPROVED |
|---|---|---|---|---|
| D1 | Master wilayah & tabel suksesor | PROPOSED | **APPROVED** (2026-12-07) | cakupan mapping selesai: 2 kandidat + D1-e 26 entri Papua + metadata Toba |
| D1-f | Primary key `dim_geo` (2.682 baris tanpa kode) | PROPOSED | **APPROVED** (2026-12-07) | kunci sah dipilih: surrogate per-`key_basis` (nama mentah + parent) |
| D2 | Kontrak backlog | PROPOSED | **APPROVED** (2026-12-07) | teks kontrak & angka 21/36/72 terverifikasi |
| D3 | Semantik & kunci supply Tapera | PROPOSED | **APPROVED** (2026-12-07) | aturan kunci disepakati + kosakata `metric_basis` + aturan `state_year` |
| D4 | Anomali pertumbuhan BI Samarinda | PROPOSED | **APPROVED** (2026-12-07) | aturan deteksi + validator qoq/yoy dibakukan dan diuji |
| SUP-002 | Snapshot provinsi (38) | OPEN | **OPEN** | bukti sumber + tanggal snapshot |
| SUP-003 | Snapshot kabupaten (457) | OPEN | **OPEN** | bukti sumber + tanggal snapshot |

Item yang ditutup bersama persetujuan ini: **D1-e** (26 entri Papua ganti kode, `join_eligible=false`),
**D3-f** (ordinal baris sumber — lihat §3.3 butir 3), **D3-g** (kosakata `metric_basis`).

Verifikasi pasca-persetujuan: validator Gold `scripts/validate_gold.py` → **132 PASS / 0 WARNING /
0 FAIL**; `scripts/gold_contract_consistency_check.py` → 23/23 PASS.

---

## 1. D1 — Master wilayah & `dim_wilayah_successor` (APPROVED 2026-12-07)

### 1.1 Usulan final

1. **Master wilayah v1 tetap master historis** (`dim_regency`, 514 wilayah, snapshot BPS
   2026-04-30). Master **tidak** diubah, tidak di-upgrade in-place, tidak ditambah kode baru.
2. **Konsep `dim_wilayah_successor` tetap hidup**, diperluas skema dan dibatasi per-baris.
   Kolom wajib: `nama_baru`, `nama_lama`, `kode_lama`, `jenis_perubahan`, `confidence`,
   `join_eligible`, `bukti_sumber`, `dampak_join`.
3. **Dua baris menjadi kandidat saja** dengan `join_eligible=false`. Kode **tidak boleh**
   dipakai sebagai kunci join sebelum cakupan kode terbukti.
4. **Toba jadi metadata perubahan nama saja** — `join_eligible` tidak berlaku (tidak pernah
   muncul di sumber nilai).
5. **D1-e**: 26 entri Papua yang kodenya berubah antar-vintage dicatat sebagai
   `jenis_perubahan='ganti_kode'`, `join_eligible=false`. **Perubahan kode tidak otomatis
   berarti pemetaan.**
6. Tidak ada kode wilayah baru; tidak ada konversi ke kode Kemendagri (tidak ada master
   Kemendagri di `data/raw`).

### 1.2 Bukti per baris

| Entri | Bukti | `jenis_perubahan` | `confidence` | `join_eligible` | Dampak join |
|---|---|---|---|---|---|
| Pasangkayu ← Mamuju Utara (7605) | BPS sendiri memberi label gabungan `7605 = "Mamuju Utara / Pasangkayu"`; blok 76 memuat `Mamuju`, `Mamuju Utara / Pasangkayu`, `Mamuju Tengah`; blok 62 (Kalimantan Tengah) tidak memuat Pasangkayu; Tapera SUP-001 menaruh `KAB PASANGKAYU` di `SULAWESI BARAT` | `ganti_nama_gabungan_tanpa_kode_terpisah` | **rendah — cakupan kode tidak terbukti** | **false** | tidak boleh dipakai sebagai kunci join; baris terkait tetap `geography_status='unmapped_vintage_2026_renamed'` |
| Kepulauan Tanimbar ← Maluku Tenggara Barat (8101) | BPS label gabungan `8101 = "Maluku Tenggara Barat / Kepulauan Tanimbar"`; tidak ada kode terpisah di blok 81 | `ganti_nama_gabungan_tanpa_kode_terpisah` | **rendah — cakupan kode tidak terbukti** | **false** | idem |
| Toba ← Toba Samosir (1206) | PDF sumber memakai `Kab. Toba Samosir` dan `Kab. Samosir`; keduanya sudah terpetakan di master v1; label Toba **tidak pernah muncul** di sumber nilai | `ganti_nama_metadata_saja` | tinggi (terbukti) | **n/a (metadata)** | nol — tidak memengaruhi join mana pun |

### 1.3 D1-e — 26 entri Papua ganti kode

Sumber: payload BPS 2026-11-05 (`pengeluaran_per_kapita_disesuaikan_metode_baru.json`, 540 kode
kabupaten) vs master v1 (514 kode). Nama identik, kode berbeda.

| Nama | Kode payload 2026-11-05 | Kode master v1 |
|---|---|---|
| Sorong | 9107 | 9202 |
| Sorong Selatan | 9106 | 9203 |
| Kota Sorong | 9171 | 9271 |
| Raja Ampat | 9108 | 9201 |
| Tambrauw | 9109 | 9205 |
| Maybrat | 9110 | 9204 |
| Merauke | 9401 | 9501 |
| Jayawijaya | 9402 | 9702 |
| Nabire | 9404 | 9604 |
| Paniai | 9410 | 9605 |
| Puncak Jaya | 9411 | 9608 |
| Mimika | 9412 | 9601 |
| Boven Digoel | 9413 | 9502 |
| Mappi | 9414 | 9503 |
| Asmat | 9415 | 9504 |
| Yahukimo | 9416 | 9707 |
| Pegunungan Bintang | 9417 | 9708 |
| Tolikara | 9418 | 9704 |
| Nduga | 9429 | 9701 |
| Lanny Jaya | 9430 | 9703 |
| Mamberamo Tengah | 9431 | 9705 |
| Yalimo | 9432 | 9706 |
| Puncak | 9433 | 9607 |
| Dogiyai | 9434 | 9602 |
| Intan Jaya | 9435 | 9606 |
| Deiyai | 9436 | 9603 |

Sifat perubahan: `jenis_perubahan='ganti_kode'`, `confidence='sedang'` (nama identik, kode
berbeda, tidak ada dokumen resmi yang menyatakan pemetaan), `join_eligible=false`.
Dampak join saat ini **nol** — Silver konsisten memakai kode master v1, dan kode baru tidak
punya baris data. Risiko ke depan: build Silver berikutnya dari payload terbaru tanpa
penyelarasan master akan bentrok kode pada 26 entri itu.

Tiga perubahan label pemendekan (`3101` Kepulauan Seribu → `Kep. Seribu`, `6302` Kota Baru →
`Kotabaru`, `7371` Kota Makassar → `Kota Makasar`) dicatat sebagai
`jenis_perubahan='label_pemendekan'`, `join_eligible` tidak relevan, tanpa celah data.

### 1.4 Konsekuensi jika disetujui

- `gold_geography_exceptions` memuat 8 baris backlog tanpa kode wilayah (2 wilayah × 2 tipe ×
  2 tahun) dengan `join_eligible=false`; tabel suksesor **tidak** menutup celah ini.
- 28 baris label terpotong (Bolaang Mongondow ×4, Ogan Komering Ulu ×3) tetap karantina dengan
  `exception_category='unmapped_truncated_source_label'`.
- Tabel suksesor jadi tabel **metadata 29+ baris**, bukan tabel join.

### 1.5 Yang masih OPEN di D1

- Bukti cakupan kode untuk 7605 dan 8101 (dokumen resmi BPS / Kemenkeu).
- Cakupan 26 entri Papua: metadata saja, atau dipetakan saat Silver dibangun ulang.
- Status `unmapped_vintage_2026_renamed` vs `unmapped_post_2026_split`.
- Apakah `dim_wilayah_successor` masuk Gold sebagai tabel baru.

---

## 2. D2 — Kontrak backlog (APPROVED 2026-12-07)

### 2.1 Usulan final (teks kontrak)

1. **Satu tabel fakta** `gold_housing_backlog` dengan kolom `backlog_type`
   (`backlog_1` | `backlog_2`). Grain: (level, kode/nama, `backlog_type`, `observation_year`).
   Tidak ada tabel terpisah per tipe.
2. **NULL tidak pernah dianggap 0.** Baris tanpa nilai sumber tetap NULL dengan
   `is_source_value_missing=true` dan `qc_flag='source_value_missing'`.
3. **Status hilang disimpan per kolom**: `value_pct_status` dan `households_thousand_status`
   ∈ {`value`, `missing_source_na`, `missing_source_dash`, `missing_source_ellipsis`,
   `missing_source_empty`, `approx_zero_source`}. Level kab/kota, provinsi, dan nasional tidak
   boleh tercampur dalam satu baris.
4. **Cakupan dihitung dari jumlah baris**, bukan dari penjumlahan nilai: `coverage_denominator`
   = 514 kab/kota per tipe, 39 baris provinsi per tipe (38 provinsi + 1 `Indonesia`).
   `coverage_note` **wajib** memuat kalimat berikut persis:
   > "21 baris wilayah sumber menghasilkan 36 baris fact dengan kedua kolom NULL, atau 72 sel kosong."
5. **Agregasi tidak menghitung NULL sebagai nol**: fungsi agregat wajib `nullif`/filter status,
   dan setiap KPI menampilkan jumlah sel kosong yang dikecualikan.
6. **Dua level ledger harus dibedakan** dan tidak boleh dicampur:
   - `data/audit/backlog_reconciliation.csv` = **2.224 baris** = union before/after
     (2.170 `TIDAK_BERUBAH` + 36 `TIDAK_BERUBAH_MISSING` + 12 `HILANG` + 6 `BARIS_BARU`);
   - Silver `fact_housing_backlog` = **2.212 baris** = (514 + 39) × 2 tipe × 2 tahun.
   Angka 2.224 adalah ledger rekonsiliasi; angka 2.212 adalah isi tabel Silver.

### 2.2 Angka acuan (terbukti independen di audit 2026-11-18)

21 baris wilayah sumber (15 tanpa nilai + 6 parsial) → 36 baris fact Silver NULL (18 per tahun,
semua `backlog_1`) → 72 sel kosong. Semua 36 baris punya **kedua** kolom NULL (0 baris satu kolom
NULL), jadi 72 berasal dari data, bukan dari perkalian 36 × 2.

### 2.3 Konsekuensi jika disetujui

Tidak ada perubahan data. Yang dikunci: bentuk tabel, kosakata status, kalimat `coverage_note`,
dan pemisahan ledger 2.224 vs tabel 2.212.

### 2.4 Yang masih OPEN di D2

- Apakah 21 baris wilayah dengan celah nilai dibawa sebagai baris NULL (usulan: ya, dengan
  status eksplisit) atau cukup disebut di `coverage_note`.
- Nama kolom `is_source_value_missing` vs `value_is_missing`.

---

## 3. D3 — Semantik & kunci supply Tapera (APPROVED 2026-12-07)

### 3.1 Bukti kunci (independen, 2026-11-18)

| Kandidat key | Definisi | Distinct | Lolos? |
|---|---|---|---|
| K1 `event_id` (Silver) | hash 13 field: nama proyek, pengembang, tipe, bulan, 10 nilai | 274.822 dari 274.825 | **GAGAL** — 3 grup dobel / 6 baris |
| K2 identitas-8 (Silver) | provinsi, kabupaten, kecamatan, asosiasi, pengembang, perumahan, tipe, bulan | 274.818 dari 274.825 | **GAGAL** — 7 grup dobel / 14 baris |
| K3 fingerprint ternormalisasi (Silver) | 8 field identitas + 10 nilai, sudah di-trim | 274.823 dari 274.825 | **GAGAL** — 2 grup dobel / 4 baris |
| K4 fingerprint baris penuh (sumber CSV) | sha256 18 kolom sumber apa adanya (byte) | 274.825 dari 274.825 | **UNIK di sumber** — tetapi tidak dapat direkonstruksi dari Silver (Silver mem-trim spasi) |

Sumber `data/raw/bp_tapera/sup-001_data-supply-perumahan.csv`: 274.825 baris, 0 duplikat byte,
fingerprint baris penuh 274.825 distinct. Silver `fact_supply_event` berisi 274.825 baris yang
**setara** dengan sumber (selisih 2.108 baris hanya karena `asosiasi` kosong di CSV menjadi NULL
di Silver). Silver tidak kehilangan maupun menambahkan baris.

### 3.2 Isi 3 grup `event_id` dobel

| Kelompok | Bukti | `duplicate_class` | Tindakan yang diusulkan |
|---|---|---|---|
| `VILLA TAMARA` 2022-02 (2 baris) | sumber memuat `VILLA TAMARA` dan `VILLA TAMARA ` (spasi akhir); setelah trim keduanya identik di semua kolom Silver | `source_whitespace_normalization` (4 baris) | **tidak** dihapus, **tidak** digabung; ditandai |
| `HERLITA RESIDENCE` 2024-05 (2 baris) | idem: `HERLITA RESIDENCE` dan `HERLITA RESIDENCE ` | `source_whitespace_normalization` | idem |
| `Perumahan Griya Nagita` 2025-09 (2 baris) | **dua rekaman berbeda**: `KAB BATANG` (3325) vs `KAB PEKALONGAN` (3326), nilai sama | `event_id_collision_distinct_location` (2 baris) | **wajib dipertahankan**; `event_id` tabrak karena tidak memuat kolom lokasi |

### 3.3 Keputusan final kunci (APPROVED 2026-12-07)

1. `event_id` **tidak boleh** menjadi PK. Tetap dibawa sebagai atribut non-unik.
2. Kolom turunan Gold:
   - `record_fingerprint` = sha256 18 kolom sumber apa adanya → 274.825 distinct, stabil antar
     refresh, dipakai untuk deteksi perubahan dan bukti baris sumber.
   - `supply_event_key` = surrogate PK. Untuk baris non-kolisi = `record_fingerprint`; untuk 4
     baris whitespace-kolisi ditambahkan suffix `#2` pada kemunculan kedua.
   - `is_duplicate_event_id` (6 baris) dan `duplicate_class` (lihat 3.2).
3. **Ordinal baris sumber** dibutuhkan untuk membedakan 4 baris whitespace-kolisi; Silver tidak
   menyimpannya → **D3-f** (butuh persetujuan manusia): Gold membaca ulang file sumber yang
   checksum-nya terverifikasi saat build, untuk memperoleh identitas baris. Bila manusia menolak
   baca-ulang raw, alternatifnya `supply_event_key` = sha256(`event_id` + ordinal kemunculan
   dengan urutan stabil Silver) **dengan keterbatasan stabilitas antar-refresh didokumentasikan**.
4. **Tidak ada baris yang dihapus atau digabung** selama ini. Deduplikasi (bila nanti disetujui)
   butuh keputusan manusia tersendiri + audit baris sumber.

### 3.4 Penamaan metrik (wajib)

| Metrik | Nilai | Nama yang dipakai |
|---|---|---|
| Jumlah baris tabel proyek | 34.470 | `project_combo_row_count` — kombinasi unik `(perumahan, pengembang, tipe_rumah)` |
| Jumlah **nama** proyek distinct | 33.870 | `distinct_project_name_count` — nilai `perumahan` distinct, sudah di-trim |
| Nama dengan >1 baris | 436 (2–7 baris) | `multi_row_project_name_count` |

**33.870 tidak boleh** disebut "jumlah proyek unik" atau "unique projects" di dokumen, KPI, atau
dashboard. Rumus mana pun yang butuh "jumlah proyek" wajib menyebut apakah ia menghitung baris
grain atau nama.

### 3.5 Aturan turunan `metric_basis` dan `state_year` (APPROVED 2026-12-07)

- `metric_basis` — tabel event: `event_sum_not_stock`; tabel latest-state:
  `latest_recorded_state_not_stock`; `is_stock_snapshot=false` untuk semua tabel latest-state.
  Silver hanya menyimpan `metric_basis` di 5 tabel agregat dengan literal
  `'latest_recorded_state'` → Gold menormalkan ke `latest_recorded_state_not_stock`.
  **Kosakata final = D3-g** (keputusan manusia; alternatif: pertahankan literal Silver).
- `state_year` = `year(state_as_of)`, dengan `state_as_of` = `bulan` pada 100% baris Silver
  (78 bulan, 2020-06 … 2026-11). `state_year` adalah **kohort pembaruan terakhir**, bukan waktu
  stok, dan tidak boleh dipakai sebagai sumbu waktu kondisi supply.
- Kolom `metric_basis` dan `state_year` **tidak ada** di Silver tabel proyek
  (`fact_supply_project_latest`, `fact_supply_event`) → keduanya kolom turunan Gold dengan aturan
  di atas.

### 3.6 Semantik

- **Latest recorded state bukan stok.** Dilarang menyebut output ini stok (label, kolom, KPI,
  judul dashboard). `Σ event_*` = 3.390.013 = **jumlah rekaman administratif**, bukan unit.
- **SUP-002 (38 provinsi) dan SUP-003 (457 kabupaten) tetap OPEN** — belum masuk Silver, snapshot
  resmi tanpa tanggal.

### 3.7 Konsekuensi jika disetujui

Tabel event Gold akan punya 274.825 baris (tanpa dedup), 6 baris bertanda event_id dobel, dan PK
surrogate yang bergantung pada keputusan D3-f. Tabel proyek punya 34.470 baris dengan metrik
nama proyek yang eksplisit.

---

## 4. D4 — Anomali pertumbuhan BI Samarinda (APPROVED 2026-12-07)

### 4.1 Usulan final

1. **Cakupan anomali = 16 baris**: 8 `qoq` pada periode `2022Q3` + 8 `yoy` pada periode
   `2023Q2` (masing-masing 4 `building_type` × 2 `vintage`), area `SAMARINDA`.
2. **Flag ditentukan algoritma, bukan daftar hardcode.** Algoritma:
   1. ambil `fact_price_index` (basis `base_year=2018`) dan `fact_price_growth` untuk area
      `SAMARINDA`;
   2. hitung ulang pertumbuhan dari indeks:
      - `qoq` → basis = triwulan sebelumnya (Q1 memakai Q4 tahun sebelumnya);
      - `yoy` → basis = triwulan sama tahun sebelumnya;
   3. `Δ = published_growth_pct − recomputed_growth_pct`;
   4. **flag bila `|Δ| ≥ 0,05` poin persen** → `anomaly_flag='anomaly_rebase_2002_2018'`,
      `qc_flag='anomaly_rebase_2002_2018'`, `is_forecasting_eligible=false`.
   Dengan ambang ini tepat 16 baris terflag (Δ = 0,0823–0,3481 pp) dan tidak ada baris lain.
3. **Validator wajib mencakup `qoq` dan `yoy`.** Validasi Silver 2026-11-17 hanya membandingkan
   pasangan `qoq` (2.432 pasangan) → `yoy` menambah 8 baris; celah ini harus tertutup.
4. **Nilai asli dipertahankan** — tidak ada rescale, imputasi, penghapusan, maupun penghapusan
   indeks asli atau seluruh baris Samarinda. Baris tetap ada dan tetap ditampilkan sebagai
   nilai sumber.
5. Semua baris yang lolos aturan anomali otomatis `is_forecasting_eligible=false` (16 baris).

### 4.2 Akar masalah

BI memublikasikan pertumbuhan Samarinda yang menyentuh triwulan pra-rebase **2022Q2** masih
berbasis 2002=100, sementara indeksnya 2018=100
(`data/raw/bank_indonesia/bi_shpr_metadata_2022.pdf` §5.4). Karena itu **dua** kelompok baris
terflag: `qoq` 2022Q3 dan `yoy` 2023Q2 (keduanya basis 2022Q2).

### 4.3 Konsekuensi jika disetujui

- Tabel pertumbuhan Gold punya 16 baris terflag dari 4.864 baris (0,33%) yang tidak boleh jadi
  input forecasting.
- Tidak ada baris sumber yang hilang atau berubah nilainya.

### 4.4 Yang masih OPEN di D4

- Nama flag `anomaly_rebase_2002_2018` (vs nama lain).
- Apakah pengecualian forecasting cukup lewat flag atau perlu tabel/kolom terpisah.

---

## 5. Item yang tetap OPEN

| ID | Item | Alasan masih OPEN |
|---|---|---|
| SUP-002 | Snapshot provinsi (38) | belum masuk Silver; snapshot resmi tanpa tanggal |
| SUP-003 | Snapshot kabupaten (457) | idem |
| D-3 | Kode kecamatan | `district_code` NULL 100%; tanpa kode resmi BPS tidak boleh dipakai |
| D-10 | BPS IHPP | tidak masuk Silver/Gold v1 (limitasi terdokumentasi) |
| D1-c | Bukti cakupan kode 7605 & 8101 | tidak ada dokumen resmi |
| D1-e | Cakupan 26 entri Papua | metadata dulu atau rekodifikasi saat Silver dibangun ulang |
| **D1-f** | **Primary key `dim_geo` untuk baris tanpa kode** | kunci di kontrak `(level, `geography_name_key`)` **tidak unik** — 91 grup duplikat pada 2.682 baris district. Kandidat yang terbukti unik memakai nama mentah → berarti mengubah grain, butuh keputusan manusia |
| D3-f | Ordinal baris sumber untuk PK | butuh keputusan manusia: Gold boleh baca-ulang raw saat build |
| D3-g | Kosakata `metric_basis` | 2 opsi: normalisasi Gold vs pertahankan literal Silver |

---

## 6. Daftar keputusan yang membutuhkan persetujuan manusia

Setiap butir di bawah **tidak** boleh dieksekusi (dibuat tabel Gold, dedup baris, mapping
wilayah) sebelum manusia mencentang. **Gerbang berlaku per fase:** P1–P4 + P16 membuka **Fase 1**
(dimensi); P12–P14 membuka **Fase 2** (harga); P5–P6 membuka **Fase 3** (backlog & kondisi);
P7–P11 membuka **Fase 4** (supply Tapera). D2/D3/D4 **tidak** menjadi syarat Fase 1.

**Status per 2026-12-07: SELURUH butir P1–P16 sudah dicentang** (persetujuan manusia). Verifikasi
 pasca-persetujuan: validator Gold 132 PASS / 0 WARNING / 0 FAIL; contract consistency check
23/23 PASS.

- [x] **P1** D1 — master wilayah v1 tetap master historis; `dim_wilayah_successor` tetap
     (metadata, bukan tabel join).
- [x] **P2** D1 — Pasangkayu (7605) & Kepulauan Tanimbar (8101) = kandidat,
      `join_eligible=false`.
- [x] **P3** D1 — Toba = metadata perubahan nama saja.
- [x] **P4** D1-e — 26 entri Papua = `ganti_kode`, `join_eligible=false`, tanpa pemetaan otomatis.
- [x] **P5** D2 — kontrak backlog: satu tabel + `backlog_type`, NULL ≠ 0, status per kolom,
      cakupan berbasis jumlah baris, kalimat `coverage_note` yang dikunci.
- [x] **P6** D2 — pemisahan ledger 2.224 baris vs tabel Silver 2.212 baris.
- [x] **P7** D3 — nama metrik wajib eksplisit ("nama proyek distinct" ≠ "proyek unik").
- [x] **P8** D3 — `event_id` bukan PK; 6 baris dobel ditandai, tidak ada baris dihapus/digabung.
- [x] **P9** D3-f — boleh/tidak Gold membaca ulang file sumber saat build (ordinal baris).
      **Keputusan: TIDAK** — Gold tidak membaca ulang file sumber; `supply_event_key` memakai
      `record_fingerprint` dengan suffix `#2` pada kemunculan kedua 4 baris whitespace-kolisi.
      Batasan stabilitas antar-refresh didokumentasikan.
- [x] **P10** D3-g — kosakata `metric_basis` final + aturan turunan `state_year`.
      **Keputusan: normalisasi Gold** → `latest_recorded_state_not_stock`;
      `state_year` = `year(state_as_of)`, dibaca sebagai kohort pembaruan.
- [x] **P11** D3 — latest recorded state dan `Σ event_*` tidak boleh disebut stok.
- [x] **P12** D4 — cakupan anomali 16 baris (8 `qoq` 2022Q3 + 8 `yoy` 2023Q2).
- [x] **P13** D4 — ambang deteksi 0,05 poin persen + validator wajib qoq & yoy.
- [x] **P14** D4 — nilai asli dipertahankan; tidak ada penghapusan indeks asli atau seluruh
      Samarinda.
- [x] **P15** D2/D3/D4 — **D2** satu-satunya yang boleh dinaikkan ke APPROVED lebih dulu; D1,
      D3, D4 tetap PROPOSED sampai P1–P4, P7–P11, P12–P14 disetujui.
      **Terpenuhi:** P1–P4, P7–P11, dan P12–P14 semuanya disetujui dalam satu kali persetujuan
      (2026-12-07), sehingga D1, D2, D3, D4 naik ke APPROVED bersamaan.
- [x] **P16** D1-f — primary key `dim_geo` untuk 2.682 baris tanpa kode (district): kunci
      kontrak `(level, `geography_name_key`)` menghasilkan **91 grup duplikat**; pilih kunci yang
      sah (butuh perubahan grain) atau tetapkan lain. **Sampai ini diputuskan `dim_geo` tidak
      boleh dibangun.** Bukti: `docs/gold_implementation_readiness_report.md` §5.
      **Keputusan: opsi (a)** — ubah grain ke nama mentah + kode induk. PK = `geo_key` surrogate
      deterministik per `key_basis`: berkode → `(level, code)` (553 baris); tanpa kode →
      `(level, parent_geography_code, nama mentah)` (2.678 baris) atau
      `(level, parent_geography_name, nama mentah)` (4 baris tanpa kode induk). Hasil terverifikasi:
      **3.235/3.235 unik, 0 NULL**.

---

## 7. Berkas bukti

| Berkas | Isi |
|---|---|
| `docs/gold_pre_freeze_audit.md` | audit lengkap D1–D4 dengan verdict, bukti, dampak |
| `docs/gold_pre_freeze_audit.md` §1.3 | tabel 26 entri Papua ganti kode |
| `docs/gold_pre_freeze_audit.md` §4.2 | 16 sel anomali + kelompok kontrol |
| `data/audit/gold_pre_freeze_audit/audit_evidence.json` | hitungan terotomasi (21/36/72, 34.470/33.870, event_id) |
| `data/audit/gold_pre_freeze_audit/bi_growth_recomputed.csv` | 4.104 baris publikasi vs rekomputasi pertumbuhan |
| `data/audit/backlog_reconciliation.csv` | ledger 2.224 baris (before/after union) |
| `data/raw/bp_tapera/sup-001_data-supply-perumahan.csv` | sumber SUP-001 (274.825 baris, checksum terverifikasi) |
| `data/raw/bank_indonesia/bi_shpr_metadata_2022.pdf` §5.4 | akar masalah rebase 2002→2018 |
