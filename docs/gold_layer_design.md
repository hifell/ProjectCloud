# Gold Layer Design — Indonesia Housing Market Intelligence Platform

Status: **DESIGN ONLY** — belum ada tabel Gold yang dibuat.
Tanggal: 2026-11-16 · **Revisi 2026-11-17** (lihat §0) ·
**Revisi 2026-11-18 — Gold Decision Freeze Preparation** (lihat §0b)
Basis bukti: Silver Delta dibaca ulang di Spark session baru (read-only) + audit artifacts yang ada.
Bukti eksekusi: `data/audit/gold_design/silver_actual_inspection.json`,
`data/audit/gold_design/silver_probe_output.txt`,
`data/audit/gold_design/silver_probe2_output.txt`,
`data/audit/gold_design/silver_schema_freeze.{md,json}` (Silver v3, 2026-11-18).
Skrip inspeksi (read-only, tidak menulis ke raw/silver): `scripts/inspect_silver_for_gold.py`,
`scripts/probe_silver_for_gold.py`, `scripts/probe_silver_for_gold2.py`.

**Legenda status (dipakai seragam di dokumen ini):**

- **APPROVED** — bukti memadai **dan** sudah disetujui manusia.
- **PROPOSED** — rekomendasi berbasis bukti, diajukan sebagai usulan; **belum** disetujui manusia.
- **OPEN** — bukti belum cukup untuk memutuskan.

> **Per 2026-12-07: D1, D2, D3, D4 berstatus APPROVED** — disetujui manusia setelah butir P1–P16
> diverifikasi terhadap artefak repo (`docs/gold_human_decision_review.md` §0). Gold dibangun
> 10 tabel Parquet, 49.394 baris; validator 132 PASS / 0 WARNING / 0 FAIL.

---

## 0. Revisi 2026-11-17 — Remediasi Silver (WAJIB dibaca sebelum memakai dokumen ini)

Dokumen ini disusun terhadap **Silver v1** (sebelum remediasi). Silver v2 (hasil remediasi,
rebuild penuh + validasi ulang) sudah memperbaiki 5 cacat yang dulu ada (D1–D4, D7) dan **mengubah
beberapa angka** yang dipakai di bawah. Laporan lengkap:
`docs/silver_remediation_report.md`, `docs/silver_readiness_for_gold.md`,
`data/audit/silver_remediation_reconciliation.csv`.

| Temuan lama | Status setelah remediasi Silver v2 | Angka lama → baru |
|---|---|---|
| D1 tanggal Tapera korup (`java.util.GregorianCalendar`, bulan 0-based) | **TERPERBAIKI** — kolom `bulan`/`state_as_of` kini teks `YYYY-MM`; sumber mentah tetap di `bulan_source_date` | 274.825 baris korup → 0 |
| D2 3 label area terpecah di `fact_price_growth` | **TERPERBAIKI** — 3 fragmen digabung jadi 1 seri `GABUNGAN 18 KOTA`; label baris sumber disimpan di `area_label_variant`/`area_label_source` | 21 label → 19 label; baris 4.864 → 4.864 (tidak ada baris hilang) |
| D3 `GABUNGAN 18 KOTA` dipetakan ke `geography_code='99'` | **TERPERBAIKI** — kini `geography_code=NULL`, `geography_level='aggregate_group'`; `NASIONAL` yang memakai `'99'` | 128 baris salah → 0 |
| D4 `geography_level` salah label di tabel BPS | **TERPERBAIKI** — level & kode diturunkan dari `kode_mentah` (kunci payload BPS), bukan tebakan nama | 509 baris salah → 0; `geography_code` NULL 524 → 0 (sosioekonomi) |
| D5 cakupan backlog 494 vs 509 | **TERPERBAIKI sebagian** — 6 label rusak diperbaiki (12 baris), 2 label terpotong dikarantina (28 baris, 7 kandidat wilayah); selisih 499 vs 514 baris sumber adalah **beda cakupan sumber**, bukan bug | 28 baris karantina + 12 baris diperbaiki; 509/514 wilayah hadir — **[v3] ANGKA "494 vs 509" OBSOLET**: cakupan sumber kedua tipe identik **514/514**; yang tersisa **21 baris wilayah sumber dengan celah nilai** → 36 baris fact NULL. Lihat §0b.2 |
| D6 anomali Samarinda belum ditandai | **BELUM DIPERBAIKI** — Silver v2 tidak menambah flag; keputusan tetap di Gold (D-6 lama / §10). Audit 2026-11-18 memperbarui cakupan: 16 baris (`qoq` 2022Q3 + `yoy` 2023Q2) | 16 baris |
| D7 `state_year` NULL di tabel latest-state | **TERPERBAIKI** — `state_year` diturunkan dari teks `bulan` | 51→287, 483→2.014 baris |
| D8 `dim_regency` 26 grup nama duplikat | **TIDAK BERUBAH** — tetap 514 kode / 488 kunci nama | — |

**Tambahan dari validasi Silver v2** (bukan temuan audit awal): 2 regresi yang diperkenalkan
remediasi itu sendiri sudah diperbaiki sebelum rilis — kolom `geography_match_status`/
`matched_official_name` tertukar di tabel BI, dan daftar kandidat wilayah pada baris karantina
terpotong (5 → 7). Detail di `docs/silver_remediation_report.md` §A8.

**Tiga klaim lama yang ternyata SALAH dan sudah dikoreksi di dokumen ini:**

1. ~~"`GABUNGAN 16 KOTA` (growth) ≠ `GABUNGAN 18 KOTA` (index): komposisi kota berbeda → tidak bisa
   dipasangkan"~~ — **SALAH**. Keduanya blok tabel yang sama: header blok TABEL 2 dan TABEL 3 sama-sama
   `GABUNGAN 18 KOTA` / `COMPOSITE IN 18 CITIES`, dan grid nilainya 1 seri penuh. Yang berbeda hanya
   **label baris** sumber (`GABUNGAN 16 KOTA (Termasuk Jabodebek dan Banten)`) — inkonsistensi label
   milik BI sendiri, bukan dua komposisi. Index dan growth **boleh disandingkan**.
2. ~~"3 label pecahan harus dikuarantin 112/144 baris"~~ — **BATAL**. Silver v2 menyatukan ketiganya
   jadi satu seri kanonik tanpa kehilangan baris; karantina tidak lagi diperlukan untuk fragmen ini.
3. ~~"Level entitas harus diturunkan ulang di Gold"~~ — **BATAL untuk tabel BPS**. Silver v2 sudah
   membawa `geography_code` + `geography_level` yang diturunkan dari `kode_mentah`; Gold cukup
   memverifikasi, bukan menebak ulang.

---

## 0b. Revisi 2026-11-18 — Gold Decision Freeze Preparation (WAJIB dibaca)

Tahap: **Gold Decision Freeze Preparation**. Silver v3 selesai diremediasi (2026-11-18): backlog
2.182 → **2.212 baris**, 12 baris kolom tergeser diperbaiki, 30 baris dipulihkan sebagai NULL
dengan status sumber, 17/17 regression PASS, checksum `data/raw` 33/33 cocok, 17 tabel Silver
non-backlog tidak berubah. Laporan: `docs/silver_backlog_remediation_report.md`.

### 0b.1 Empat usulan keputusan (D1–D4)

| ID | Keputusan | Status | Ringkasan usulan | Dokumen bukti |
|---|---|---|---|---|
| **D1** | Master wilayah (Pasangkayu, Kepulauan Tanimbar) | **APPROVED** (2026-12-07) | Master v1 = 514 wilayah (`dim_regency`, snapshot BPS 2026-04-30) tetap dipakai; tambah tabel metadata suksesor **berbasis nama** `dim_wilayah_successor` (3 baris); **tidak membuat kode wilayah baru**; wilayah tak terpetakan tetap `geography_code` NULL + `geography_status='unmapped_vintage_2026_renamed'` + `join_eligible=false` | `docs/gold_open_decisions.md` §1.0–§1.6; `docs/silver_backlog_remediation_report.md` §6 |
| **D2** | Bentuk tabel backlog | **APPROVED** (2026-12-07) | Satu tabel fakta `gold_housing_backlog` dengan kolom `backlog_type` (`backlog_1` \| `backlog_2`), grain (level, kode/nama, `backlog_type`, `observation_year`); kolom cakupan wajib `coverage_denominator` + `coverage_note`; baris tanpa nilai sumber **tetap NULL** dengan `is_source_value_missing=true` dan status per sel — **tidak boleh** diubah jadi 0 | `docs/gold_open_decisions.md` §2.0–§2.6; `docs/silver_backlog_remediation_report.md` §1–§3 |
| **D3** | Supply Tapera | **APPROVED** (2026-12-07) | Grain per proyek untuk SUP-001: `gold_supply_project_event` (event) + `gold_supply_project_latest` (proyek; Silver `fact_supply_project_latest` 34.470 baris / 33.870 proyek distinct). Tabel latest-state wajib `metric_basis='latest_recorded_state_not_stock'`, `is_stock_snapshot=false`. `Σ event_*` = 3.390.013 adalah **jumlah rekaman administratif, bukan unit**. SUP-002 (38 provinsi) & SUP-003 (457 kabupaten) dievaluasi terpisah — **OPEN** | `docs/gold_open_decisions.md` §3.1–§3.6; `data/audit/gold_design/silver_schema_freeze.md` |
| **D4** | Anomali Samarinda (`qoq` 2022Q3 + `yoy` 2023Q2) | **APPROVED** (2026-12-07) | Nilai asli dipertahankan (tanpa rescale/imputasi/penghapusan); **16 baris** Samarinda diberi `anomaly_flag='anomaly_rebase_2002_2018'`, `qc_flag='anomaly_rebase_2002_2018'`, `is_forecasting_eligible=false`; 16 baris dikecualikan dari fitur forecasting | `docs/gold_open_decisions.md` §4.1–§4.6; `docs/gold_pre_freeze_audit.md` §4; `data/raw/bank_indonesia/bi_shpr_metadata_2022.pdf` §5.4 |

**D1–D4 = APPROVED (2026-12-07).** Kesemuanya sudah disetujui manusia. Gerbang per fase
sudah terpenuhi: Fase 1 (dimensi) butuh **D1** (P1–P4); Fase 2 (harga) butuh **D4**; Fase 3
(backlog & kondisi) butuh **D2**; Fase 4 (supply Tapera) butuh **D3**. Rincian gate:
`docs/gold_implementation_plan.md` §1.3 dan §4.

### 0b.2 Angka final backlog (level dan satuan dibedakan)

| Kategori | Angka | Definisi | Cakupan |
|---|---|---|---|
| Baris wilayah sumber dengan celah nilai | **21** | baris tabel hasil ekstraksi PDF (1 baris = 1 wilayah × 1 tipe backlog, memuat 4 sel: persen + RT untuk 2025 dan 2026) dengan ≥1 sel kosong | 21 baris, **semua `backlog_1`**, semua level kab/kota; `backlog_2` = 0, provinsi = 0 |
| — di antaranya: seluruh 4 sel kosong | **15** wilayah | tanpa nilai sama sekali di kedua tahun | Deiyai, Dogiyai, Gianyar, Intan Jaya, Kolaka Timur, Konawe Utara, Lanny Jaya, Maybrat, Nduga, Paniai, Puncak, Puncak Jaya, Tolikara, Yalimo, Mamberamo Tengah |
| — di antaranya: 2 dari 4 sel kosong | **6** wilayah | nilai ada untuk 1 tahun, kosong untuk tahun lain | Bojonegoro, Kapuas Hulu, Konawe Kepulauan, Malaka, Pegunungan Arfak, Pegunungan Bintang |
| Sel kosong di sumber | **72** | 15×4 + 6×2 | status: `missing_source_na` 54, `missing_source_dash` 18 |
| Baris Silver (fact) dengan nilai hilang | **36** | baris fact pada grain (wilayah × tahun × tipe) dengan ≥1 sel NULL | 18 baris untuk 2025 + 18 baris untuk 2026; **semua `backlog_1`** |

**Hubungan 21 → 36:** 1 baris wilayah sumber diekspansi menjadi **2 baris fact Silver** (tahun 2025
dan 2026). 15 baris wilayah tanpa nilai → **30 baris fact** (2 tahun); 6 baris wilayah parsial →
**6 baris fact** (hanya 1 tahun yang kosong). 30 + 6 = **36 baris Silver**. Sel kosong:
72 = 36 baris × 2 kolom. `value_pct` NULL = 36; `households_thousand` NULL = 36;
`qc_flag='source_value_missing'` = 36.

**Cakupan per tipe:** `backlog_1` = 514 wilayah dan `backlog_2` = 514 wilayah (identik); 39 baris
provinsi per tipe (38 provinsi + 1 `Indonesia`). Baris fact Silver = **2.212** = (514 + 39) ×
2 tipe × 2 tahun.

> Angka "21" dan "36" keduanya benar tetapi mengukur **level berbeda dan satuan berbeda**. Selalu
> sebut levelnya: "21 baris wilayah sumber dengan celah nilai" vs "36 baris fact Silver dengan
> nilai NULL". Angka lama "494 vs 509" sudah **obsolet**.

### 0b.3 Batas revisi ini

- **Tidak ada tabel Gold yang dibuat.** Dokumen ini tetap DESIGN ONLY.
- **`data/raw` dan `data/silver` tidak diubah** oleh revisi ini (checksum raw 33/33; tabel Silver
  non-backlog fingerprint identik).

---

## 1. Ringkasan Eksekutif

Silver v3 sudah layak secara struktural (18 tabel, **210 PASS / 11 WARNING / 0 ERROR**; backlog
**2.212 baris**). Namun inspeksi lapisan Silver menemukan **8 cacat semantik/struktur yang tidak
tertangkap validasi Silver** dan harus ditangani di desain Gold:

| # | Temuan | Dampak ke Gold | Status |
|---|---|---|---|
| D1 | **STATUS v2: SUDAH DIPERBAIKI di Silver** — `bulan`/`state_as_of` kini teks `YYYY-MM` (0 baris korup) | Tidak ada langkah pemulihan di Gold; Silver v2 yang harus dibaca | **APPROVED** (Silver fix terverifikasi) |
| D2 | **STATUS v2: SUDAH DIPERBAIKI di Silver** — 3 label digabung jadi 1 seri `GABUNGAN 18 KOTA`; label baris sumber disimpan di `area_label_variant` | Tidak ada lagi karantina fragmen; seri agregat boleh dipublikasikan sebagai satu seri non-wilayah | **APPROVED** (Silver fix terverifikasi) |
| D3 | **STATUS v2: SUDAH DIPERBAIKI di Silver** — `GABUNGAN 18 KOTA` kini `geography_code=NULL`, `geography_level='aggregate_group'`; `NASIONAL` memakai `'99'` | Silver v2 sudah benar; Gold cukup konfirmasi, tidak perlu override | **APPROVED** (Silver fix terverifikasi) |
| D4 | **STATUS v2: SUDAH DIPERBAIKI di Silver** — level & kode diturunkan dari `kode_mentah` (514 regency + 106 province + 3 national pada tabel sosioekonomi) | Gold memverifikasi `geography_code` ke `dim_geography`; tidak perlu menebak ulang | **APPROVED** (Silver fix terverifikasi) |
| D5 | **STATUS v3: SEBAGIAN** — 6 label rusak (`Kab. X NA NA`) diperbaiki (teks mentah di `geography_name_source`), 2 label terpotong dikarantina (28 baris, `qc_flag='ambiguous_truncated_source_name'`) | Cakupan sumber kedua tipe **identik 514/514**; yang tersisa adalah **21 baris wilayah sumber dengan celah nilai** (36 baris fact NULL), bukan selisih cakupan wilayah | **APPROVED** (2026-12-07) — keputusan sisi Gold: 21 baris NULL dibawa sebagai baris + status sumber (D2/D2c) |
| D6 | Anomali **Samarinda 16 baris (`qoq` 2022Q3 + `yoy` 2023Q2; 4 tipe bangunan)** akibat rebase 2002=100 → 2018=100 **tidak ditandai** di Silver (`qc_flag` hanya `ok`/`carried_forward`) | Gold harus mengunci flag anomali dari audit BI, bukan menghitung ulang | **APPROVED** (2026-12-07) — keputusan D4 disetujui manusia |
| D7 | **STATUS v2: SUDAH DIPERBAIKI di Silver** — `state_year` diturunkan dari teks `bulan`; tabel grown dari 51 → 287 (provinsi) dan 483 → 2.014 (kabupaten) | Grain Gold F3/F4 harus ikut memuat `state_year` | **APPROVED** (Silver fix terverifikasi) |
| D8 | `dim_regency` punya **26 grup nama ternormalisasi duplikat** (514 kode → 488 kunci nama); `dim_district.district_code` NULL 100% (2.682/2.682) | Join berbasis kode aman; join berbasis nama ambigu; kecamatan **tidak boleh** dipakai sebagai kunci join | **APPROVED** (Silver fix terverifikasi) untuk D8; sub-bagian kode kecamatan tetap **OPEN** (D-3) |

**Verdict: 6 dari 6 usulan tabel (A–F) dapat didukung Silver**, dengan 2 peny refinement
(pembuatan 3 tabel supply terpisah; penambahan tabel karantina geografi).
Empat keputusan desain (D1–D4) kini berstatus **APPROVED** (2026-12-07) — lihat §0b.1.

---

## 2. Prinsip Arsitektur

1. **Silver = fakta apa yang bilang sumber. Gold = fakta apa yang boleh ditampilkan.**
   Silver menyimpan nilai apa adanya; Gold menambahkan kunci, label, basis, dan status kelayakan.
2. **Tidak ada agregasi lintas sumber yang tidak homogen.** Satu tabel Gold satu sumber/garisSemantik.
3. **Nilai tidak pernah direbasis, diskalakan, atau diimputasi tanpa metode terdokumentasi.**
4. **Setiap baris Gold harus dapat ditelusuri ke baris Silver** (retain `source_table` + `source_file`).
5. **Baris yang tidak bisa dipetakan secara resmi tetap disimpan**, tetapi di karantina, bukan dibuang.
6. **Satuan dan frekuensi exponer sebagai kolom.** `unit`, `frequency`, `observation_year`/`period`
   wajib ada di setiap fact, supaya tidak ada data tahunan yang dibaca sebagai triwulanan.

---

## 3. Inventaris Silver Terverifikasi

Semua angka di bawah diverifikasi langsung dari Delta (bukan dari nama kolom).

### 3.1 `bank_indonesia/fact_price_index` — 2.680 baris, 18 kolom
Grain unik: `(area, building_type, period, vintage)` — 0 grup duplikat.

| Aspek | Nilai terverifikasi |
|---|---|
| `base_year` | **2018 untuk semua baris** (kedua vintage). Tidak ada 2002=100 di tabel ini |
| `index_type` | `IHPR_Primer` (1 nilai) |
| `level` | `city` 2.432 / `national` 248 |
| `building_type` | TOTAL 670, BESAR 670, KECIL 670, MENENGAH 670 |
| `qc_flag` | `ok` 2.263 / `carried_forward` 417 (2025Q3: 164, 2026Q3: 253) |
| `geography_match_status` | matched 2.304 / unmatched 248 / ambiguous_multi_region 128 |
| `geography_code` NULL | 376 |

**Cakupan periode tidak seragam antar area** (penting untuk cakupan dashboard):

| Area | vintage 2025Q3 | vintage 2026Q3 |
|---|---|---|
| `NASIONAL` | 31 triwulan (2018Q1–2025Q3) | 31 triwulan (2019Q1–2026Q3) |
| 19 area kota/agregat lainnya | 14 triwulan (2022Q2–2025Q3) | 18 triwulan (2022Q2–2026Q3) |

Artinya: **sejarah panjang hanya ada di agregat nasional**. Kota hanya sejak 2022Q2.

Area dan status geografinya:
- 17 kota terpetakan ke kode kabupaten resmi (`6471`, `1871`, `3273`, `6371`, `2171`, `5171`, `7371`,
  `7171`, `1275`, `1371`, `1671`, `1471`, `6171`, `6472`, `3374`, `3578`, `3471`).
- `JABODEBEK-BANTEN` → `ambiguous_multi_region`, `geography_code` NULL (128 baris).
- `GABUNGAN 18 KOTA` → `geography_code='99'`, `matched_official_name='Indonesia (agregat nasional)'` — **semantik salah (D3)**.
- `NASIONAL` → `geography_code` NULL, `matched_official_name` NULL, status `unmatched` — padahal
  `dim_geography` punya national code `99` (`validation_status='verified'`). Silver tidak menempelkannya.

### 3.2 `bank_indonesia/fact_price_growth` — 4.864 baris, 15 kolom
Grain unik: `(area, building_type, period, vintage, growth_type)` — 0 duplikat.
Tidak ada kolom `level`; **tidak ada seri nasional** di tabel ini.

- `growth_type`: `qoq` 2.432 / `yoy` 2.432. `base_year` 2018 semua baris.
- `qc_flag`: `ok` 4.680 / `carried_forward` 184.
- 17 kota: 112 baris (2025Q3) / 144 baris (2026Q3) masing-masing.
- `JABODEBEK-BANTEN`: 112 / 144 baris, `ambiguous_multi_region`, kode NULL.
- **3 label pecahan (D2)**: `(TERMASUK JABODEBEK` 28/36 baris (1 tipe bangunan),
  `DAN BANTEN)` 56/72 baris (2 tipe bangunan), `GABUNGAN 16 KOTA` 28/36 baris (1 tipe bangunan).
  Jumlahnya persis satu grid seri penuh (14×4×2 = 112; 18×4×2 = 144) → **satu seri agregat
  yang labelnya terpecah parser header Excel**, bukan tiga seri terpisah. Nilainya berbeda dari
  `JABODEBEK-BANTEN` (112/112 dan 141/144 sel berbeda), jadi bukan duplikat barter, melainkan
  **satu blok tabel tambahan yang salah label**.
- **[REVISI v2] Klaim lama "komposisi kota berbeda → tidak bisa dipasangkan" adalah SALAH.**
  Kedua tabel memakai blok tabel yang sama: header blok TABEL 2 dan TABEL 3 sama-sama
  `GABUNGAN 18 KOTA` / `COMPOSITE IN 18 CITIES`, dan grid nilainya persis satu seri penuh
  (14×4×2 = 112; 18×4×2 = 144). Yang berbeda hanya **label baris** sumber
  (`GABUNGAN 16 KOTA (Termasuk Jabodebek dan Banten)` / `COMPOSITE OF 16 CITIES (including Jabodebek
  and Banten)`) — inkonsistensi label milik BI sendiri (18 vs 16 kota), bukan dua komposisi.
  Silver v2 memakai nama kanonik `GABUNGAN 18 KOTA` dan menyimpan label asal di
  `area_label_variant` + `area_label_source`. **Index dan growth boleh disandingkan.**
- Anomali Samarinda: 16 baris anomali Samarinda (8 `qoq` 2022Q3 + 8 `yoy` 2023Q2; masing-masing 4 `building_type` × 2 `vintage`), selisih `published_growth_pct` vs
  `recomputed_growth_pct` sebesar 0,082–0,340 poin persen (ambang 0,02). Sumber: audit BI.

### 3.3 `bps/fact_housing_backlog` — 2.212 baris (Silver v3), 28 kolom
Grain unik: `(geography_level, geography_code, geography_name, backlog_type, observation_year,
geography_name_occurrence)` — 0 duplikat.

**[REVISI v3]** Basis: Silver v3 hasil remediasi backlog 2026-11-18 (`data/audit/gold_design/
silver_schema_freeze.md`, `docs/silver_backlog_remediation_report.md`). Tambah 30 baris (2.182 →
2.212); **tidak ada satu pun nilai sumber yang berubah** (`NILAI_BERUBAH` = 0).

**[REVISI v2]** Tabel ini berbasis **nama** (sumber PDF, tanpa kode wilayah) — bukan berbasis
`kode_mentah` seperti dua tabel BPS lain. Karena itu baris dengan label identik tidak boleh
saling menimpa: `geography_name_occurrence` (+1 per pengulangan label dalam satu tipe backlog)
membedakan baris yang labelnya sama.

**Komposisi per `backlog_type` (Silver v3):**

| `backlog_type` | `geography_level` | baris (v3) | baris sumber/tahun | wilayah |
|---|---|---|---|---|
| `backlog_1` | regency | 1.028 | 514 | 514 kab/kota (509 nama distinct + 7 baris label terpotong) |
| `backlog_1` | province | 76 | 38 | 38 provinsi |
| `backlog_1` | national | 2 | 1 | `Indonesia` (kode `'99'`) |
| `backlog_2` | regency | 1.028 | 514 | 514 kab/kota (509 nama distinct + 7 baris label terpotong) |
| `backlog_2` | province | 76 | 38 | 38 provinsi |
| `backlog_2` | national | 2 | 1 | `Indonesia` (kode `'99'`) |
| **Total** | — | **2.212** | **1.106** | (514 + 39) × 2 tipe × 2 tahun |

Per tipe ada **39 baris provinsi di tingkat sumber** (38 provinsi + 1 `Indonesia`) yang diekspansi
ke 78 baris fact per tahun = 76 `geography_level='province'` + 2 `geography_level='national'`.
Cakupan wilayah kedua tipe **identik: 514/514**.

- `observation_year`: 2025 dan 2026. `frequency` = `tahunan`. **Tidak boleh jadi triwulanan.**
- `unit_pct` = `persen`; `unit_households` = `ribu rumah tangga`; `value_pct` + `households_thousand`.
- **`qc_flag` (v3):** `ok` 2.148 / `source_value_missing` 36 / `ambiguous_truncated_source_name` 28.
  **0 baris `source_label_repaired`** (v2: 12 baris) — 6 label `Kab. X NA NA` sudah bersih, teks
  mentah tetap di `geography_name_source`.
- **36 baris `qc_flag='source_value_missing'`** — semuanya `backlog_1`, 18 baris untuk 2025 dan
  18 baris untuk 2026. `value_pct` NULL = 36, `households_thousand` NULL = 36; **nilai tetap NULL,
  tidak pernah diubah jadi 0**. Setiap sel membawa statusnya di `value_pct_status` /
  `households_thousand_status` ∈ {`value`, `missing_source_na`, `missing_source_dash`,
  `missing_source_ellipsis`, `missing_source_empty`, `approx_zero_source`} (72 sel kosong di sumber:
  `missing_source_na` 54 + `missing_source_dash` 18). Rincian angka 21/36/72: §0b.2.
- **28 baris karantina** (`qc_flag='ambiguous_truncated_source_name'`, `geography_match_status=
  'ambiguous_truncated_name'`) — **tidak berubah** sejak v2: 2 label PDF dipakai untuk beberapa
  wilayah (`Kab. Bolaang Mongondow` → 4 wilayah, kandidat 7101/7107/7110/7111;
  `Kab. Ogan Komering Ulu` → 3 wilayah, kandidat 1601/1608/1609). `candidate_codes` mencantumkan
  semua kandidat; `geography_code` NULL. Baris tetap ada di tabel (bukan dibuang) dan wajib masuk
  `gold_geography_exceptions` dengan `exception_category='unmapped_truncated_source_label'`.
- **36 baris tanpa `geography_code`** (`geography_match_status`: `matched` 2.176 /
  `ambiguous_truncated_name` 28 / `unmatched` 8) = **8 baris struktural** (`Kab. Pasangkayu` dan
  `Kab. Kepulauan Tanimbar`, masing-masing 2 tipe × 2 tahun) + **28 baris label terpotong**.
  `Pasangkayu` dan `Kepulauan Tanimbar` ada di PDF 2026 tapi **tidak ada** di `dim_regency`
  (beda vintage master BPS) → lihat §7.
- **Kolom traceability baru (v3):** `source_page` (bigint), `source_line` (bigint), `source_text`
  (baris PDF mentah). `source_text` cocok dengan baris PDF pada `source_line` untuk **seluruh
  2.212 baris** (regression T14) → 0 tidak cocok, 0 baris tanpa sumber tertelusur.
- Kolom `extraction_status` dan `indicator_definition` juga tersedia; `source_institution` = `BPS`
  (2.212), `frequency` = `tahunan` (2.212).

**Daftar 28 kolom Silver v3** (dipakai Gold apa adanya sebagai traceability):
`geography_level`, `geography_code`, `geography_name`, `geography_name_source`,
`geography_name_occurrence`, `matched_official_name`, `geography_match_status`, `candidate_codes`,
`qc_flag`, `backlog_type`, `observation_year`, `value_pct`, `households_thousand`,
`value_pct_status`, `households_thousand_status`, `unit_pct`, `unit_households`,
`extraction_status`, `source_page`, `source_line`, `source_text`, `indicator_definition`,
`source_institution`, `source_publication`, `source_table`, `source_file`, `frequency`,
`retrieved_at_utc`.

### 3.4 `bps/fact_housing_condition` — 1.148 baris, 16 kolom
Grain unik: `(geography_level, geography_name, indicator_code, observation_year)` — 0 duplikat.

| `indicator_code` | baris | `indicator_definition` | `observation_year` |
|---|---|---|---|
| `hunian_layak` | 553 | Persentase RT yang memiliki akses terhadap hunian layak | 2025 |
| `luas_lantai_ge7_2` | 514 | Persentase RT dengan luas lantai per kapita ≥ 7,2 m² | 2025 |
| `status_kepemilikan_milik_sendiri` | 39 | Persentase RT dengan status kepemilikan milik sendiri | 2025 |
| `sanitasi_layak` | 39 | Persentase RT dengan akses layanan sanitasi layak | 2025 |
| `air_minum_layak` | 3 | Proporsi akses air minum layak dan berkelanjutan (40% bawah) | **2019** |

- `unit` = `persen` semua. `frequency` = `tahunan`.
- **[v2]** `geography_code` NULL **3/1.148** (v1: 950/1.148) — level & kode kini diturunkan dari
  `kode_mentah`; hanya 3 baris `settlement_type` yang memang non-geografis.
- Distribusi level v2: `regency` 1.028, `province` 114, `national` 3, `settlement_type` 3.
- 3 baris `geography_level='settlement_type'` (Perkotaan / Perdesaan / Perkotaan+Perdesaan) —
  **tidak mappable ke wilayah mana pun**, harus disimpan sebagai dimensi tipe permukiman.

### 3.5 `bps/fact_socioeconomic` — 623 baris, 17 kolom
Grain unik: `(geography_level, geography_name, indicator_code, indicator_subcategory, observation_year)`.
(Duplikasi 35 grup pada grain tanpa `indicator_subcategory` hilang setelah subcategory masuk grain.)

| `indicator_code` | `indicator_subcategory` | baris | `unit` | `observation_year` |
|---|---|---|---|---|
| `pengeluaran_per_kapita` | `""` | 553 | `ribu rupiah/orang/tahun` | 2026 |
| `proporsi_milik_dan_sewa` | `Milik Sendiri` / `Sewa/Kontrak` | 35 / 35 | `persen` | 2023 |

- 553 baris `pengeluaran_per_kapita` = **514 kabupaten/kota (nama telanjang) + 38 provinsi (UPPERCASE)
  + 1 INDONESIA (national)**. **[v2]** `geography_level` silver **sudah benar** (D4): diturunkan dari
  `kode_mentah` — 514 regency + 106 province + 3 national; 0 baris salah label (v1: 509 baris salah).
- **[v2]** Semua baris punya `geography_code` (v1: 524 baris NULL); `source_geography_key`
  menyimpan kunci payload sumber untuk audit.
- `proporsi_milik_dan_sewa` hanya 34 provinsi + national, tahun 2023 — **frekuensi dan cakupan
  berbeda dari `pengeluaran_per_kapita`**, tidak boleh disatukan ke satu panel tanpa penanda.

### 3.6 `bp_tapera/fact_supply_event` — 274.825 baris, 31 kolom
Grain efektif: `(perumahan, pengembang, tipe_rumah, bulan, kecamatan)` → 7 grup duplikat tersisa;
`event_id` duplikat 3 grup (6 baris). `duplicate_grain_flag` = true pada 79 baris.

- 33.870 = jumlah **nama** proyek distinct (`perumahan`) — **bukan** "jumlah proyek unik"; 34.470
  baris = `project_combo_row_count` = kombinasi unik `(perumahan, pengembang, tipe_rumah)`;
  `multi_row_project_name_count` = 436 nama punya >1 baris; 1.058 grup duplikat pada
  `(perumahan, bulan)`.
- **Kunci tabel event (D3, APPROVED 2026-12-07)**: `event_id` **tidak unik** (274.822 distinct / 274.825
  baris → 3 grup dobel / 6 baris) → PK harus surrogate `supply_event_key`; `record_fingerprint`
  = sha256 18 kolom sumber apa adanya (274.825 distinct di sumber). 4 baris
  `duplicate_class='source_whitespace_normalization'` (`VILLA TAMARA` 2022-02,
  `HERLITA RESIDENCE` 2024-05 — spasi akhir pada nama) dan 2 baris
  `event_id_collision_distinct_location` (`Perumahan Griya Nagita` 2025-09: `KAB BATANG` vs
  `KAB PEKALONGAN`). **Tidak ada baris yang dihapus/digabung tanpa bukti sumber** (D3-f OPEN).
- `Σ total_units_recorded` = **3.390.013** — identik dengan angka "total rekaman status" di audit.
  Ini **rekaman administratif, bukan stok**.
- `Σ Subsidi-Terjual` = 1.890.538; `Σ Subsidi-Kavling` = 844.740; `Σ Komersil` = 247.318.
- `metric_class` = `administrative_status_record`; `data_nature` = `status_change_record`;
  `is_stock_snapshot` = false (semua baris).
- `tipe_rumah`: `tapak` / `susun`. `geography_mapping_status`: matched / unmatched.
- `province_code` 37 nilai untuk 38 nama provinsi → **1 kode dipakai 2 nama** (duplikat di tabel bulanan).
- `regency_code` 454 nilai distinct, 284 baris NULL. Semua 454 kode ada di `dim_regency` (0 sisa).
- **D1 (paling kritis) — [v2] SUDAH DIPERBAIKI**: di Silver v1 kolom `bulan` berisi
  `java.util.GregorianCalendar[...]`, 78 nilai distinct, rentang `YEAR=2020,MONTH=10` …
  `YEAR=2026,MONTH=9`. Bulan Java **0-based**. Silver v2 menulis `bulan` sebagai teks `YYYY-MM`
  (rentang **2020-06 … 2026-11**), sumber mentah disimpan di `bulan_source_date`, dan
  `event_id` cocok pada **274.825/274.825 baris (0 mismatch)**.
  Root cause: pemetaan tipe pandas `datetime64` → `StringType` (bukan `TimestampType`).

### 3.7 Tabel agregat Tapera
| Tabel | Baris | Grain | `state_as_of` | Catatan |
|---|---|---|---|---|
| `fact_supply_project_latest` | 34.470 | proyek (33.870 **nama** distinct; 34.470 kombinasi unik) → **436 grup proyek dobel** | **bersih** (`YYYY-MM`, 78 nilai) | tidak punya `metric_basis`/`state_year` (harus diturunkan di Gold); `bulan` **bersih** di v2 (v1 korup) |
| `fact_supply_province_latest_state` | **287** | provinsi × tipe × `state_year` (v2) | **bersih** (`YYYY-MM`) | `state_year` kini terisi (v2; v1 = 51 baris, `state_year` NULL 51/51) |
| `fact_supply_regency_latest_state` | **2.014** | kabupaten × tipe × `state_year` (v2) | **bersih** (`YYYY-MM`) | `state_year` kini terisi (v2; v1 = 483 baris, `state_year` NULL 483/483) |
| `fact_supply_developer_latest_state` | 15.096 | pengembang × provinsi × tipe (15.090 kombinasi → **6 grup dobel**) | **bersih** (`YYYY-MM`, v2) | 14.622 pengembang distinct |
| `fact_supply_province_monthly_events` | 3.238 | provinsi × bulan × tipe (**78 grup dobel**) | **bersih** (v2) | `metric_basis='event_sum_not_stock'`; `Σ event_*` = 3.386.479 (99,89% dari 3.390.013) |
| `fact_supply_type_monthly_events` | 147 | tipe × bulan (0 dobel) | **bersih** (v2) | `metric_basis='event_sum_not_stock'`; `Σ event_*` = **3.390.013** (pencocokan sempurna) |

Semua tabel agregat: `metric_class='administrative_status_record'`, `is_stock_snapshot=false`.
**[REVISI v2]** `state_year` kini terisi (diturunkan dari teks `bulan`), sehingga "tahun terakhir
tercatat" terbaca langsung dari `state_year` maupun `state_as_of`.

### 3.8 Dimensi
| Dimensi | Baris | Temuan |
|---|---|---|
| `dim_province` | 38 | `province_name` UPPERCASE, `validation_status='verified'`, `reference_year=2025` |
| `dim_regency` | 514 | `regency_name` telanjang ("Magelang"), **26 grup nama ternormalisasi duplikat** (514→488 kunci) |
| `dim_district` | 2.682 | `district_code` NULL **100%**; `regency_code` NULL 121; `validation_status`: `name_matched_no_official_code` 2.561 / `unmatched_code` 121 |
| `dim_geography` | 3.235 | level: province 38 (verified), regency 514 (verified), national 1 (code `99`, verified), district 2.682 (0 verified) |
| `dim_period` | 35 | hanya triwulan 2018Q1–2026Q3, `period_index` mulai 8073, `source_institution='Bank Indonesia'` — **tidak ada periode bulanan/tahunan** |
| `dim_property_type` | 4 | TOTAL / KECIL (0–36 m²) / MENENGAH (36–70 m²) / BESAR (≥70 m²) |

### 3.9 Yang TIDAK ada di Silver
- **BPS IHPP tidak pernah dibangun ke Silver.** Raw punya `ihpp_indeks_harga_properti_perumah_2019_100_jenis_properti.json`
  dan `ihpp_pertumbuhan_yoy_2019_100_jenis_properti.json` — keduanya **nasional saja, tahun 2025 saja,
  3 jenis properti** (Perumahan 116,48; Apartemen 107,46; Properti Perumahan 115,99; basis Maret 2019=100).
  PDF `bps_ihpp_2025.pdf` (58 kab/kota, 36 provinsi) ada di Raw tapi **tidak diekstraksi**.
- Tidak ada tabel harga absolut (Rp/m²) di mana pun.
- Tidak ada unit-level id di Tapera → stok historis tidak bisa direkonstruksi.

---

## 4. Model Star Gold (konform)

```
                    dim_geo  ─────────────┬──────────────┬──────────────┐
                  (level, kode, nama,      │              │              │
                   status_pemetaan)        │              │              │
        ┌──────────────┬───────────────────┼──────────────┼──────────────┤
        │              │                   │              │              │
gold_price_index  gold_price_growth   gold_housing_*   gold_socio_*   gold_supply_*
        │              │                   │              │              │
   dim_period_quarter  dim_period_quarter  dim_period_annual  dim_period_month
```

Prinsip konform:
- **`dim_geo` tunggal** dipakai semua fact. Kode hanya diisi bila `validation_status='verified'`
  dan level-nya punya kode resmi (national/province/regency). District **tidak punya kode** → tidak
  pernah menjadi kunci join.
- **`dim_period` diperluas** dengan `period_type` ∈ {quarter, month, annual}. Silver `dim_period`
  hanya triwulan BI; Gold butuh bulanan (Tapera) dan tahunan (BPS) tanpa memaksa konversi.
- **Tidak ada satu tabel "wide" lintas sumber.** BPS backlog, BPS condition, BPS socio, BI index,
  BI growth, Tapera event, Tapera latest-state punya frekuensi, satuan, dan semantik berbeda.

---

## 5. Inventaris Tabel Gold

| # | Tabel Gold | Grain | Sumber Silver | Status |
|---|---|---|---|---|
| A | `gold_price_index` | area × `building_type` × triwulan × `vintage` | `fact_price_index` | Didukung |
| B | `gold_price_growth` | area × `building_type` × triwulan × `vintage` × `growth_type` | `fact_price_growth` | Didukung + flag anomali (D4 **APPROVED 2026-12-07**) |
| C | `gold_housing_backlog` | wilayah × `backlog_type` × `observation_year` | `fact_housing_backlog` | Didukung; bentuk tabel **APPROVED** (D2, 2026-12-07) |
| D | `gold_housing_condition` | wilayah × `indicator_code` × `observation_year` | `fact_housing_condition` | Didukung terbatas |
| E | `gold_socioeconomic` | wilayah × `indicator_code` × `indicator_subcategory` × `observation_year` | `fact_socioeconomic` | Didukung terbatas |
| F0 | `gold_supply_project_latest` | **proyek** (nama_perumahan + pengembang + `tipe_rumah` [+ `kecamatan`]) | `fact_supply_project_latest` (**34.470 baris / 33.870 proyek distinct**) | **APPROVED** (D3, 2026-12-07) — tabel inti latest-state per proyek; `metric_basis='latest_recorded_state_not_stock'`, `is_stock_snapshot=false` |
| F1 | `gold_supply_project_event` | proyek × bulan × `tipe_rumah` | `fact_supply_event` | Didukung; `metric_basis='event_sum_not_stock'` |
| F2 | `gold_supply_province_monthly` | provinsi × bulan × `tipe_rumah` | `fact_supply_province_monthly_events` | Didukung |
| F3 | `gold_supply_province_latest` | provinsi × `tipe_rumah` × **`state_year`** (v2) | `fact_supply_province_latest_state` | Didukung; `state_year` = kohort pembaruan, bukan sumbu waktu |
| F4 | `gold_supply_regency_latest` | kabupaten × `tipe_rumah` × **`state_year`** (v2) | `fact_supply_regency_latest_state` | Didukung; `state_year` = kohort pembaruan, bukan sumbu waktu |
| F5 | `gold_supply_developer_latest` | pengembang × provinsi × `tipe_rumah` | `fact_supply_developer_latest_state` | Didukung |
| Q | `gold_geography_exceptions` | baris sumber yang gagal/karakter khusus | semua Silver | Wajib untuk traceability |
| M | `dim_wilayah_successor` | `nama_baru` × `nama_lama` — **3 baris kandidat/metadata + 26 baris D1-e (`ganti_kode`)** | `dim_regency` + label BPS Statistics Table 2026-11-05 | **APPROVED** (D1/D2, 2026-12-07) — tabel **metadata**, bukan fact; **tanpa kode wilayah baru**; kandidat & Papua `join_eligible=false` |
| — | `dim_geo` | level × kode/nama | `dim_geography`, `dim_province`, `dim_regency`, `dim_district` | Konform |
| — | `dim_period` | period_type × period | `dim_period` + turunan | Konform |

**`dim_wilayah_successor` (D1, APPROVED 2026-12-07)** — metadata suksesor **berbasis nama**, 3 baris
kandidat/metadata: `Pasangkayu`←`Mamuju Utara` (kode lama 7605, **kandidat**),
`Kepulauan Tanimbar`←`Maluku Tenggara Barat` (8101, **kandidat**), `Toba`←`Toba Samosir` (1206,
metadata-murni). Struktur kolom:
`(nama_baru, nama_lama, kode_lama, jenis_perubahan, confidence, bukti_sumber,
cakupan_tidak_terdefinisi, status_terpetakan, join_eligible, dampak_join)`.
Tabel ini **tidak membuat kode wilayah baru** dan **tidak memetakan** baris backlog ke kode lama —
hanya melacak perubahan nama pada kode yang sama. Kedua kandidat `join_eligible=false`
(bukti cakupan kode tidak ada). **D1-e**: 26 entri Papua `jenis_perubahan='ganti_kode'`,
`join_eligible=false` — **perubahan kode tidak otomatis berarti pemetaan**
(`docs/gold_human_decision_review.md` §1.3).

**`gold_supply_project_latest` (D3, APPROVED 2026-12-07)** — tabel inti latest-state dengan grain **proyek**
(bukan wilayah × `state_year`), sumber Silver `fact_supply_project_latest` (34.470 baris,
33.870 **nama** proyek distinct; 34.470 kombinasi unik). Wajib `metric_basis='latest_recorded_state_not_stock'`
(kolom **turunan Gold** — Silver tabel proyek tidak punya `metric_basis`; Silver memakai
`'latest_recorded_state'` pada tabel agregat),
`is_stock_snapshot=false`, `state_as_of`, `age_months`, `is_stale`, dan jejak ke
`fact_supply_event`. Tabel snapshot per wilayah dari SUP-002/SUP-003 **belum** masuk inventaris ini
karena SUP-002/SUP-003 belum masuk Silver — status **OPEN** (D3b).

**Refinement atas usulan F (`gold_supply_context`):** usulan F tidak bisa satu tabel. Silver
menyediakan **tiga grain yang tidak kompatibel** (event per bulan, latest-state per wilayah,
latest-state per pengembang) dengan **dua semantik basis** (`event_sum_not_stock` vs
`latest_recorded_state`). Satu tabel memaksa pencampur makna. Karena itu usulan F dipecah
menjadi F1–F5 dengan `metric_basis` dipertahankan sebagai kolom wajib.

Rincian kontrak lengkap ada di `docs/gold_data_contracts.md`.

---

## 6. Pemisahan Model Harga: BI IHPR vs BPS IHPP

Keduanya **tidak boleh** masuk satu sumbu indeks.

| Aspek | BI IHPR (SHPR Pasar Primer) | BPS IHPP |
|---|---|---|
| Konstruktor | Bank Indonesia | BPS |
| Basis indeks | **2018 = 100** (terverifikasi di Silver, semua baris) | **Maret 2019 = 100** |
| Frekuensi | Triwulanan | Tahunan sejak 2020 |
| Cakupan geografis | 17 kota + agregat | 58 kab/kota di 36 provinsi (PDF, belum diekstraksi) |
| Segmen | Primer (IHPR Primer) | Residential / apartment / all property |
| Bobot agunan | — | berubah 2018 → 2022 pada 2023 |
| Status di Silver | Ada (`fact_price_index`, `fact_price_growth`) | **Tidak ada** |

Aturan yang dikunci di desain:
1. `base_year`, `index_type`, `market_segment`, `vintage`, `source_institution` **wajib ada** di
   `gold_price_index` dan tidak boleh default/hilang.
2. **Tidak ada rescaling IHPR↔IHPP** di Gold v1. Jika IHPP perlu, itu tabel terpisah
   (`gold_price_index_bps_ihpp`) dengan `index_constructor='BPS'`, `base_period='Maret 2019=100'`,
   `frequency='annual'` — bukan baris di `gold_price_index`.
3. **Dasar 2002=100 hanya muncul sebagai artefak**, yaitu nilai pertumbuhan yang dipublikasikan BI
   untuk **Samarinda 2022Q3** masih dihitung pada basis 2002=100 sementara indeksnya sudah 2018=100.
   Artefak ini tidak boleh "dibenerkan" dengan rescale; harus **ditandai**.
4. `gold_price_index` **tidak boleh** direbas ke 2018=100 kecuali `base_year` sumber = 2018 — yang
   berlaku untuk semua baris sekarang, jadi aturan ini aman secara operasional.

---

## 7. Strategi Geografi

### 7.1 Aturan
- Kode yang dipakai hanya dari `dim_geography` dengan `validation_status='verified'`
  (national `99`, 38 provinsi, 514 kabupaten/kota). **Tidak ada kode kecamatan yang dikarang.**
- `geography_code` NULL pada fact → `is_official_code = false`, `join_eligible = false`.
- Baris `unmatched` / `ambiguous_multi_region` **tetap ada** di fact dengan
  `geography_match_status` dan `geography_name_raw`, tapi **tidak boleh** dipakai di join standar.
- Semua baris tidak terpetakan juga ditulis ke `gold_geography_exceptions` (Q) agar bisa ditelusuri.

### 7.2 Pemetaan ulang yang harus dilakukan di Gold (bukan di Silver)
Silver hanya menempelkan kode pada sebagian baris karena pencocokan nama gagal (D4, dan
`condition` 950 NULL). Gold **menerapkan normalisasi nama** sebagai proses terpisah:

```
kunci = lower(trim(nama))
      → buang prefiks "kab.", "kabupaten kota", "kota", "city", "kotamadya"
      → ganti non [a-z0-9] dengan spasi → trim
```

Hasil terverifikasi terhadap Silver:

**[REVISI v2] Cara hitung berubah.** Silver v2 tidak lagi perlu join berbasis nama: `geography_code`
dan `geography_level` sudah dibawa dari `kode_mentah` (kunci payload BPS) dan diverifikasi ke
`dim_geography`. Tabel di bawah tetap berlaku sebagai **baseline v1**, bukan angka v2/v3. Untuk
tabel backlog berlaku aturan khusus di **§7.4** (tetap berbasis nama).

| Fact | Baris wilayah | Resolve ke `dim_regency` | Resolve ke `dim_province` | Ambigu (keduanya) |
|---|---|---|---|---|
| `fact_socioeconomic` | 668 | **571** | 115 | 18 |
| `fact_housing_condition` | 1.172 | **1.136** | 51 | 16 |
| `fact_housing_backlog` | 2.214 | **2.170** | 24 | 24 |

Tiga aturan untuk hasil ini:
1. **[v2] Tipe entitas TIDAK lagi diturunkan dari hasil join nama** — Silver v2 sudah membawa
   `geography_level` + `geography_code` dari `kode_mentah`. Gold cukup memverifikasi
   `geography_code ∈ dim_geography` (sudah dicek di validator Silver: 0 baris tidak cocok).
   Sisa yang belum punya kode (backlog tanpa kode wilayah) tetap karantina.
2. **Kunci yang cocok ke >1 kandidat tidak dipilih diam-diam** → masuk karantina dengan
   `ambiguity_reason='multiple_regency_candidates'` (18/16/24 baris).
3. **[v2] Nama kanonik** = `matched_official_name` Silver (diisi dari `dim_regency.regency_name` /
   `dim_province.province_name`), bukan nama mentah sumber.

### 7.3 Batas keras
- **Kecamatan tidak dapat di-join.** `district_code` NULL 100%. `dim_district` hanya berguna untuk
  label (`district_name`, `regency_name_tapera`, `province_name_tapera`) dan untuk konten
  "kecamatan" pada baris Tapera. Apapun yang butuh angka per kecamatan harus punya kode
  resmi BPS lebih dulu — perlu keputusan manusia (§10, D-3).
- **26 nama kabupaten/kota ternormalisasi duplikat** di `dim_regency` (514 kode → 488 kunci)
  → join berbasis nama ke `dim_regency` **tidak boleh dipakai**; join harus berbasis kode.
  Setelah normalisasi, 24 baris backlog/condition/socio ambigu terdeteksi.

### 7.4 Aturan khusus tabel backlog (nama, bukan kode) — D1/D2, status APPROVED

Aturan berikut mengikat tabel `gold_housing_backlog` dan sudah disetujui manusia
(status **APPROVED 2026-12-07**; lihat §0b.1):

1. **Tabel backlog tetap berbasis nama.** `fact_housing_backlog` dibangun dari PDF Statistik
   Perumahan 2026 yang tidak memuat kode wilayah. Gold **tidak** menurunkan kode wilayah dari
   nama untuk tabel ini, dan tidak boleh memaksa baris ke kode yang tidak pasti.
2. **`Pasangkayu` TIDAK dipetakan ke 7605.** Bukti: BPS sendiri menaruh Pasangkayu di blok
   provinsi **76 (Sulawesi Barat)** pada kode 7605 (`7605 Mamuju Utara / Pasangkayu` di payload
   BPS Statistics Table 2026-11-05); blok 62 (Kalimantan Tengah) **tidak memuat** Pasangkayu;
   Tapera SUP-001 juga menaruh `KAB PASANGKAYU` di `SULAWESI BARAT`. Klaim lama "Pasangkayu =
   Kalimantan Tengah" **dibatalkan** (`docs/gold_open_decisions.md` §1.0). Alasan penolakan
   pemetaan **bukan** "provinsinya salah", melainkan: **cakupan nilai 7605 tidak terdefinisi di
   sumber** — BPS hanya menulis label gabungan `Mamuju Utara / Pasangkayu`, sehingga memetakan
   PDF `Kab. Pasangkayu` ke 7605 berarti **mengasumsikan kesamaan populasi yang tidak
   didokumentasikan sumber**.
3. **`Kepulauan Tanimbar` TIDAK dipetakan ke 8101.** Tidak ada kontradiksi provinsi (8101 di blok
   81 `MALUKU` pada kedua vintage; Tapera menaruh `KAB KEPULAUAN TANIMBAR` di `MALUKU`), tetapi
   masalahnya tetap **perubahan cakupan entitas** — sumber tidak menyatakan apakah nilai 8101
   mencakup entitas lama, baru, atau keduanya.
4. **Baris yang belum terpetakan tetap unresolved**, dengan kontrak berikut:
   - `geography_code` = **NULL**
   - `geography_status` = `unmapped_vintage_2026_renamed`
   - `is_official_code` = `false`
   - `join_eligible` = `false`
   - masuk `gold_geography_exceptions` dengan `exception_category='unmapped_vintage_2026_renamed'`
5. **Relasi suksesor hanya metadata berbasis nama.** `dim_wilayah_successor` mencatat
   perubahan nama pada kode yang sama (`Pasangkayu`←`Mamuju Utara`/7605,
   `Kepulauan Tanimbar`←`Maluku Tenggara Barat`/8101, `Toba`←`Toba Samosir`/1206). Relasi ini
   **tidak** dipakai untuk mengisi `geography_code` baris backlog, **tidak** menghasilkan kode
   wilayah baru, dan `kode_lama` di sana tidak boleh diperlakukan sebagai kode baris fact.
6. **Dampak terukur (Silver v3):** 8 baris backlog tanpa kode untuk 2 wilayah struktural
   (2 wilayah × 2 tipe × 2 tahun) + 28 baris label PDF terpotong
   (`exception_category='unmapped_truncated_source_label'`) = 36 baris tanpa `geography_code`.
7. **Nama status masih menunggu persetujuan:** `unmapped_vintage_2026_renamed` (rekomendasi
   recheck 2026-11-18) vs `unmapped_post_2026_split` (nama lama).
8. **Tambahan audit pra-freeze 2026-11-18** (`docs/gold_pre_freeze_audit.md` §1) dan
   **revisi tinjauan manusia 2026-11-18** (`docs/gold_human_decision_review.md` §1):
   `Pasangkayu` dan `Kepulauan Tanimbar` **tetap kandidat** (`join_eligible=false`) — BPS memberi label gabungan
   pada 7605/8101 dan tidak ada kode terpisah untuk nama baru di blok 76/81 → bukti cakupan kode
   tidak ada; (b) `Toba` tidak muncul di sumber nilai (PDF memakai `Kab. Toba Samosir` → 1206 dan
   `Kab. Samosir` → 1217) → baris metadata-murni; (c) **26 entri Papua** memakai kode berbeda
   antar-vintage (master v1 vs BPS 2026-11-05) — belum tercakup tabel suksesor 3 baris → item
   terbuka **D1-e** (dampak saat ini nol: kode baru tanpa baris data, Silver konsisten master v1).

---

## 8. Efektivitas Pipeline & Orde Bangun

Urutannya penting karena fact Gold tidak boleh dibangun sebelum `dim_geo` siap.
Gerbang persetujuan per fase (§0b.1) sudah terpenuhi: Fase 1 butuh **D1**, Fase 2 butuh
**D1 + D4**, Fase 3 butuh **D1 + D2**, Fase 4 butuh **D1 + D3** — semuanya **APPROVED**
(2026-12-07). Langkah 1b, 5 sebagian, dan 8b sudah dieksekusi.

| Langkah | Keluaran | Prasyarat | Pemeriksaan yang dijalankan |
|---|---|---|---|
| 1 | `dim_geo` | Silver dims | kode unik per (level, kode); `join_eligible` benar; tidak ada kode karangan |
| 1b | `dim_wilayah_successor` (D1, **APPROVED**) | 1, Silver dims | 3 baris kandidat/metadata (`Pasangkayu`←7605, `Kepulauan Tanimbar`←8101, `Toba`←1206) + 26 baris D1-e `ganti_kode`; `join_eligible=true` **0 baris**; `kode_lama` **tidak** dipakai mengisi `geography_code` fact; tidak ada kode wilayah baru |
| 2 | `dim_period` (unified) | Silver `dim_period` | period unik; `period_type` konsisten |
| 3 | `gold_price_index` | 1 | base_year/vintage dipertahankan; tidak ada seri agregat yang'di-join sebagai wilayah |
| 4 | `gold_price_growth` | 1, 3 | flag anomali Samarinda terpasang (`anomaly_rebase_2002_2018`) — **dihitung algoritma** (rekomputasi dari indeks, ambang 0,05 pp, validator qoq **dan** yoy); 16 baris `is_forecasting_eligible=false`; fragmen dikuarantin |
| 5 | `gold_housing_backlog` | 1, 1b | cakupan **514/514 per tipe** + `coverage_denominator`/`coverage_note` (wajib memuat kalimat "21 baris wilayah sumber menghasilkan 36 baris fact dengan kedua kolom NULL, atau 72 sel kosong."); 36 baris NULL tetap NULL dengan status sel (bukan 0); 8 baris struktural `geography_code` NULL + `geography_status='unmapped_vintage_2026_renamed'`; 28 baris label terpotong dikarantina; tidak ada baris 'Indonesia' sebagai provinsi |
| 6 | `gold_housing_condition` | 1 | tipe entitas diturunkan ulang; 3 baris settlement_type dipisah |
| 7 | `gold_socioeconomic` | 1 | tipe entitas diturunkan ulang; 2 indikator tidak digabung |
| 8 | `gold_supply_project_event` | 1, 2 | bulan dipulihkan dari `event_id` (0 mismatch); `supply_event_key` surrogate **unik** (274.825/274.825), `event_id` bukan PK, `duplicate_class` terisi pada 6 baris, **tidak ada baris dihapus/digabung**; `metric_basis='event_sum_not_stock'` |
| 8b | `gold_supply_project_latest` (D3, **APPROVED**) | 8 | grain = proyek; `is_stock_snapshot=false`; `metric_basis='latest_recorded_state_not_stock'`; `state_as_of` terisi; `age_months`/`is_stale` terisi; **tidak** ada penjumlahan event yang dipresentasikan sebagai stok |
| 9 | `gold_supply_province_monthly` | 8 | tidak dijumlahkan lintas bulan; `metric_basis` dipertahankan |
| 10 | `gold_supply_*_latest` | 8, 8b | `state_as_of` dipulihkan; `state_year` diturunkan, bukan NULL; `state_year` dibaca sebagai kohort pembaruan, bukan sumbu waktu |
| 11 | `gold_geography_exceptions` | 2–10 | semua baris karantina ada dan bisa ditelusuri balik; 2 kategori baru `unmapped_vintage_2026_renamed` & `unmapped_truncated_source_label` |

---

## 9. Metrik yang TIDAK BOLEH Dihitung secara Bertanggung Jawab

Spesifikasi berikut **tidak boleh** muncul sebagai KPI di dashboard mana pun:

1. **Harga properti absolut (Rp/m², Rp/unit)** — tidak ada satu pun sumber yang punya harga level.
   Indeks ≠ harga. `index_value=105,24` tidak berarti "harga 105,24".
2. **Stok perumahan belum terjual** (nasional/provinsi/kabupaten) — Tapera adalah rekaman status
   administratif. `Σ total_units_recorded = 3.390.013` adalah **jumlah rekaman**, bukan stok.
   Setiap tabel Tapera wajib `is_stock_snapshot=false` dan
   `metric_class='administrative_status_record'`.
3. **Snapshot stok historis** — tidak ada `unit_id`; status yang berubah dihitung ulang tiap bulan.
4. **"Stok tersedia" historis** — `Komersil-Tersedia` hanya pada state terakhir yang tercatat per
   proyek, bukan stok kumulatif. **State terakhir yang tercatat bukan snapshot stok**: tabel
   latest-state wajib `metric_basis='latest_recorded_state_not_stock'`, `is_stock_snapshot=false`,
   dan `state_year` = tahun pembaruan terakhir (**kohort pembaruan, bukan waktu stok**). Nama
   tabel/kolom Gold tidak boleh memuat kata "stok" atau "supply tersedia".
5. **Backlog dalam satuan unit** — BPS backlog berunit **rumah tangga** (`ribu rumah tangga`),
   Tapera berunit **unit**. Konversi tidak sah.
6. **Backlog triwulanan** — BPS backlog tahunan (2025, 2026). Konversi ke triwulan berarti interpolasi
   yang tidak didukung sumber.
7. **Perbandingan indeks IHPR vs IHPP** dalam satu grafik/sumbu — konstruktor, basis, frekuensi berbeda.
8. **Tren "GABUNGAN 18 KOTA" lintas vintage** — komposisi agregat berubah (16 vs 18 kota) dan
   label pecahan (D2) membuat seri tidak konsisten.
9. **Nilaiilometer harga per kecamatan** — tidak ada indeks tingkat kecamatan.
10. **Rasio permintaan-vs-pasokan lintas sumber** (backlog BPS ÷ unit Tapera) — satuan dan semantik tidak kompatibel.
11. **Indeks harga nasional dari 2002=100** — tidak ada seri ber-basis 2002 di Silver; artefak
    2002=100 hanya muncul pada pertumbuhan Samarinda 2022Q3.
12. **IHPP per kabupaten/kota** — JSON BPS yang tersedia hanya nasional/tahun 2025; tabel per
    kab/kota ada di PDF yang belum diekstraksi.
13. **Pencampuran satuan backlog (rumah tangga) dengan unit Tapera dalam satu metrik** — jumlah
    rumah tangga backlog **tidak boleh** dijumlahkan, dikurangi, atau dibandingkan dengan unit
    Tapera, dan tidak boleh dinormalisasi satu sama lain. Kedua sumber mengukur entitas berbeda
    (`ribu rumah tangga` vs `unit`) dengan cakupan dan semantik berbeda.
14. **Penjumlahan event Tapera sebagai stok** — `Σ event_*` pada tabel bulanan
    (`metric_basis='event_sum_not_stock'`) adalah jumlah rekaman administratif per bulan; unit
    yang sama bisa terhitung lebih dari sekali pada event berbeda. Angka tersebut tidak boleh
    muncul sebagai KPI stok di dashboard mana pun.
15. **Nilai sumber backlog yang kosong diperlakukan sebagai 0** — 36 baris fact Silver dengan
    nilai NULL (21 baris wilayah sumber dengan celah nilai) **bukan** nol; menjumlahkannya
    tanpa filter `value_pct_status`/`households_thousand_status` menghasilkan angka yang salah.

---

## 10. Keputusan yang Belum Terselesaikan (perlu persetujuan manusia)

Nomor **D-n** dipakai sebagai referensi lintas dokumen. Kolom **Status** memakai legenda yang sama
dengan §0: **APPROVED** (sudah disetujui manusia) · **PROPOSED** (rekomendasi, **belum** disetujui) ·
**OPEN** (bukti belum cukup). Baris berstatus APPROVED **sudah ditutup** — sisanya masih menunggu
persetujuan manusia. Keputusan D1–D4 (§0b.1) memakai penomoran terpisah.

| ID | Status | Keputusan | Opsi | Dampak / rekomendasi |
|---|---|---|---|---|
| **D-1** | **APPROVED** | Cara menangani kolom `bulan`/`state_as_of` korup di Silver (D1) | (a) Perbaiki Silver lalu bangun Gold; (b) Gold pulihkan sendiri dari `event_id`/`state_as_of` Silver; (c) Gold pulihkan dari `event_id` **dan** tandai `month_recovery_method='from_event_id'` | **STATUS v2: (a) SELESAI** — Silver v2 menyimpan `bulan`/`state_as_of` sebagai teks `YYYY-MM` (nilai mentah sumber tetap di `bulan_source_date`); validator Silver memverifikasi `event_id` = `bulan` pada 274.825/274.825 baris. Gold tidak perlu recovery |
| **D-2** | **APPROVED** | Perlakuan atas 3 label pecahan di `fact_price_growth` (D2) | (a) Kuarantin total (112/144 baris); (b) Gabungkan jadi satu seri dengan 4 tipe bangunan; (c) Gabungkan ke `JABODEBEK-BANTEN` | **STATUS v2: (b) SELESAI di Silver** — parser TABEL 3 kini block-wise: 3 label digabung ke satu seri kanonik `GABUNGAN 18 KOTA` (nama header blok), label baris sumber disimpan di `area_label_variant`/`area_label_source`. 4.864 baris → 4.864 baris (tanpa kehilangan); (c) tetap ditolak karena nilainya berbeda dari `JABODEBEK-BANTEN` |
| **D-3** | **OPEN** | Kode kecamatan | (a) Tidak ada join kecamatan sama sekali; (b) Akses Kemendagri/BPS untuk kode resmi; (c) Kunci komposit `province_code+regency_code+district_name` (non-official, tidak boleh dipakai sebagai "kode") | **Rekomendasi: (a)** untuk Gold v1; (b) adalah jalur satu-satunya menuju analisis tingkat kecamatan. `district_code` NULL 100% (2.682/2.682) tanpa kode resmi BPS, opsi (c) tidak sah sebagai "kode" |
| **D-4** | **APPROVED** | National aggregate `GABUNGAN 18 KOTA` → `geography_code='99'` (D3) | (a) Gold override ke NULL + `is_official_code=false`; (b) biarkan; (c) Silver diperbaiki | **STATUS v2: (c) SELESAI** — Silver v2 memetakan `GABUNGAN 18 KOTA` ke `geography_code=NULL`, `geography_level='aggregate_group'`, `validation_status='non_geographic_aggregate'`. Gold cukup menandai `is_official_code=false` + `aggregate_group=true` |
| **D-5** | **APPROVED** | `NASIONAL` di `fact_price_index` yang tidak punya `geography_code` | (a) Gold tempelkan `99` dari `dim_geography`; (b) biarkan NULL dengan `geography_level='national'` | **STATUS v2: (a) SELESAI** — Silver v2 memetakan `NASIONAL` ke `geography_code='99'`, `geography_level='national'` (verifikasi `dim_geography` national `99` = `verified`) |
| **D-6** | **APPROVED** (2026-12-07) | Cakupan backlog (angka lama "494 vs 509" **obsolet** — D5) | (a) Satu tabel dengan kolom `coverage_note` per tipe; (b) Dua tabel terpisah `gold_housing_backlog_1` / `_2`; (c) saling diinner-join (hanya wilayah yang punya keduanya) | **Rekomendasi: (a)** — satu tabel + `backlog_type` + kolom cakupan menjaga sinkronisasi. **Angka terkini (Silver v3):** kedua tipe cakupan **514/514 wilayah** (identik); sisanya adalah **21 baris wilayah sumber dengan celah nilai** (15 tanpa nilai + 6 parsial) → **36 baris fact NULL** (18 per tahun, semua `backlog_1`), plus **28 baris karantina label terpotong**. Opsi (c) membuang 21 baris wilayah dengan celah nilai → tidak sahih |
| **D-7** | **APPROVED** (2026-12-07) | 28 baris karantina label terpotong (`Kab. Bolaang Mongondow` ×4, `Kab. Ogan Komering Ulu` ×3 → 7 wilayah per tipe) | (a) Publikasikan 514/514 dengan `coverage_denominator=514` + `coverage_note`; (b) Ambil sisanya lewat API BPS (butuh API key); (c) Manual QA | **Rekomendasi: (a) untuk v1 + (b) sebagai follow-up** — baris tetap karantina, **tidak dipaksakan** ke kode yang tidak pasti; 28 baris masuk `gold_geography_exceptions` dengan `exception_category='unmapped_truncated_source_label'` |
| **D-8** | **APPROVED** | Traktir nama `Kab. X NA NA` | (a) Karantina sebagai `unparseable_source_label`; (b) Cocokkan ke `dim_regency` via daftar eksplisit | **STATUS v2: (b) DITERAPKAN** — 6 nama `Kab. X NA NA` diperbaiki ke nama wilayah sebenarnya (temuannya: `Bojonegoro`, `Malaka`, `Kapuas Hulu`, `Konawe Kepulauan`, `Pegunungan Arfak`, `Pegunungan Bintang`), teks mentah tetap di `geography_name_source`. **[v3]** `qc_flag='source_label_repaired'` kini **0 baris** (v2: 12 baris) — label sudah bersih |
| **D-9** | **APPROVED** (untuk tabel BPS) | Normalisasi nama Silver (D4 + 950 NULL di condition) | (a) Gold melakukan normalisasi dan **menaikkan** `match_quality`; (b) Silver diperbaiki lalu Gold hanya menempel kode | **STATUS v2: (b) SELESAI untuk tabel BPS** — level + kode diturunkan dari `kode_mentah` (bukan nama), `matched_official_name` diambil dari `dim_geography`. Sisa: tabel backlog (PDF, tanpa kode) masih berbasis nama → 2 label terpotong dikarantina (28 baris) + 2 wilayah tanpa kode di master (lihat §7.4) |
| **D-10** | **APPROVED** (2026-11-17) | BPS IHPP | (a) Tidak masuk Gold v1; (b) Ekstrak PDF `bps_ihpp_2025.pdf` untuk tabel per kab/kota; (c) Terapkan JSON nasional 2025 sebagai konteks nasional | **KEPUTUSAN MANUSIA 2026-11-17: (a)** — IHPP **tidak** dimasukkan ke Silver/Gold v1 dan didokumentasikan sebagai **limitasi eksplisit** (tabel IHPP terekstraksi ada di `data/processed/bps_tables/` tetapi tidak dipakai; 1 titik waktu 2025, tanpa dimensi wilayah) |
| **D-11** | **APPROVED** (2026-12-07) | `carried_forward` (417 baris index, 184 growth) | (a) Pertahankan nilai, tandai `qc_flag`; (b) Exclude dari agregasi; (c) Interpolasi | **Rekomendasi: (a)** — nilai BI yang berulang adalah data apa adanya, bukan error; (c) memalsukan data |
| **D-12** | **APPROVED** (2026-12-07) | Definisi "kabupaten/kota" untuk tabel backlog | (a) Pakai `dim_regency` (514 entri, kode resmi); (b) Pakai 514 baris tabel BPS langsung | **Rekomendasi: (a)** — `dim_regency` adalah spine kode resmi yang sudah diverifikasi |
| **D-13** | **APPROVED** (2026-12-07) | Garis waktu untuk dashboard publik | (a) Tampilkan `vintage` sebagai filter eksplisit; (b) Tampilkan hanya vintage terbaru; (c) Tampilkan revisi (vintage lama vs baru) berdampingan | **Rekomendasi: (a)** — vintage adalah informasi metodologis, menyembunyikannya berisiko menyesatkan |
| **D-14** | **PROPOSED** | Cakupan tabel `gold_supply_project_event` (274.825 baris) | (a) Simpan penuh di Gold; (b) Simpan ringkasan bulanan saja | **Rekomendasi: (b) untuk dashboard, (a) untuk analitik** — tabel event penuh masuk Gold sebagai `gold_supply_project_event`, dashboard consume `gold_supply_province_monthly`. Grain tabel inti latest-state = **proyek** (`gold_supply_project_latest`, D3, **APPROVED 2026-12-07**) |

---

## 11. Bukti Rekonsiliasi (angka yang harus cocok setelah Gold dibangun)

| Pemeriksaan | Nilai Silver | Nilai Gold yang diharapkan |
|---|---|---|
| `Σ total_units_recorded` Tapera | 3.390.013 | 3.390.013 (atau 3.390.013 + 6 baris duplikat event_id bila tidak di-dedup) |
| `Σ event_*` `gold_supply_type_monthly` | 3.390.013 | 3.390.013 |
| `Σ event_*` `gold_supply_province_monthly` | 3.386.479 | 3.386.479 (selisih 3.534 dari 284 baris `regency_code` NULL) |
| Baris `gold_price_index` | 2.680 | 2.680 (tanpa filter) |
| Baris `gold_price_growth` | 4.864 | **4.864 (v2)** — fragmen sudah digabung jadi 1 seri di Silver, tidak ada pengurangan; karantina fragmen tidak lagi berlaku |
| Baris `gold_housing_backlog` | **2.212 (v3)** | **2.212** — (514 + 39) × 2 tipe × 2 tahun; v2 = 2.182 (30 baris `backlog_1` hilang), v1 = 2.162 (20 baris hilang karena dedup `NULL geography_code` mengcollapse baris berlabel terpotong) |
| Baris `gold_housing_backlog` dengan `value_pct` NULL | 36 | **36** (18 untuk 2025 + 18 untuk 2026; semua `backlog_1`) |
| Baris `gold_housing_backlog` dengan `households_thousand` NULL | 36 | **36** (18 per tahun; semua `backlog_1`) |
| Baris wilayah sumber backlog dengan celah nilai | 21 | **21** (15 wilayah tanpa nilai + 6 parsial) — level sumber, bukan level fact |
| Baris karantina label terpotong (`ambiguous_truncated_source_name`) | 28 | **28** (`Kab. Bolaang Mongondow` ×4 + `Kab. Ogan Komering Ulu` ×3 wilayah, ×2 tipe ×2 tahun) |
| Baris `gold_housing_backlog` tanpa `geography_code` | 36 | **36** = 8 struktural (Pasangkayu + Kepulauan Tanimbar) + 28 label terpotong |
| Cakupan wilayah backlog per `backlog_type` | 514 / 514 (kedua tipe) | **514 / 514** per tipe + `coverage_denominator=514`; 39 baris provinsi per tipe (38 provinsi + 1 `Indonesia`) |
| `qc_flag='source_value_missing'` pada backlog | 36 | **36**, dengan `value_pct_status`/`households_thousand_status` terisi |
| Baris `gold_supply_project_latest` | 34.470 (33.870 nama proyek distinct) | 34.470 (34.470 kombinasi unik) — grain proyek |
| Baris `gold_housing_condition` | 1.148 | 1.148 |
| Baris `gold_socioeconomic` | 623 | 623 |
| Baris `gold_supply_project_event` | 274.825 | 274.819 (setelah 6 baris duplikat `event_id` dedup, bila diputuskan) |
| Baris `gold_supply_province_latest` | 287 (v2) | 287 (v1 = 51; v2 menambahkan dimensi `state_year`) |
| Baris `gold_supply_regency_latest` | 2.014 (v2) | 2.014 (v1 = 483; v2 menambahkan dimensi `state_year`) |
| Baris `gold_supply_developer_latest` | 15.096 | 15.090 (setelah 6 grup dobel ditangani) |
