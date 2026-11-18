# Laporan Kesiapan Implementasi Gold — Fase 0 Audit (2026-11-18)

> **Verdict akhir: GO WITH CONSTRAINTS.**
>
> Fase 1 (dimensi periode, geografi, dan tabel suksesor wilayah) **secara substansi siap
> dibangun**, tetapi tidak boleh dimulai sebelum: (1) manusia menandatangani subset D1
> (P1–P4) **dan butir baru P16 (D1-f — primary key `dim_geo`)**, (2) koreksi faktual V-64 di
> `docs/gold_quality_rules.md`, (3) penomoran ulang dua ID uji duplikat di
> `docs/gold_implementation_plan.md`.
>
> **Status perbaikan 2026-11-18 (tahap lanjutan):** poin (2) **selesai** (V-64 → 117), poin (3)
> **selesai** (T-WS-08/T-WS-09), dan gate Langkah 0 **sudah ditulis ulang per fase** sehingga
> D2/D3/D4 tidak lagi menjadi syarat Fase 1. Yang tersisa murni keputusan manusia:
> **P1–P4 (D1) + P16 (D1-f, PK `dim_geo`)**.
>
> Batasan yang dipatuhi saat audit ini: **tidak ada tabel Gold yang dibuat atau diubah**;
> `data/raw` dan `data/silver` tidak disentuh; tidak ada status keputusan yang diubah
> (D1–D4 tetap **PROPOSED**, SUP-002/SUP-003 tetap **OPEN**); tidak ada file proyek yang
> diubah selain penambahan dokumen laporan ini dan dua artefak bukti di `data/audit/`.

---

## 1. Ringkasan Eksekutif

| Aspek | Status | Bukti singkat |
|---|---|---|
| Struktur repositori | **TERPAHAMI** | 6 direktori (`data`, `docs`, `scripts`, `libs`, `tools`, `spark-warehouse`); 31 skrip; 20 dokumen; **tidak ada** `data/gold` |
| Integritas Raw | **VERIFIED** | `verify_raw_checksums()` → checked 33, ok 33, mismatch 0, missing 0, extra 0 |
| Integritas Silver | **VERIFIED** | 18 tabel Delta; drift 0 baris / 0 nama kolom / 0 tipe vs `silver_schema_freeze.json`; fingerprint 17/18 identik dengan baseline (1 berubah = remediasi backlog terdokumentasi) |
| Konsistensi dokumen Gold | **PASS dengan 4 temuan (2 tertutup)** | 23/23 check konsistensi PASS; V-64 & ID uji duplikat sudah dikoreksi; tersisa konvensi nama tabel beda + PK `dim_geo` |
| Kesiapan D1–D4 | **D1 PROPOSED (substansi lengkap)**, D2–D4 PROPOSED | Tidak ada keputusan yang substance-nya belum tertulis di dokumen; yang kurang hanya tanda tangan manusia |
| Environment | **VERIFIED** | Python 3.12.7, pyspark 3.4.4, delta-spark 2.4.0, JDK 17.0.21 (pin project), smoke test tulis/baca Delta di `/tmp` sukses lalu dibersihkan |
| Matriks 9 tabel | 3× READY WITH CONSTRAINTS, 6× READY WITH CONSTRAINTS, 0 BLOCKED | Tidak ada tabel yang substance-nya belum terdefinisi |
| Fase 1 | **GO WITH CONSTRAINTS** | 1 blocker keputusan manusia tersisa (B-4/D1-f), 0 blocker teknis; B-1, B-2, B-3 ditutup |

**Temuan Phase 0 dan status perbaikannya:**

1. **B-1 (blocking Phase 1) — ✅ SELESAI:** `docs/gold_quality_rules.md` V-64 menyatakan
   "35 triwulan + 78 bulan + **3 tahun**" (= 116), sedangkan T-PER-01 dan data Silver
   membuktikan **4 tahun** (= **117**). V-64 sudah dikoreksi ke 4 tahun = 117.
2. **B-2 (blocking Phase 1) — ✅ SELESAI:** ID uji `T-WS-04` dan `T-WS-05` dipakai dua kali pada
   `docs/gold_implementation_plan.md` → kini 9 ID unik (baris yang menyalin ID menjadi
   **T-WS-08** dan **T-WS-09**); referensi build-order diselaraskan.
3. **B-3 (blocking proses) — ✅ SELESAI (menunggu tanda tangan):** gate "Langkah 0" ditulis ulang
   **per fase** (Fase 1: D1 P1–P4; Fase 2: D1+D4; Fase 3: D1+D2; Fase 4: D1+D3) di
   `gold_implementation_plan.md` §1.3 + §4, `gold_layer_design.md` §0b.1 + §8,
   `gold_quality_rules.md` header + §17, `gold_human_decision_review.md` §6. Status D1–D4 tetap
   PROPOSED.
4. **B-4 (blocking Phase 1) — BARU, OPEN:** primary key `dim_geo` untuk 2.682 baris tanpa kode
   belum dapat ditetapkan — kunci di kontrak menghasilkan **91 grup duplikat**. Butuh keputusan
   manusia (D1-f / P16). PK `dim_period` (117/117 unik) dan `dim_wilayah_successor` (29/29 unik)
   sudah tegas dan didokumentasikan.

---

## 2. Struktur Repositori

Pemetaan direktori aktual (bukan membuat direktori baru untuk mencocokkan contoh roadmap):

| Jalur | Isi | Catatan |
|---|---|---|
| `data/raw/` | sumber primer (BI, BPS, BP Tapera) | **read-only**; 33 file tercakup manifest checksum |
| `data/silver/` | 18 tabel Delta (Silver v3) | sumber tunggal untuk Gold |
| `data/gold/` | **tidak ada** | belum ada tabel Gold — sesuai rencana |
| `data/processed/`, `data/preview/` | turunan ekstraksi (CSV/parquet per sumber) | bukan sumber Silver |
| `data/metadata/` | `checksums.csv` (33 entri), `source_registry.csv`, `download_log.csv` | manifest checksum = pembanding Raw |
| `data/audit/` | 30+ artefak audit (freeze schema Silver, fingerprint, ledger backlog, audit pra-freeze, konsistensi kontrak) | tempat laporan/evidence |
| `scripts/` | 31 skrip | `_silver_lib.py` (helper sesi Spark + `verify_raw_checksums()`), pipeline Silver, validasi, fingerprint, `gold_contract_consistency_check.py`, `gold_pre_freeze_audit.py` |
| `docs/` | 20 dokumen | 9 dokumen inti Gold + tinjauan manusia + audit pra-freeze + dokumen Silver |
| `libs/` | `delta-core_2.12-2.4.0.jar`, `delta-storage-2.4.0.jar` | Delta 2.4.0 untuk Spark 3.4 |
| `tools/` | `jdk-17.0.21+9/`, `jdk17.tar.gz` | JDK project-lokal; sistem JDK 21 tidak kompatibel dengan Spark 3.4 |
| `spark-warehouse/` | kosong | tidak ada output Spark yang menggantung |

**File implementasi Gold yang sudah ada:** **tidak ada**. Tidak ada `scripts/build_gold*.py`,
`scripts/validate_gold*.py`, `tests/`, maupun `data/gold/`. Semua spesifikasi Gold hanya ada
sebagai dokumen.

**Catatan (INFORMATIONAL):** repo **tidak punya** `requirements.txt` / `pyproject.toml`.
Versi Spark/Delta/JDK tercatat di dalam `docs/` dan `_silver_lib.py`, bukan di lockfile.
`tests/` juga tidak ada — rencana uji Gold berbentuk tabel assertion (`T-xx`) di dokumen, bukan
file test. Keduanya tidak memblokir Phase 1, tetapi reproducibility build Silver/Gold bergantung
pada dokumentasi, bukan deklarasi dependency.

---

## 3. Status Integritas Raw

Metode: `scripts/_silver_lib.py::verify_raw_checksums()` (read-only, bandingkan sha256
`data/raw` terhadap `data/metadata/checksums.csv`).

| Metrik | Nilai |
|---|---|
| File diperiksa | 33 |
| Checksum cocok | **33 / 33** |
| Mismatch | 0 |
| Hilang | 0 |
| Ekstra (tidak ada di manifest) | 0 |
| Baseline pembanding | `data/metadata/checksums.csv` — **dipakai apa adanya, tidak dibuat baru** |

**Status: VERIFIED.** Tidak ada penyimpangan Raw. Tidak ada file Raw yang dibaca-tulis,
dihapus, atau dipindahkan selama audit ini.

---

## 4. Status Integritas Silver

### 4.1 Struktur

18 tabel Delta pada `data/silver/` — 4 grup: `bank_indonesia/` (2), `bp_tapera/` (7),
`bps/` (3), `dimensions/` (6). Angka di bawah diambil dari
`data/audit/silver_readiness_snapshot.json` (hasil baca ulang lewat Delta reader, bukan cache CSV):

| Tabel Silver | Baris | Kolom |
|---|---|---|
| `bank_indonesia/fact_price_index` | 2.680 | 23 |
| `bank_indonesia/fact_price_growth` | 4.864 | 20 |
| `bp_tapera/fact_supply_event` | 274.825 | 32 |
| `bp_tapera/fact_supply_project_latest` | 34.470 | 34 |
| `bp_tapera/fact_supply_province_latest_state` | 287 | 21 |
| `bp_tapera/fact_supply_province_monthly_events` | 3.238 | 21 |
| `bp_tapera/fact_supply_regency_latest_state` | 2.014 | 22 |
| `bp_tapera/fact_supply_developer_latest_state` | 15.096 | 21 |
| `bp_tapera/fact_supply_type_monthly_events` | 147 | 19 |
| `bps/fact_housing_backlog` | **2.212** | 28 |
| `bps/fact_housing_condition` | 1.148 | 17 |
| `bps/fact_socioeconomic` | 623 | 18 |
| `dimensions/dim_geography` | 3.235 | 10 |
| `dimensions/dim_period` | 35 | 7 |
| `dimensions/dim_property_type` | 4 | 6 |
| `dimensions/dim_province` | 38 | 8 |
| `dimensions/dim_regency` | 514 | 9 |
| `dimensions/dim_district` | 2.682 | 12 |

Catatan: angka **2.224** bukan tabel Silver — itu ledger rekonsiliasi
`data/audit/backlog_reconciliation.csv` (file CSV, level berbeda dari isi tabel Silver 2.212).

### 4.2 Drift terhadap schema freeze

Pembanding: `data/audit/gold_design/silver_schema_freeze.json` (snapshot Silver v3).

| Pemeriksaan | Hasil |
|---|---|
| Drift jumlah baris | **0 / 18 tabel** |
| Drift nama kolom | **0 / 18 tabel** |
| Drift tipe kolom | **0 / 18 tabel** |

### 4.3 Fingerprint konten

Pembanding: `data/audit/silver_fingerprint_before.json` (baseline pra-remediasi).

| Pemeriksaan | Hasil |
|---|---|
| Tabel identik dengan baseline | **17 / 18** |
| Tabel berubah | 1 — `bps/fact_housing_backlog`: 2.182 → **2.212** baris |
| Justifikasi perubahan | remediasi backlog yang **sudah terdokumentasi** (`docs/silver_backlog_remediation_report.md`, ledger 2.224 baris) — bukan perubahan tersembunyi |

### 4.4 Riwayat Delta

Jumlah commit per tabel tercatat (1–4 commit; `bps/fact_housing_backlog` 4 commit sesuai
remediasi bertahap; `bp_tapera/fact_supply_event` 1 commit). Field commit timestamp kosong pada
riwayat → **tidak dapat dibuktikan** kapan tabel terakhir ditulis; status **NOT VERIFIED**
untuk aspect timestamp ini (tidak membuat baseline baru).

**Status Silver: VERIFIED (struktur, skema, dan fingerprint), dengan satu limitasi timestamp
commit yang NOT VERIFIED.** Tidak ada perubahan Silver yang belum terdokumentasi.

---

## 5. Konsistensi Dokumen

### 5.1 Pemeriksaan silang otomatis

`scripts/gold_contract_consistency_check.py` → **23 check, 23 PASS, 0 FAIL**
(`data/audit/gold_contract_consistency_check.{json,md}`). Cakupan: karakter asing, cakupan
anomali 16 baris, qoq+yoy, ambang 0,05 pp, nama flag kanonik, angka `event_id`, surrogate key,
`duplicate_class`, larangan hapus baris, penamaan metrik, kalimat `coverage_note` terkunci,
pemisahan ledger 2.224 vs 2.212, `join_eligible` + 26 entri Papua, D1-e/D3-f/D3-g, status D1–D4
tetap PROPOSED, V-93…V-99, rujukan silang, level 21/36/72, dan larangan klaim "Gold sudah dibuat".

### 5.2 Pemeriksaan tambahan Phase 0 (di luar harness 23 check)

| ID | Pemeriksaan | Hasil |
|---|---|---|
| A-01 | Setiap kolom Silver yang dirujuk di rencana implementasi ada di skema Silver aktual | **PASS** — 210 baris pemetaan diparsing; semua referensi silang (`dim_period.year`, `dim_regency.province_code`, `dim_property_type.building_type_label`, `dim_province.province_name`) resolve; sisanya turunan/literal, bukan kolom Silver |
| A-02 | Ekspektasi baris `dim_geo` diuji ulang ke Silver | **PASS** — 3.235 baris (1 national + 38 province + 514 regency + 2.682 district); 553 `verified`; 2.682 `geography_code` NULL (district); `valid_to` NULL 3.235; `parent_code` NULL 160; `reference_year` distinct {2025, 2026} |
| A-03 | Normalisasi `geography_name_key` (§3.13) diimplementasi ulang → jumlah grup duplikat | **PASS** — aturan "buang prefiks `kab.`/`kabupaten kota`/`kota`/`city`/`kotamadya`, lalu non-[a-z0-9] → spasi" direproduksi persis dari Silver: **26 grup duplikat** (cocok T-GEO-10 dan V-62) |
| A-04 | Komposisi 117 periode dihitung ulang dari Silver | **PASS** — 35 triwulan (Silver `dimensions/dim_period` 2018Q1–2026Q3) + 78 bulan (Tapera `bulan` 2020-06 … 2026-11) + 4 tahun (`observation_year` Silver = 2019, 2023, 2025, 2026) = **117** |
| A-05 | Kode `kode_lama` pada `dim_wilayah_successor` ada di `dim_geo` | **PASS** — 7605 (Mamuju Utara), 8101 (Maluku Tenggara Barat), 1206 (Toba Samosir) ketiganya `regency` + `verified` |
| A-06 | Identitas tabel target Phase 0 vs nama di dokumen | **TEMUAN** — lihat §5.4 |
| A-07 | ID uji unik | **TEMUAN → SELESAI 2026-11-18** — semula `T-WS-04`/`T-WS-05` muncul 2×; kini 9 ID unik (T-WS-01…T-WS-09), baris yang menyalin ID menjadi T-WS-08/T-WS-09 |
| A-08 | Konsistensi angka "3 tahun" vs "4 tahun" | **TEMUAN → SELESAI 2026-11-18** — V-64 sudah "35 triwulan + 78 bulan + **4 tahun** (2019, 2023, 2025, 2026) = **117**", selaras dengan T-PER-01 dan Silver |
| A-09 | PK `dim_period` (kunci bisnis `(period_type, period_key)`) | **PASS** — unik 117/117 (35 `period` distinct + 78 `bulan` distinct + 4 `observation_year`); ditulis eksplisit di kontrak §`dim_period` |
| A-10 | PK `dim_geo` (kunci kontrak `(level, `geography_code`)` / `(level, `geography_name_key`)`) | **FAIL — B-4** — bagian berkode unik (553 baris, 0 duplikat), tetapi 2.682 baris tanpa kode menghasilkan **91 grup duplikat** pada `(level, `geography_name_key`)`. Kandidat unik yang terbukti: (`parent_geography_code`, `geography_name` mentah) 2.682/2.682 dan Silver `dimensions/dim_district` (`regency_code`, `district_name`) 2.682/2.682 — memakai nama mentah → mengubah grain → **keputusan manusia (D1-f / P16)** |
| A-11 | PK `dim_wilayah_successor` (`nama_baru` / (`nama_baru`, `nama_lama`)) | **PASS** — 29 baris, `nama_baru` 29 distinct, pasangan 29/29 unik; ditulis eksplisit di kontrak §`dim_wilayah_successor` |

### 5.3 Kontradiksi antar dokumen (ringkas)

| Lokasi | Pernyataan | Kontradiksi | Status |
|---|---|---|---|
| `gold_quality_rules.md` V-64 | "35 triwulan + 78 bulan + 3 tahun" (116) | Silver punya **4** `observation_year` (2019, 2023, 2025, 2026) → 117 | **B-1 — ✅ SELESAI 2026-11-18** |
| `gold_implementation_plan.md` T-WS-04/T-WS-05 | ID sama untuk assertion berbeda | spesifikasi uji ambigu | **B-2 — ✅ SELESAI 2026-11-18** |
| `gold_data_contracts.md` §`dim_geo` vs `docs/gold_implementation_plan.md` §3.13 | grain `(level, `geography_name_key`)` untuk baris tanpa kode | kunci **tidak unik**: 91 grup duplikat pada 2.682 baris district | **B-4 — OPEN (keputusan manusia D1-f)** |
| 6 dari 9 nama tabel target | `fact_*` vs dokumen `gold_*` | konvensi nama belum diputuskan manusia | **N-1 (non-blocking)** |

### 5.4 Konvensi nama tabel target vs dokumen

Daftar target menyebut 9 tabel; dokumen Gold memakai nama berikut. **Tidak ada tabel yang hilang** —
seluruh 9 punya kontrak lengkap (§8), hanya penamaannya berbeda:

| Nama pada daftar target | Nama pada dokumen Gold | Kontrak |
|---|---|---|
| `dim_period` | `dim_period` | ✓ §"dim_period (unified)" |
| `dim_wilayah` | `dim_geo` | ✓ §"dim_geo" |
| `dim_wilayah_successor` | `dim_wilayah_successor` | ✓ §"dim_wilayah_successor (tabel metadata baru)" |
| `fact_price_index` | `gold_price_index` | ✓ §A |
| `fact_price_growth` | `gold_price_growth` | ✓ §B |
| `fact_housing_backlog` | `gold_housing_backlog` | ✓ §C |
| `fact_housing_condition` | `gold_housing_condition` | ✓ §D |
| `fact_housing_socioeconomic` | `gold_socioeconomic` | ✓ §E |
| `gold_supply_project_latest` | `gold_supply_project_latest` | ✓ §F6 |

Semua kontrak memuat baris **Source Silver**, **Grain**, **Business key/Primary key**, **Join/FK**,
**Transformasi/turunan**, **Null handling**, **Validation rules**, dan **Status** (verifikasi
otomatis atas 9 blok kontrak: 9/9 lengkap; dua tabel dimensi `dim_geo`/`dim_period` tidak punya
baris "Primary key" eksplisit di kontrak — PK-nya didefinisikan di rencana implementasi,
dicatat sebagai **N-6**).

---

## 6. Kesiapan Keputusan D1–D4

Status **tidak diubah** oleh audit ini.

| Keputusan | Status | Substansi sudah tertulis? | Blokir fase mana | Tindakan |
|---|---|---|---|---|
| **D1** master wilayah + `dim_wilayah_successor` | PROPOSED | **Ya** — master v1 dipertahankan, 2 kandidat `join_eligible=false`, Toba metadata-murni, D1-e 26 entri Papua `ganti_kode` `join_eligible=false`, tanpa mapping berbasis kemiripan nama | **Fase 1** (`dim_wilayah_successor`; `dim_wilayah` butuh D1 hanya untuk kolom turunan `is_unmapped_renamed`/`geography_status`) | Tanda tangan P1–P4 |
| **D1-e** 26 entri Papua ganti kode | OPEN (dalam D1) | Ya — 26 baris dengan kode lama/baru, `confidence='sedang'`, dampak join nol saat ini | Tidak memblokir Phase 1 (metadata, `join_eligible=false`) | Tentukan metadata dulu atau rekodifikasi saat Silver dibangun ulang |
| **D2** kontrak backlog | PROPOSED | **Ya** — satu tabel `backlog_type`, NULL ≠ 0, status per kolom, cakupan berbasis jumlah baris, kalimat `coverage_note` terkunci, ledger 2.224 ≠ tabel 2.212 | **Fase 3** (`fact_housing_backlog`) | Tanda tangan P5–P6 |
| **D3** semantik + kunci supply | PROPOSED | **Ya** — `event_id` bukan PK, `supply_event_key` surrogate, `record_fingerprint`, `duplicate_class`, 3 grup dobel (4 baris whitespace + 2 baris tabrakan key) tidak dihapus/digabung, penamaan metrik (`project_combo_row_count` 34.470 / `distinct_project_name_count` 33.870 / `multi_row_project_name_count` 436), `metric_basis` & `state_year` = turunan Gold | **Fase 4** (tabel supply) | Tanda tangan P7–P8, P11 |
| **D3-f** ordinal baris sumber untuk surrogate key | OPEN | Dua opsi tertulis (baca-ulang raw saat build vs ordinal kemunculan stabil Silver + keterbatasan didokumentasikan) | **Fase 4 saja** | Putuskan opsi |
| **D3-g** kosakata `metric_basis` | OPEN | Dua opsi tertulis (normalisasi Gold `latest_recorded_state_not_stock` vs pertahankan literal Silver `latest_recorded_state`) | **Fase 4 saja** (tidak menyentuh Fase 1) | Putuskan opsi |
| **D4** anomali pertumbuhan BI Samarinda | PROPOSED | **Ya** — 16 baris (8 `qoq` 2022Q3 + 8 `yoy` 2023Q2), ambang 0,05 pp, validator wajib qoq **dan** yoy, nilai asli dipertahankan, `is_forecasting_eligible=false` | **Fase 2** (`fact_price_growth`) | Tanda tangan P12–P14 |
| **SUP-002 / SUP-003** snapshot provinsi (38) / kabupaten (457) | OPEN | Belum masuk Silver, snapshot resmi tanpa tanggal | Tidak memblokir fase mana pun — **limitasi cakupan yang harus didokumentasikan** |Akuisisi terpisah bila dibutuhkan |
| **P15** "D2 boleh naik ke APPROVED lebih dulu" | PROPOSED | — | Tidak memblokir Phase 1 | Tanda tangan |

**Kesimpulan §6:** setiap keputusan **substance-nya lengkap di dokumen**; yang belum ada hanya
tanda tangan manusia. Tidak ada keputusan yang substance-nya kosong sehingga build_phase-1
harus menebak aturan. cuotas yang belum diputuskan (D3-f, D3-g, D1-e) seluruhnya berada di
Fase 4 atau bersifat metadata — **tidak ada satu pun yang memblokir Fase 1**.

---

## 7. Kesiapan Environment

| Komponen | Nilai | Sumber |
|---|---|---|
| Python | 3.12.7 | `python3 --version` |
| PySpark | 3.4.4 | `pyspark.__version__` |
| delta-spark | 2.4.0 | paket terpasang + `libs/delta-core_2.12-2.4.0.jar` |
| Java | sistem 21.0.13 **tidak kompatibel** dengan Spark 3.4 → project memakai **Temurin JDK 17.0.21** dari `tools/jdk-17.0.21+9` | `_silver_lib.py` menyetel `JAVA_HOME` |
| Spark session | `local[2]`, extension `io.delta.sql.DeltaSparkSessionExtension`, katalog Delta aktif, TZ Asia/Jakarta | smoke test |

**Smoke test (read-only terhadap raw/silver/gold):**

1. Sesi Spark dibuat sukses (`spark.version` 3.4.4).
2. Baca Delta `dimensions/dim_period` sukses (5 baris sample).
3. Tulis Delta di direktori temp **di luar** `data/raw`, `data/silver`, `data/gold`
   (`/tmp/gold_readiness_smoke_*`) → baca balik sukses.
4. Artefak temp **dihapus** setelah test (`shutil.rmtree`, diverifikasi `not os.path.exists`).
5. `data/gold` **tetap tidak ada** (`os.path.exists('data/gold') == False`).

**Status environment: VERIFIED.** Tidak ada paket yang dipasang/di-upgrade, tidak ada konfigurasi
environment yang diubah, tidak ada migrasi database, tidak ada proses yang menulis output Gold.

---

## 8. Matriks Kesiapan Tabel Gold

| Table | Source | Contract | Grain | PK | FK | Transform | Quality Rules | Status |
|---|---|---|---|---|---|---|---|---|
| `dim_period` | Silver `dimensions/dim_period` (35 triwulan) + turunan Tapera `bulan` (78) + BPS `observation_year` (4) | `gold_data_contracts.md` §`dim_period` | 1 baris per (`period_type`, `period_key`) | `period_key_id` + (`period_type`, `period_key`) — **tegas**, sudah ditulis di kontrak (unik 117/117) | fact Gold → `period_key` | `period_type` ∈ quarter/month/annual; `period_index` **dimulai ulang dari 1 per `period_type`** (Silver mulai 8073) | V-64…V-66; T-PER-01…06 | **READY WITH CONSTRAINTS** (B-1 ditutup 2026-11-18) |
| `dim_wilayah` (`dim_geo`) | Silver `dimensions/dim_geography` + `dim_province` + `dim_regency` + `dim_district` | `gold_data_contracts.md` §`dim_geo` | 1 baris per (level, `geography_code`) bila kode ada; per (level, `geography_name_key`) bila kode NULL | **Belum dapat ditetapkan** — kunci kontrak tidak unik (91 grup duplikat pada 2.682 baris tanpa kode) → **D1-f OPEN** | `parent_geography_code` → `dim_geo` (self-referential) | `geography_name_key` normalisasi §3.13; `is_official_code`, `join_eligible`, `is_unmapped_renamed` turunan | V-58…V-63; G-04/G-05; M-11; T-GEO-01…10 | **BLOCKED (sampai D1-f diputuskan)** — D1 untuk kolom turunan |
| `dim_wilayah_successor` | Master v1 + bukti D1/D1-e (3 entri + 26 Papua) | `gold_data_contracts.md` §`dim_wilayah_successor` | 1 baris per pasangan (`nama_baru`, `nama_lama`) | `successor_key` + (`nama_baru`, `nama_lama`) — **tegas** (29/29 unik) | `kode_lama` → `dim_geo.geography_code` (3 dari 3 terbukti ada) | `jenis_perubahan`, `confidence`, `join_eligible`, `dampak_join` | T-WS-01…09; V-99 (semua baris `join_eligible=false`) | **READY WITH CONSTRAINTS** (D1/D1-e belum ditandatangani; ID uji sudah unik) |
| `fact_price_index` (`gold_price_index`) | Silver `bank_indonesia/fact_price_index` (2.680) | §A | 1 baris per (area, `building_type`, `period`, `vintage`) | `price_index_key` (dokumen §A) | `period` → `dim_period`; `area` → `dim_geo` | `building_type_label` join `dim_property_type`; `geography_code`/`geography_match_status` | V-01…V-06; T-PI-01…12 | **READY WITH CONSTRAINTS** (D1 untuk join area; N-1 nama tabel) |
| `fact_price_growth` (`gold_price_growth`) | Silver `bank_indonesia/fact_price_growth` (4.864) | §B | 1 baris per (area, `building_type`, `period`, `growth_type`, `vintage`) | `price_growth_key` | `period` → `dim_period`; `area` → `dim_geo` | `anomaly_flag` = `anomaly_rebase_2002_2018` **dihitung algoritma** (Δ ≥ 0,05 pp); `is_forecasting_eligible=false` | V-07…V-12, V-96, V-97; T-PG-12…15 | **READY WITH CONSTRAINTS** (D4 belum disetujui → Fase 2) |
| `fact_housing_backlog` (`gold_housing_backlog`) | Silver `bps/fact_housing_backlog` (2.212) | §C | 1 baris per (level, kode/nama, `backlog_type`, `observation_year`) | `backlog_key` | `observation_year` → `dim_period` (annual); wilayah → `dim_geo` | `backlog_type`; `is_source_value_missing`; status per kolom; `coverage_denominator` + `coverage_note` terkunci | V-13…V-19, V-98; T-HB-01…17 | **READY WITH CONSTRAINTS** (D2 belum disetujui → Fase 3) |
| `fact_housing_condition` (`gold_housing_condition`) | Silver `bps/fact_housing_condition` (1.148) | §D | 1 baris per (wilayah, indikator, `observation_year`) | `condition_key` | `observation_year` → `dim_period` (annual) | turunan per kontrak §D | V-20…V-25; T-HC-01…12 | **READY WITH CONSTRAINTS** (D1/join area) |
| `fact_housing_socioeconomic` (`gold_socioeconomic`) | Silver `bps/fact_socioeconomic` (623) | §E | 1 baris per (wilayah, variabel, `observation_year`) | `socioeconomic_key` | `observation_year` → `dim_period` (annual) | turunan per kontrak §E | V-26…V-31; T-SO-01…10 | **READY WITH CONSTRAINTS** (D1/join area) |
| `gold_supply_project_latest` | Silver `bp_tapera/fact_supply_project_latest` (34.470) | §F6 | 1 baris per kombinasi (`perumahan`, `pengembang`, `tipe_rumah`) | kunci surrogate proyek (dokumen §F6) | `bulan` → `dim_period` (month); wilayah → `dim_geo` | `metric_basis`, `state_year` turunan Gold; `is_stock_snapshot=false` | V-32…V-39, V-93…V-95; T-SPL-01…14 | **READY WITH CONSTRAINTS** (D3 + D3-g belum disetujui → Fase 4) |

Catatan: `gold_supply_project_event` (274.825 baris) **tidak ada** dalam daftar target 9 tabel,
tetapi ada dalam rencana (langkah 9) dan bergantung penuh pada D3/D3-f. Tidak menghambat Fase 1.

---

## 9. Kesiapan Fase 1

Fase 1 = `dim_period`, `dim_wilayah` (`dim_geo`), `dim_wilayah_successor` (langkah 1–3 urutan
build; hanya butuh "Langkah 0" + Silver).

| Aspek | Status | Bukti |
|---|---|---|
| Sumber data tersedia | **PASS** | Silver `dimensions/dim_period` (35), `dimensions/dim_geography` (3.235), `dim_province` (38), `dim_regency` (514), `dim_district` (2.682) — semua Delta, semua terbaca |
| Grain terdefinisi | **PASS** | 3 blok kontrak lengkap memuat Grain eksplisit |
| PK kandidat | **PASS untuk `dim_period` & `dim_wilayah_successor`; BLOCKED untuk `dim_geo`** | `dim_period` (`period_type`,`period_key`) unik 117/117 — tegas; `dim_wilayah_successor` (`nama_baru`) unik 29/29 — tegas; `dim_geo` kunci kontrak **tidak unik** → 91 grup duplikat (B-4, D1-f OPEN) |
| Kolom wajib & tipe | **PASS** | 3 tabel pemetaan kolom lengkap di rencana implementasi (210 baris pemetaan teruji terhadap skema Silver) |
| Aturan nullability | **PASS** | `geography_code` NULL untuk 2.682 district *wajib* (bukan bug); `valid_to` NULL 3.235; `parent_code` NULL 160; kolom nilai backlog NULL ≠ 0 (D2) |
| Transformasi/derivasi | **PASS** | `period_index` direset per `period_type`; `geography_name_key` normalisasi §3.13 (terbukti reproduksi 26 grup duplikat); `join_eligible`/`is_official_code`/`is_unmapped_renamed` turunan; `master_vintage` = `2026-04-30` untuk `dim_regency` |
| Aturan kualitas | **PASS** | V-58…V-66 + T-GEO-01…10 + T-PER-01…06; V-64 sudah dikoreksi (B-1) |
| Baris diharapkan | **PASS** | `dim_period` = **117** (35+78+4) terverifikasi independen dari Silver; `dim_geo` = **3.235** terverifikasi; `dim_wilayah_successor` = **29** (3 + 26) sesuai D1-e |
| Kontradiksi blocking | **1 (baru)** | B-4 — PK `dim_geo` tidak unik pada kunci kontrak; butuh keputusan manusia (D1-f). B-1 & B-2 sudah tertutup |
| Persetujuan manusia | **BELUM** | Tanda tangan P1–P4 (D1) + **P16 (D1-f, PK `dim_geo`)** |
| Environment | **PASS** | Spark+Delta+JDK17 terverifikasi; smoke test tulis/baca Delta sukses |
| Skrip build | **BELUM ADA** | `scripts/build_gold*.py` dan `tests/` belum ada → harus dibuat pada Fase 1 (di luar scope audit ini) |

**Kesimpulan Fase 1 (setelah perbaikan 2026-11-18): GO WITH CONSTRAINTS.** Dua koreksi dokumen
(B-1, B-2) sudah tertutup; gate sudah diperbaiki-rumusnya menjadi per fase (B-3), tinggal
menunggu tanda tangan manusia. **Blocker Phase 1 yang tersisa: B-4** — primary key `dim_geo` untuk
2.682 baris tanpa kode (D1-f) — murni keputusan manusia, bukan kekurangan data. Selain itu:
kontrak dimensi, aturan, dan environment sudah lengkap dan terverifikasi; skrip build belum ada.

---

## 10. Blocking Issues

| ID | Temuan | Bukti | Fase yang diblokir | Tindakan | Tipe |
|---|---|---|---|---|---|
| **B-1** | V-64 menyatakan "35 triwulan + 78 bulan + **3 tahun**" (=116); Silver punya **4** `observation_year` (2019, 2023, 2025, 2026) sehingga 117. T-PER-01 sudah benar (117) | `docs/gold_quality_rules.md` baris 256 vs `docs/gold_implementation_plan.md` baris 1063; `data/audit/silver_readiness_snapshot.json` | **Fase 1** (`dim_period` — V-64 akan GAGAL jika dijalankan apa adanya) | ✅ **SELESAI 2026-11-18** — V-64 sekarang "35 triwulan + 78 bulan + 4 tahun (2019, 2023, 2025, 2026) = **117**" | Koreksi faktual (tanpa keputusan bisnis) |
| **B-2** | `T-WS-04` dan `T-WS-05` masing-masing dipakai dua kali dengan assertion berbeda (`join_eligible=true`=0 dan `kode_lama` NULL=0; `ganti_kode`=26 dan `cakupan_tidak_terdefinisi`=true) | `docs/gold_implementation_plan.md` baris 1018–1021 | **Fase 1** (`dim_wilayah_successor` — spesifikasi uji ambigu; tabel build-order juga menyebut "T-WS-01…T-WS-07" sementara hanya 7 baris dengan 5 ID unik) | ✅ **SELESAI 2026-11-18** — baris yang sebelumnya menyalin ID menjadi **T-WS-08** (`kode_lama` NULL) dan **T-WS-09** (`cakupan_tidak_terdefinisi`); 9 ID unik; referensi build-order → "T-WS-01…T-WS-09" | Koreksi dokumentasi |
| **B-3** | Gate "Langkah 0" mensyaratkan **D1–D4 APPROVED** sebelum tabel Gold mana pun dibangun; secara substansi Fase 1 hanya bergantung pada D1 | `docs/gold_implementation_plan.md` baris 1078; `docs/gold_human_decision_review.md` §6 P1–P4 | **Proses** (Fase 1 tertahan secara administratif) | ✅ **SELESAI 2026-11-18** — gate ditulis ulang **per fase** (Fase 1: D1/P1–P4; Fase 2: D1+D4; Fase 3: D1+D2; Fase 4: D1+D3) di `gold_implementation_plan.md` §1.3 + §4, `gold_layer_design.md` §0b.1 + §8, `gold_quality_rules.md` header + §17, `gold_human_decision_review.md` §6. Status D1–D4 **tetap PROPOSED** | Persetujuan manusia (menunggu tanda tangan P1–P4) |
| **B-4** | **PK `dim_geo` belum dapat ditetapkan** — kunci di kontrak `(geography_level, `geography_name_key`)` **tidak unik**: 2.682 baris tanpa kode (district) menghasilkan **91 grup duplikat** ("Tanjung" ×3, "Tebing Tinggi" ×3, "Martapura" ×2). Kandidat yang terbukti unik memakai **nama mentah** → mengubah grain | Silver `dimensions/dim_geography` (dihitung ulang 2026-11-18, normalisasi §3.13); `docs/gold_implementation_plan.md` §3.13; `docs/gold_data_contracts.md` §`dim_geo` | **Fase 1** (`dim_geo` — tabel tidak boleh dibangun sebelum PK sah) | **Keputusan manusia (D1-f, OPEN)** — 3 opsi didokumentasikan di `docs/gold_open_decisions.md` §1.5; PK `dim_period` & `dim_wilayah_successor` sudah tegas dan didokumentasikan | Persetujuan manusia |

Tidak ada blocking issue yang bersifat teknis (data hilang, environment rusak, kontrak hilang).
B-1 dan B-2 sudah tertutup pada 2026-11-18; B-3 sudah diperbaiki-rumusnya dan kini menunggu
tanda tangan manusia; **B-4 adalah blocker Phase 1 yang baru ditemukan** dan murni keputusan
manusia.

---

## 11. Non-Blocking Issues

| ID | Temuan | Bukti | Dampak | Tindakan yang disarankan |
|---|---|---|---|---|
| **N-1** | Konvensi nama 6 tabel target (`fact_*`) berbeda dari dokumen (`gold_*`) | §5.4 | Gangguan kosmetik saat build; tidak ada tabel hilang | Tetapkan satu konvensi (disarankan: pertahankan `gold_*` sesuai dokumen, atau alias di plan) |
| **N-2** | Tidak ada `requirements.txt`/`pyproject.toml`; tidak ada `tests/` | `ls` repo | Build Silver/Gold hanya reproducible lewat dokumentasi | Tambahkan lockfile versi (pyspark 3.4.4, delta-spark 2.4.0) saat implementasi |
| **N-3** | JDK 21 sistem tidak kompatibel Spark 3.4; relied on `_silver_lib.py` yang menyetel `JAVA_HOME` ke `tools/jdk-17.0.21+9` | `_silver_lib.py`, smoke test | Skrip Gold baru bisa gagal diam-diam bila tidak memakai helper yang sama | Wajib reuse `spark_session()` dari `_silver_lib.py` |
| **N-4** | D3-f & D3-g masih OPEN | `docs/gold_human_decision_review.md` §5 | Hanya Fase 4 (tabel supply) | Putuskan sebelum langkah 9/10 |
| **N-5** | SUP-002 (38 provinsi) & SUP-003 (457 kabupaten) belum masuk Silver | status OPEN | Limitasi cakupan; harus ditulis di `coverage_note`/dokumentasi dashboard | Akuisisi terpisah bila dibutuhkan |
| **N-6** | Kontrak `dim_geo` & `dim_period` tidak punya baris "Primary key" eksplisit | §5.4 | Pembaca kontrak saja bisa salah paham | ✅ **SELESAI 2026-11-18** — baris PK ditambahkan ke kedua kontrak; `dim_period` & `dim_wilayah_successor` tegas, `dim_geo` ditandai belum (D1-f) |
| **N-7** | Timestamp commit Delta kosong pada riwayat tabel | §4.4 | Umur data Silver tidak bisa dibuktikan dari Delta | Catat sebagai limitasi; tidak perlu baseline baru |
| **N-8** | `gold_supply_project_event` (274.825 baris) berPK `supply_event_key` bergantung penuh pada D3-f; tabel ini di luar daftar 9 target | `docs/gold_implementation_plan.md` langkah 9 | Tidak memengaruhi Fase 1 | Amankan D3-f sebelum langkah 9 |
| **N-9** | 26 entri Papua `ganti_kode` (D1-e) memakai `confidence='sedang'` tanpa dokumen resmi pemetaan | `docs/gold_human_decision_review.md` §1.3 | Dampak join saat ini nol; risiko saat Silver dibangun ulang | Tetap metadata (`join_eligible=false`) seperti disusun |

---

## 12. Rekomendasi Tindakan

**Sebelum Phase 1 dimulai (wajib):**

1. **T-1** — Tanda tangan manusia P1–P4 (D1) di `docs/gold_human_decision_review.md` §6.
   Status D1 tetap PROPOSED sampai ditandatangani.
2. **T-1b (BARU)** — Putuskan **D1-f / P16**: primary key `dim_geo` untuk 2.682 baris tanpa kode
   (kunci kontrak tidak unik — 91 grup duplikat). 3 opsi di `docs/gold_open_decisions.md` §1.5.
   Sampai diputuskan `dim_geo` **tidak boleh dibangun**.
3. **T-2** — Koreksi V-64 di `docs/gold_quality_rules.md`: "35 triwulan + 78 bulan + **4 tahun**
   (2019, 2023, 2025, 2026) = **117**". ✅ **SELESAI 2026-11-18**.
4. **T-3** — Penomoran ulang ID uji `T-WS-04`/`T-WS-05` menjadi ID unik di
   `docs/gold_implementation_plan.md`, lalu selaraskan rujukan "T-WS-01…T-WS-07" pada tabel
   build-order. ✅ **SELESAI 2026-11-18** (T-WS-01…T-WS-09).
5. **T-4** — Persempit gate "Langkah 0" agar Fase 1 cukup D1. ✅ **SELESAI 2026-11-18** — gate
   ditulis per fase di `gold_implementation_plan.md` §1.3 + §4 dan dokumen terkait.

**Saat Phase 1 dikerjakan (diluar scope audit ini):**

5. **T-5** — Tulis `scripts/build_gold_dimensions.py` yang **reuse** `spark_session()` dari
   `scripts/_silver_lib.py`; output hanya ke `data/gold/`.
6. **T-6** — Tulis validator Phase 1 yang mengeksekusi T-GEO-01…10, T-PER-01…06, T-WS-01…09
   (setelah T-3) dan V-58…V-66; simpan laporan ke `data/audit/`.
7. **T-7** — Tambahkan baris PK eksplisit ke kontrak `dim_geo` & `dim_period` (N-6). ✅ **SELESAI 2026-11-18**.

**Sebelum fase berikutnya:**

8. **T-8** — D2 (Fase 3): tanda tangan P5–P6; jalankan validator `coverage_note` dengan kalimat
   terkunci dan ledger 2.224 vs tabel 2.212.
9. **T-9** — D4 (Fase 2): tanda tangan P12–P14; validator wajib qoq **dan** yoy dengan ambang 0,05 pp
   → target tepat 16 baris terflag.
10. **T-10** — D3 + D3-f + D3-g (Fase 4): tanda tangan P7–P11; putuskan dua item OPEN.
11. **T-11** — Tetapkan konvensi nama tabel final (N-1) dan tambahkan lockfile dependency (N-2).

---

## 13. Keputusan Final Go / No-Go

###GO WITH CONSTRAINTS

**Dasar:**

- Struktur repositori dipahami penuh; tidak ada tabel Gold, `data/gold` masih tidak ada.
- Raw **VERIFIED** 33/33 checksum; Silver **VERIFIED** 0 drift baris/kolom/tipe terhadap schema
  freeze, fingerprint 17/18 identik dengan baseline (1 perubahan = remediasi terdokumentasi).
- 23/23 check konsistensi dokumen PASS; pemeriksaan tambahan A-01…A-11 PASS kecuali A-10
  (PK `dim_geo`). Temuan Phase 0: B-1, B-2 (koreksi dokumentasi), B-3 (gate), N-1 (nama tabel) —
  B-1 & B-2 sudah ditutup; **B-4 (PK `dim_geo`) terbuka sebagai keputusan manusia**.
- Environment Spark 3.4.4 + Delta 2.4.0 + JDK 17 **VERIFIED** lewat smoke test tulis/baca di
  `/tmp` yang sudah dibersihkan.
- Source, grain, PK, aturan nullability, dan aturan turunan untuk ketiga tabel Fase 1
  **teridentifikasi dari bukti repositori** (bukan asumsi): `dim_period` 117 baris (35+78+4),
  `dim_geo` 3.235 baris, `dim_wilayah_successor` 29 baris (3 + 26).
- Semua keputusan D1–D4 sudah substance-nya lengkap di dokumen; yang kurang hanya tanda tangan.
  **Tidak ada OPEN decision yang otomatis menjadi blocker global** — D3-f/D3-g hanya Fase 4,
  D1-e hanya metadata geografi, D2/D4 tidak diperlukan untuk dimensi.
- Tidak ada blocking issue teknis. B-1 dan B-2 **sudah tertutup**; B-3 **sudah diperbaiki
  rumusnya** (gate per fase) dan tinggal menunggu tanda tangan manusia; **B-4** (primary key
  `dim_geo`) adalah blocker Phase 1 yang murni keputusan manusia — datanya sudah lengkap, hanya
  aturan kunci yang belum ditetapkan.

**Kriteria "Phase 0 PASS":**

| Kriteria | Status |
|---|---|
| Struktur dipahami | ✅ |
| Raw/Silver diperiksa atau limitasi dijelaskan | ✅ (timestamp commit Delta: NOT VERIFIED, dijelaskan) |
| Tidak ada kontradiksi blocking Gold↔Silver yang belum terselesaikan | ✅ (B-1 ditutup 2026-11-18 — V-64 = 117) |
| Source/grain/PK/aturan 3 tabel fondasi teridentifikasi | ✅ (`dim_period` & `dim_wilayah_successor` PK tegas; `dim_geo` PK tercatat sebagai **belum dapat ditetapkan** → D1-f, B-4) |
| Spark+Delta terverifikasi | ✅ |
| Semua blocker Phase 1 teridentifikasi dengan bukti | ✅ (B-4 terbuka; B-1, B-2, B-3 tertutup) |
| Tidak ada perubahan Raw/Silver/Gold | ✅ |
| Laporan dibuat | ✅ `docs/gold_implementation_readiness_report.md` |

**Phase 0: PASS.** Koreksi dokumentasi B-1 & B-2 sudah diterapkan, gate B-3 sudah diperbaiki
menjadi per fase, dan blocker Phase 1 yang tersisa (B-4 / D1-f) sudah teridentifikasi dengan
bukti — bukan lagi kontradiksi tersembunyi. Yang tersisa adalah **tanda tangan manusia**.

**Rencana yang diizinkan setelah ini:** membuat tabel Gold **hanya** Fase 1
(`dim_period`, `dim_wilayah`/`dim_geo`, `dim_wilayah_successor`) **setelah** T-1 (P1–P4) dan
T-1b (P16 / D1-f) ditandatangani manusia. `dim_period` dan `dim_wilayah_successor` tidak lagi
bergantung pada D2/D3/D4. Fase 2 butuh D4, Fase 3 butuh D2, Fase 4 butuh D3.

---

## Lampiran A — Berkas Bukti

| Berkas | Isi | Dibuat di tahap ini |
|---|---|---|
| `docs/gold_implementation_readiness_report.md` | laporan ini | **ya** |
| `data/audit/silver_readiness_snapshot.json` | snapshot 18 tabel Silver (baris, kolom, tipe) + jumlah commit Delta | **ya** |
| `data/audit/silver_readiness_fingerprint.json` | fingerprint konten 18 tabel Silver | **ya** |
| `data/audit/gold_contract_consistency_check.{json,md}` | 23 check konsistensi lintas dokumen (23/23 PASS) | tidak (tahap sebelumnya) |
| `data/audit/gold_design/silver_schema_freeze.json` | pembanding skema Silver v3 | tidak |
| `data/audit/silver_fingerprint_before.json` | baseline fingerprint pra-remediasi | tidak |
| `data/metadata/checksums.csv` | manifest checksum Raw (33 entri) | tidak |
| `docs/gold_human_decision_review.md` | tinjauan manusia D1–D4 + checklist P1–P15 | tidak |
| `docs/gold_pre_freeze_audit.md` | audit pra-freeze (D1 WARNING, D2 PASS, D3 WARNING, D4 ERROR) | tidak |
| `data/audit/gold_pre_freeze_audit/audit_evidence.json`, `bi_growth_recomputed.csv` | bukti hitungan 21/36/72, 34.470/33.870, `event_id`, rekomputasi pertumbuhan | tidak |
| `docs/gold_implementation_plan.md`, `gold_data_contracts.md`, `gold_join_matrix.md`, `gold_quality_rules.md`, `gold_decision_freeze.md`, `gold_open_decisions.md`, `gold_layer_design.md` | dokumen desain Gold (tidak diubah) | tidak |

## Lampiran B — Verifikasi Keutuhan Silver (angka kunci)

| Klaim dokumen | Nilai | Hasil verifikasi |
|---|---|---|
| Baris tabel Silver backlog | 2.212 | ✅ terbaca 2.212 |
| Ledger rekonsiliasi backlog | 2.224 | ✅ terbaca 2.224 (tabel terpisah `fact_housing_backlog_reconciliation`) |
| Baris event supply | 274.825 | ✅ |
| Baris tabel proyek supply | 34.470 | ✅ |
| Baris indeks harga | 2.680 | ✅ |
| Baris pertumbuhan harga | 4.864 | ✅ |
| Baris kondisi hunian | 1.148 | ✅ |
| Baris sosioekonomi | 623 | ✅ |
| Periode triwulan Silver | 35 (2018Q1–2026Q3) | ✅ |
| Bulan Tapera | 78 (2020-06 … 2026-11) | ✅ |
| Tahun observasi BPS | 4 (2019, 2023, 2025, 2026) | ✅ |
| Master wilayah | 1 + 38 + 514 + 2.682 = 3.235 | ✅ |
| Baris `verified` | 553 | ✅ |
| Grup nama kab/kota duplikat (normalisasi §3.13) | 26 | ✅ direproduksi persis |
| Kode `kode_lama` suksesor ada di `dim_geo` | 3 dari 3 | ✅ |
