# Gold Open Decisions Review — Indonesia Housing Market Intelligence Platform

Tanggal: 2026-11-18 (direvisi 2026-11-18 tahap *Silver Backlog Remediation & Geography Evidence
Recheck*) · Basis: **Silver v3** (post-remediasi backlog 2026-11-18) · Status: **4 keputusan
menunggu persetujuan manusia**. Tidak ada tabel Gold yang dibuat. Pada tahap revisi ini Silver
backlog **diperbaiki** (angka sumber yang salah kolom/hilang dipulihkan); `data/raw` tidak
diubah (checksum 33/33) dan tabel Silver non-backlog tidak berubah (fingerprint identik).

Referensi utama: `docs/silver_backlog_remediation_report.md`, `docs/silver_remediation_report.md`,
`docs/silver_readiness_for_gold.md`,
`docs/gold_layer_design.md`, `docs/gold_data_contracts.md`, `docs/gold_join_matrix.md`,
`docs/gold_quality_rules.md`, `data/audit/silver_validation_summary.json`,
`data/audit/silver_remediation_reconciliation.csv`.

> **Batasan review ini:** dokumen ini berisi *rekomendasi*, bukan keputusan. Tidak ada item di
> bawah yang boleh diper-trait sebagai disetujui sebelum ada persetujuan manusia eksplisit.
>
> **Perkembangan 2026-12-07:** D1, D1-e, D1-f, D2, D3, D3-f, D3-g, dan D4 **sudah disetujui
> manusia** (lihat `docs/gold_human_decision_review.md` §0 dan checklist P1–P16). Item lain
> (D-1 s.d. D-14, SUP-002/SUP-003) **tetap PROPOSED/OPEN**.

**Tahap Gold Decision Freeze Preparation (2026-11-18):** D1–D4 **diajukan sebagai usulan** oleh
manusia (isi usulan = isi §1.4, §2.4, §3.4, §4.4) dan diterapkan ke dokumen desain Gold sebagai
**PROPOSED** — bukan sebagai keputusan. `data/raw` dan `data/silver` tidak diubah.

**Tahap persetujuan (2026-12-07):** D1–D4 (beserta D1-e, D1-f, D3-f, D3-g) **naik ke APPROVED**
setelah butir P1–P16 diverifikasi terhadap artefak repo. Tabel Gold dibangun 10 tabel Parquet
(49.394 baris); validator Gold 132 PASS / 0 WARNING / 0 FAIL.

Legenda status (dipakai seragam di `gold_layer_design.md`, `gold_data_contracts.md`,
`gold_join_matrix.md`, `gold_quality_rules.md`, `gold_implementation_plan.md`):

| Status | Arti |
|---|---|
| **APPROVED** | Bukti memadai **dan** sudah disetujui manusia |
| **PROPOSED** | Rekomendasi berbasis bukti, **diajukan** sebagai usulan, belum disetujui manusia |
| **APPROVED (2026-12-07)** | Sudah disetujui manusia pada 2026-12-07; artefak terimplementasi |
| **OPEN** | Bukti belum cukup; keputusan tidak bisa diambil |

---

## 0. Ringkasan eksekutif

| # | Keputusan | Status bukti | Rekomendasi | Perlu persetujuan |
|---|---|---|---|---|
| D1 | Master wilayah (Pasangkayu, Kepulauan Tanimbar) | **Bukti direcheck 2026-11-18** (§1.0): klaim "Pasangkayu = Kalimantan Tengah" **dibatalkan**; satu-satunya kode BPS yang menyebut Pasangkayu = 7605 (blok 76 Sulawesi Barat); masalahnya **vintage + cakupan nilai yang tidak terdefinisi**, bukan skema kode | Master v1 (514 kode) + tabel suksesor berbasis nama, tanpa pemetaan kode | **Ya** |
| D2 | Bentuk tabel backlog | **Bukti lengkap**; 2 cacat Silver backlog **sudah diperbaiki & diverifikasi** (2026-11-18, §2.0) | Satu tabel + `backlog_type` + kolom cakupan | **Ya** (desain tabel saja) |
| D3 | Grain `gold_supply_*_latest` | **Bukti lengkap** — data Tapera bukan stok; snapshot resmi ada tapi belum di Silver; **audit 2026-11-18**: `event_id` tidak unik (274.822 distinct / 274.825 baris) → PK surrogate | Grain = proyek (34.470 baris), tanpa agregasi wilayah di Gold; PK surrogate `supply_event_key`; nama metrik eksplisit | **Ya** |
| D4 | Anomali Samarinda (qoq 2022Q3 + yoy 2023Q2) | **Bukti lengkap** untuk gejala & timing; penyebab kota **tidak** dijelaskan sumber; cakupan diperbarui audit 2026-11-18 (16 baris, bukan 8) | Flag di Gold, nilai sumber dipertahankan, 16 baris tidak dipakai untuk analisis pertumbuhan | **Ya** |

### 0.1 Status keputusan (Gold Decision Freeze Preparation, 2026-11-18)

| # | Keputusan | Usulan yang diajukan (ringkas) | Status |
|---|---|---|---|
| D1 | Master wilayah | Master v1 514 wilayah + tabel suksesor berbasis nama; **tanpa kode wilayah baru**; wilayah yang belum terpetakan tetap **unresolved** | **APPROVED** (2026-12-07) |
| D2 | Backlog | Satu tabel fakta + kolom `backlog_type`; tambah `coverage_denominator` + `coverage_note`; baris tanpa nilai sumber tetap **NULL** dengan status kualitas jelas; tabel metadata suksesor wilayah bila dibutuhkan | **APPROVED** (2026-12-07) |
| D3 | Supply Tapera | Grain **proyek** untuk SUP-001; latest recorded state **bukan** stok; event **tidak** dijumlahkan sebagai stok; SUP-002/SUP-003 dievaluasi terpisah | **APPROVED** (2026-12-07) (evaluasi SUP-002/003 = **OPEN**) |
| D4 | Samarinda (qoq 2022Q3 + yoy 2023Q2) | Nilai asli dipertahankan + **anomaly flag**; **16 baris** dikecualikan dari fitur **forecasting**; nilai sumber tidak dihapus | **APPROVED** (2026-12-07) |

Keputusan lain (D-1 s.d. D-14) sudah diberi status APPROVED/PROPOSED/OPEN di §6 dan di dokumen
desain Gold. Ringkasan status: `docs/gold_implementation_plan.md`.

### 0.2 Revisi tinjauan manusia 2026-11-18

Tahap tinjauan manusia (``docs/gold_human_decision_review.md``) menyiapkan revisi final kontrak
D1–D4. Status naik ke **APPROVED** pada 2026-12-07; `data/raw`/`data/silver` tidak diubah.

| Item | Perubahan pada revisi ini | Status |
|---|---|---|
| D1 | 2 kandidat `join_eligible=false`; `Toba` metadata-murni; **D1-e** 26 entri Papua `ganti_kode` | **APPROVED** (2026-12-07) (D1-e **APPROVED**) |
| D2 | Kontrak dikunci: satu tabel + `backlog_type`, NULL ≠ 0, status per kolom, cakupan berbasis jumlah baris, kalimat `coverage_note` yang dikunci, pemisahan ledger 2.224 vs tabel 2.212 | **APPROVED** (2026-12-07) |
| D3 | PK surrogate `supply_event_key` (274.825 unik) + `record_fingerprint` + `duplicate_class`; aturan turunan `metric_basis`/`state_year`; penamaan metrik eksplisit; tanpa penghapusan baris | **APPROVED** (2026-12-07) |
| D3-f | Ordinal baris sumber untuk PK — **dipilih: tidak baca ulang raw**; pakai `record_fingerprint` + suffix `#2` pada 4 baris whitespace-kolisi | **APPROVED** (2026-12-07) |
| D3-g | Kosakata `metric_basis` final — normalisasi Gold `latest_recorded_state_not_stock` | **APPROVED** (2026-12-07) |
| D4 | Cakupan 16 baris + algoritma deteksi ambang 0,05 pp + validator qoq & yoy | **APPROVED** (2026-12-07) |

**Temuan baru saat review (di luar 4 keputusan, lihat §5):** 2 cacat Silver pada tabel backlog
(12 baris kolom tergeser, 30 baris hilang — **keduanya sudah diperbaiki** 2026-11-18), 1 klaim
dokumen yang salah, 1 celah sumber (SUP-002/SUP-003 belum masuk Silver), 1 catatan ambang
validator, plus 3 temuan recheck 2026-11-18: klaim "Pasangkayu = Kalimantan Tengah" dibatalkan,
label duplikat `Tolikara` (9418/9704) pada payload terbaru, dan 9 wilayah tanpa kode di Silver
backlog (2 struktural + 7 dari label PDF terpotong).

---

## 1. D1 — Master wilayah: Pasangkayu & Kepulauan Tanimbar

**Status: APPROVED (2026-12-07).** Usulan diajukan manusia 2026-11-18, diverifikasi terhadap artefak repo, lalu disetujui 2026-12-07.
Isi usulan: master v1 514 wilayah · tabel suksesor berbasis nama · tanpa kode wilayah baru ·
wilayah yang belum dapat dipetakan tetap unresolved.

### 1.0 Recheck bukti 2026-11-18 (tahap Silver Backlog Remediation & Geography Evidence Recheck)

> **Status D1 (per 2026-12-07): APPROVED.** Recheck ini menutup D1; recheck ini
> **memperbaiki dasar buktinya** dan mencabut satu klaim yang tidak didukung sumber.

**Kontradiksi antara kesimpulan awal dan bukti payload (harus eksplisit):**

| # | Klaim awal (versi sebelum recheck) | Bukti yang dikumpulkan ulang | Status klaim awal |
|---|---|---|---|
| C1 | "`Pasangkayu` (Kalimantan Tengah) dan `Kepulauan Tanimbar` (Maluku)" — §1.1 | Dari 10 payload BPS di `data/raw/bps/statistics_tables/`, **satu-satunya** kemunculan "Pasangkayu" adalah `vervar[7605].label = "Mamuju Utara / Pasangkayu"` pada payload `pengeluaran_per_kapita_disesuaikan_metode_baru.json` (`last_update` 2026-11-05). Blok 62 (Kalimantan Tengah) pada payload yang sama memuat 15 entri dan **tidak memuat Pasangkayu** | **DIBATALKAN** — tidak ada satu pun sumber terkumpul yang menempatkan Pasangkayu di 62 |
| C2 | "7605 berada di blok provinsi 76, sedangkan Pasangkayu secara administrasi berada di Kalimantan Tengah (62). Memetakan Pasangkayu→7605 akan menempatkan wilayah Kalteng di blok kode Sulbar" — B5 | BPS sendiri menaruh Pasangkayu **di dalam** blok 76 (`7600 SULAWESI BARAT`, `7604 Mamuju`, `7605 Mamuju Utara / Pasangkayu`, `7606 Mamuju Tengah`). Tapera SUP-001 (sumber independen) mencatat `KAB PASANGKAYU` 54 baris di bawah provinsi `SULAWESI BARAT`, dan **tidak** memuat `MAMUJU UTARA` (0 baris) | **DIBATALKAN** — alasannya salah, bukan provinsinya |
| C3 | "Tapera menyebut keduanya **tanpa kode wilayah** … `KAB PASANGKAYU` = 54 baris tercatat di bawah provinsi `SULAWESI BARAT` (**salah filing**)" — B7 | Tapera memakai struktur baru secara konsisten: `KAB PASANGKAYU`→`SULAWESI BARAT`, `KAB KEPULAUAN TANIMBAR`→`MALUKU`, tanpa `MAMUJU UTARA`/`MALUKU TENGGARA BARAT` | **DIBATALKAN** — bukan "salah filing"; Tapera mengikuti BPS 2026 |

**Konsekuensi ke keputusan D1:** alasan menolak pemetaan `Pasangkayu`→7605 **bukan** "kode-nya
berada di provinsi yang salah" (alasan itu salah factually). Alasan yang benar, berbasis bukti:

1. **Cakupan nilai 7605 tidak terdefinisi di sumber.** BPS hanya menulis label gabungan
   `"Mamuju Utara / Pasangkayu"`. Sumber tidak menyatakan apakah nilai pada 7605 (mis.
   `pengeluaran_per_kapita`) mencakup **hanya Pasangkayu** atau **gabungan Mamuju Utara +
   Pasangkayu**. Memetakan PDF `Kab. Pasangkayu` ke kode 7605 berarti mengasumsikan kesamaan
   dua populasi yang tidak didokumentasikan sumber.
2. **Master dibangun dari vintage terlama.** `dim_regency` (514 kode) dibangun dari snapshot BPS
   **2026-04-30** (`scripts/build_geography_master.py:42`). Ketidaksatuan nama adalah konsekuensi
   vintage, bukan entri yang hilang.
3. **Skema kode bukan penyebab.** Seluruh kode wilayah dalam proyek ini adalah kode BPS
   Statistics Table (`dim_province.source = "BPS Statistics Table (kode wilayah BPS)"`). Tidak ada
   file master wilayah Kementerian Dalam Negeri di `data/raw` (inventaris 38 file, diverifikasi
   ulang 2026-11-18), dan Tapera hanya memuat **nama** tanpa kode. Jadi tidak ada "skema kode
   Kemendagri" yang bisa dibandingkan dengan kode BPS — tidak ada dual scheme dalam pipeline.

**Perbedaan penting Tanimbar vs Pasangkayu:** untuk `Kepulauan Tanimbar` **tidak ada** kontradiksi
provinsi sama sekali — 8101 berada di blok 81 (`MALUKU`) pada kedua vintage, dan Tapera menaruh
`KAB KEPULAUAN TANIMBAR` di `MALUKU`. Masalahnya murni perubahan cakupan entitas. Yang berbeda
hanya tingkat keyakinan pemetaan, bukan jenis masalahnya.

### 1.1 Masalah

`dim_regency` (514 kode, snapshot BPS 2026-04-30) memuat nama lama untuk dua entri yang pada
struktur wilayah BPS 2026 sudah berganti nama: `Mamuju Utara` (kode 7605) dan
`Maluku Tenggara Barat` (kode 8101). PDF *Statistik Perumahan 2026* memakai nama baru
(`Kab. Pasangkayu`, `Kab. Kepulauan Tanimbar`) dan **tidak** lagi memuat nama lama. Konsekuensi
Silver (setelah remediasi 2026-11-18): **8 baris** `fact_housing_backlog` (2 wilayah × 2 tipe
backlog × 2 tahun) tanpa `geography_code`, plus **28 baris** untuk 2 label PDF terpotong yang
tidak boleh dipaksakan ke satu kode.

### 1.2 Bukti sumber

| # | Bukti | Sumber |
|---|---|---|
| B1 | Master dibangun dari **snapshot BPS tertua**: `KABKOTA_TABLE = "hunian_layak_per_kabupaten_kota_persen.json"` (`scripts/build_geography_master.py:42`), `last_update` **2026-04-30 11:16:15** | `scripts/build_geography_master.py:41-46`, `data/raw/bps/statistics_tables/*.json` |
| B2 | Snapshot 2026-04-30 & 2026-08-29 memakai **nama lama**: 7605 `Mamuju Utara`, 8101 `Maluku Tenggara Barat`, 1206 `Toba Samosir` | `hunian_layak_per_kabupaten_kota_persen.json`, `luas_lantai_ge7_2_m2_per_kapita_per_kabupaten_kota.json` |
| B3 | Snapshot **terbaru** (2026-11-05 16:57:26) memakai **label gabungan**: 7605 `Mamuju Utara / Pasangkayu`, 8101 `Maluku Tenggara Barat / Kepulauan Tanimbar`, 1206 `Toba Samosir / Toba`. Catatan (`note`) payload **tidak** menjelaskan perubahan nama — hanya tautan booklet IPM metode baru | `pengeluaran_per_kapita_disesuaikan_metode_baru.json` → `vervar[].label`, `note` |
| B4 | **7605 = satu-satunya kode BPS yang menyebut Pasangkayu** di seluruh 10 payload terkumpul. Blok 62 pada payload 2026-11-05 = 15 entri, tanpa Pasangkayu | `data/raw/bps/statistics_tables/*.json` (10 file, `vervar`) |
| B5 | Kode 7605 berada di **blok provinsi 76 = `SULAWESI BARAT`**; entri blok 76 pada payload 2026-11-05: `7600 SULAWESI BARAT`, `7604 Mamuju`, `7605 Mamuju Utara / Pasangkayu`, `7606 Mamuju Tengah`. `dim_regency` 76xx = Majene, Polewali Mandar, Mamasa, Mamuju, Mamuju Utara, Mamuju Tengah | payload 2026-11-05, `data/silver/dimensions/dim_regency.csv` |
| B6 | PDF **StatPer 2026** memakai struktur baru: `Mamuju Utara` = 0 kemunculan, `Pasangkayu` = 10, `Kepulauan Tanimbar` = 9, `Maluku Tenggara Barat` = 0; `Kab. Toba Samosir` = 10 dan `Kab. Samosir` = 10 (PDF belum memisahkan "Toba"). Jumlah baris Tabel 2.2 & 2.4 tetap **514** → penggantian 1:1, bukan penambahan wilayah | `data/raw/bps/bps_statistik_perumah_2026.pdf`, `pdftotext -layout` |
| B7 | Tapera SUP-001 memakai struktur baru: `KAB PASANGKAYU` = **54 baris** di bawah provinsi `SULAWESI BARAT`; `KAB KEPULAUAN TANIMBAR` = **8 baris** di `MALUKU`; `MAMUJU UTARA` = 0 baris; `MALUKU TENGGARA BARAT` = 0 baris. Tapera hanya memuat **nama**, tanpa kode wilayah | `data/raw/bp_tapera/sup-001_data-supury-perumahan.csv` |
| B8 | **Semua kode wilayah dalam proyek adalah kode BPS** (`dim_province.source = "BPS Statistics Table (kode wilayah BPS)"`). `data/raw` berisi 38 file dan **tidak** memuat master wilayah Kementerian Dalam Negeri → tidak ada skema kode kedua yang bisa dibandingkan | `data/silver/dimensions/dim_province.csv`, inventaris `data/raw` |
| B9 | Tanimbar: 8101 = `Maluku Tenggara Barat` → `Maluku Tenggara Barat / Kepulauan Tanimbar`; blok 81 = `MALUKU` pada **kedua** vintage, dan Tapera menaruh `KAB KEPULAUAN TANIMBAR` di `MALUKU` → **tidak ada kontradiksi provinsi** (berbeda dari Pasangkayu) | payload 2026-04-30/2026-11-05, SUP-001 |
| B10 | Dampak Silver saat ini: **36 baris** `fact_housing_backlog` tanpa `geography_code` = 9 wilayah (2 struktural: Pasangkayu, Kepulauan Tanimbar; 7 terpotong: `Kab. Bolaang Mongondow` ×4 → kandidat 7101, 7107, 7110, 7111 dan `Kab. Ogan Komering Ulu` ×3 → kandidat 1601, 1608, 1609) | `data/silver/bps/fact_housing_backlog` (query 2026-11-18), `data/audit/silver_bps_validation.json` |
| B11 | Warning validator "cakupan wilayah kab/kota: sumber=514, silver=509, selisih=9" = **9 nama lama** yang tidak dipakai PDF 2026: `Mamuju Utara`, `Maluku Tenggara Barat`, + 7 counterpart label terpotong (`Bolaang Mongondow`/Selatan/Timur/Utara, `Ogan Komering Ulu`/Selatan/Timur) | `data/audit/silver_bps_validation.json` → `after.backlog_missing_examples` |
| B12 | Payload 2026-11-05 memuat **dua kode berlabel identik** `Tolikara` (9418 dan 9704); 9418 tidak ada di snapshot 2026-04-30/2026-08-29 dan **tidak punya baris data** → membangun master dari snapshot terbaru akan menghasilkan label tidak unik | `pengeluaran_per_kapita_disesuaikan_metode_baru.json` |
| B13 | Nama kanonik PDF 2026 untuk dua entri ini **1:1**, dan jumlah wilayah tetap 514; jadi perubahan ini adalah **pergantian nama entitas pada kode yang sama**, bukan penambahan/pemisahan wilayah di sisi master | Tabel 2.2/2.4 (514 baris), `dim_regency` (514 kode) |

### 1.3 Opsi

| Opsi | Isi | Kelebihan | Risiko |
|---|---|---|---|
| **A** | Pertahankan master v1 (514 kode, `dim_regency`); 2 wilayah tetap tanpa kode; simpan **relasi suksesor berbasis nama** (dari label BPS 2026-11-05) sebagai tabel metadata + kolom status di Gold | Tidak mengarang kode; konsisten dengan Silver; vintage master terdokumentasi; aman untuk hitungan 514 wilayah | 2 wilayah tidak bisa dipetakan ke kode → tidak bisa diagregasi ke provinsi secara kode; cakupan harus dinyatakan jujur |
| **B** | Petakan `Pasangkayu`→7605, `Kepulauan Tanimbar`→8101 dengan flag "vintage successor" | Traceable ke kode BPS; tabel foreign key penuh | **Tidak didukung bukti**: sumber tidak menyatakan apakah nilai 7605/8101 mencakup entitas lama, baru, atau keduanya (B3, B13). Asumsi kesamaan populasi tanpa bukti; untuk Pasangkayu risiko "waktu" (nilai sebelum/sesudah perubahan nama bisa berbeda cakupan) |
| **C** | Tunggu master wilayah BPS resmi (PP 52/2026 / `kodewilayah.bps.go.id`) lalu bangun ulang `dim_regency` | Master otoritatif & struktur baru | Tidak dapat tuntaskan di lingkungan offline (host tidak resolve); memblokir seluruh Gold |
| **D** | Bangun ulang `dim_regency` dari payload 2026-11-05 | Master ikut terbaru | Label jadi gabungan ("Toba Samosir / Toba") → tidak usable sebagai nama kanonik; **tidak menambah** wilayah (B13); menambah risiko label duplikat `Tolikara` 9418/9704 (B12) |

### 1.4 Rekomendasi

**Opsi A**, dengan rincian (rekomendasi ini **belum** disetujui manusia):

1. `dim_regency` v1 (514 kode, dari snapshot 2026-04-30) tetap jadi master v1. Statusnya
   dicatat eksplisit: `master_vintage='2026-04-30'`.
2. Tabel baru (metadata, bukan fact) `dim_wilayah_successor` — **berbasis nama, tanpa kode**:
   `(nama_baru, nama_lama, bukti_sumber='BPS Statistics Table 2026-11-05 label', cakupan_tidak_terdefinisi=true)`.
   Isi: `Pasangkayu`←`Mamuju Utara` (7605); `Kepulauan Tanimbar`←`Maluku Tenggara Barat` (8101);
   `Toba`←`Toba Samosir` (1206). Baris ini **tidak** menghasilkan kode wilayah baru. Kolom
   `cakupan_tidak_terdefinisi` menandai bahwa sumber tidak menyatakan apakah nilai pada kode
   tersebut mencakup entitas lama, baru, atau keduanya.
3. Pada tabel Gold: `geography_code=NULL` untuk dua wilayah tersebut, plus
   `geography_status='unmapped_vintage_2026_renamed'` (nama status **diperbarui** — bukan
   `unmapped_post_2026_split`, karena bukti menunjukkan penggantian nama, bukan pemisahan wilayah)
   dan `geography_name_source` berisi nama dari PDF (nama kanonik sumber, tanpa kode).
4. Cakupan dinyatakan eksplisit: denominator **514** wilayah master v1, plus catatan
   `coverage_note` yang menyebut 2 wilayah yang berubah nama pada BPS 2026 dan belum terpetakan.
5. **Tidak ada kode wilayah baru yang dibuat.** Opsi C tetap dijalankan paralel (ambil master
   resmi bila lingkungan mengizinkan) dan bila masuk, `dim_regency` di-upgrade sebagai
   **versi baru** dengan `master_vintage` baru — bukan menimpa v1.

### 1.5 Yang masih perlu persetujuan manusia

> **Tambahan audit pra-freeze 2026-11-18** (`docs/gold_pre_freeze_audit.md` §1): (a) untuk
> `Pasangkayu` dan `Kepulauan Tanimbar` **bukti cakupan kode tidak ada** — BPS sendiri memberi
> label gabungan pada kode tersebut (`7605 = "Mamuju Utara / Pasangkayu"`,
> `8101 = "Maluku Tenggara Barat / Kepulauan Tanimbar"`), dan tidak ada kode terpisah untuk nama
> baru di blok 76 maupun 81 → kedua mapping tetap **kandidat** (`join_eligible=false`), bukan
> mapping yang siap dipakai; (b) `Toba` tidak pernah muncul di sumber nilai (PDF StatPer 2026
> memakai `Kab. Toba Samosir` → 1206 dan `Kab. Samosir` → 1217, keduanya sudah `matched`) → baris
> `Toba` purely metadata, tanpa dampak join; (c) ditemukan **26 entri Papua yang kodenya berubah**
> antara master v1 (vintage 2026-04-30) dan payload BPS 2026-11-05 (mis. Merauke 9501 → 9401,
> Tolikara 9704 → 9418) — tabel suksesor 3 baris **tidak** menutup kasus ini (lihat item D1-e).

- [ ] Setuju master v1 = 514 kode + tabel suksesor berbasis nama (Opsi A)?
- [ ] Bolehkah tabel suksesor masuk Gold sebagai tabel metadata baru (mengubah daftar tabel Gold)?
- [ ] Nama status: `unmapped_vintage_2026_renamed` (rekomendasi recheck) vs `unmapped_post_2026_split`?
- [ ] Bila master resmi BPS diperoleh belakangan: apakah `dim_regency` di-upgrade in-place dengan
      `master_vintage` (mengganggu join lama) atau diganti `dim_regency_v2`?
- [ ] **D1-e (baru, dari audit 2026-11-18)**: 26 entri Papua dengan kode berbeda antar-vintage —
      (a) masukkan sebagai baris `jenis_perubahan='ganti_kode'` pada tabel suksesor (tanpa mengubah
      master), atau (b) batasi D1 eksplisit ke ganti-nama dan buka item terpisah untuk rekodifikasi
      Papua? (Kode baru di BPS 2026-11-05 tidak punya baris data, dan seluruh Silver memakai kode
      master v1 secara konsisten → dampak saat ini nol.)
- [ ] **D1-f (baru, dari readiness Phase 0, 2026-11-18)**: primary key `dim_geo` untuk 2.682 baris
      tanpa kode (district). Kunci di kontrak `(geography_level, `geography_name_key`)` **tidak unik**:
      **91 grup duplikat** (mis. "Tanjung" ×3, "Tebing Tinggi" ×3). Kandidat yang terbukti unik —
      (`parent_geography_code`, `geography_name` mentah) dan Silver `dimensions/dim_district`
      (`regency_code`, `district_name`), keduanya 2.682/2.682 — memakai **nama mentah**, sehingga
      **mengubah grain** dari `geography_name_key`. Opsi: (a) ubah grain ke nama mentah + kode induk;
      (b) pertahankan grain dan tetapkan PK lain (mis. baris dengan urutan stabil + surrogate);
      (c) karantina district tanpa kode (tidak masuk `dim_geo`). **Sampai diputuskan `dim_geo` tidak
      boleh dibangun.** Bukti: `docs/gold_implementation_readiness_report.md` §5.

### 1.6 Dampak ke desain Gold & pipeline

- `dim_geo` (§ `gold_data_contracts.md`): tetap 514 regency + 38 province + district 2.682;
  tambahan 1 tabel metadata (luas ~3 baris).
- `gold_housing_backlog`: 8 baris tanpa `geography_code` untuk 2 wilayah struktural — dan 28 baris
  label terpotong tetap karantina di `gold_geography_exceptions` dengan
  `exception_category='unmapped_truncated_source_label'`.
- Pipeline: tidak ada join baru; tidak ada perubahan Silver. Hanya penambahan tabel metadata
  saat build Gold.

---

## 2. D2 — Bentuk tabel backlog

**Status: APPROVED (2026-12-07).** Usulan diajukan manusia 2026-11-18, diverifikasi terhadap artefak repo, lalu disetujui 2026-12-07.
Isi usulan: satu tabel fakta + kolom `backlog_type` · `coverage_denominator` + `coverage_note` ·
baris tanpa nilai sumber tetap NULL dengan status kualitas jelas · tabel metadata suksesor wilayah
bila dibutuhkan untuk melacak perubahan nama.

### 2.0 Status setelah remediasi Silver (2026-11-18)

**Cacat Silver pada backlog sudah diperbaiki di Silver (bukan di Gold) dan terverifikasi.**
Tidak ada keputusan desain yang berubah karena itu; hanya basis angkanya yang bergerak.

| Aspek | Silver v2 (sebelum) | Silver setelah remediasi (2026-11-18) | Bukti |
|---|---|---|---|
| Baris `fact_housing_backlog` | 2.182 | **2.212** (+30) | `data/audit/silver_fingerprint_before.json` vs `silver_fingerprint_after` (T15) |
| Baris backlog_1 dengan kolom tergeser | 12 baris (6 wilayah × 2 tahun) | **0** — nilai kini di kolom yang benar | `data/audit/backlog_reconciliation.csv` (kategori `NILAI_BERUBAH`/`HILANG`/`BARIS_BARU` = 0 untuk kolom tergeser) |
| Wilayah hilang total (semua sel NA/–) | 15 wilayah / 30 baris dibuang | **0 dibuang** — 30 baris hadir dengan nilai NULL + status sumber | T04 (21 baris ≥1 sel missing, 15 semua-sel-missing), T07 (2.212 = (39+514) × 2 tipe × 2 tahun) |
| Nama wilayah rusak | 6 wilayah bernama `"Kab. X NA NA"` (angka NA ikut jadi nama) | **0** — 6 wilayah kini bernama bersih | `data/audit/backlog_reconciliation.csv` → kolom `before_wilayah` |
| Missing jadi nol | tidak ada (baris dibuang) | **tetap tidak ada** — status `missing_source_na` / `missing_source_dash`, nilai NULL | T05, T10 |
| Cakupan wilayah per tipe | backlog_1 = 499 wilayah, backlog_2 = 514 | **514 / 514 baris wilayah untuk kedua tipe** (509 nama distinct + 7 baris label terpotong) | T11 |
| Karantina | 28 baris (2 label terpotong) | 28 baris (tidak berubah) + **0 baris karantina ekstraksi** | T03, T12 |
| Regresi | — | **17/17 PASS** | `data/audit/backlog_regression_report.md` |

Baris Silver yang tidak punya `geography_code`: 36 baris = 9 wilayah (2 struktural: Pasangkayu,
Kepulauan Tanimbar; 7 dari 2 label PDF terpotong). Keduanya masih menunggu keputusan D1.

### 2.1 Masalah

Keputusan: satu tabel kanonik atau dua tabel (satu per tipe backlog)? Plus: cakupan kedua tipe
berbeda (499 vs 514 baris wilayah di Silver) — apakah itu perbedaan definisi, vintage, atau
artefak ekstraksi?

### 2.2 Bukti sumber

| # | Bukti | Sumber |
|---|---|---|
| B1 | **Definisi berbeda, bukan dua vintage.** "Backlog kepemilikan atau backlog 1 adalah rumah tangga yang tinggal di rumah bukan milik sendiri dan tidak memiliki rumah di tempat lain"; "Backlog kelayakhunian atau backlog 2 adalah rumah tangga yang tinggal di rumah milik sendiri, namun tidak layak huni" (4 komponen) | `data/raw/bps/bps_statistik_perumah_2026.pdf` (Tabel 2.1 & 2.3 — definisi) |
| B2 | **Cakupan sumber identik**: Tabel 2.2 (backlog 1) dan Tabel 2.4 (backlog 2) masing-masing **514 baris wilayah kab/kota**; tokenisasi NA-aware atas teks PDF menghasilkan 514 + 514 | PDF StatPer 2026, Tabel 2.2 & Tabel 2.4 |
| B3 | Periode identik: keduanya memuat kolom 2025 & 2026 → 2 `observation_year` | PDF StatPer 2026 |
| B4 | Silver: `fact_housing_backlog` = 2.182 baris = `backlog_1` 1.076 (499 wilayah + 38 provinsi + 1 nasional per tahun) + `backlog_2` 1.106 (514 + 38 + 1 per tahun). Distinct nama wilayah: 494 (`backlog_1`) & 509 (`backlog_2`) — sisanya label terpotong ambigu (2 label × 7 kemunculan, 28 baris karantina) | query `data/silver/bps/fact_housing_backlog` |
| B5 | **Selisih 499 vs 514 = 15 wilayah, SEMUA karena nilai sumber kosong**, bukan cakupan sumber: Tabel 2.2 memberi `NA`/`–` pada 4 sel untuk `Kab. Gianyar, Konawe Utara, Kolaka Timur, Maybrat, Dogiyai, Deiyai, Paniai, Intan Jaya, Puncak, Puncak Jaya, Nduga, Lanny Jaya, Tolikara, Mamberamo Tengah, Yalimo` | PDF StatPer 2026, Tabel 2.2 |
| B6 | Akar masalah B5: `scripts/extract_sp2026_backlog.py` hanya mengenali angka desimal (`NUM_RE`) sehingga `NA`/`–`/`…` dibuang, dan `flush()` **membuang baris dengan <2 angka** → 15 wilayah hilang total (30 baris Silver) | `scripts/extract_sp2026_backlog.py` (`flush()`, `NUM_RE`) |
| B7 | **Cacat nilai yang lebih serius (6 wilayah)**: sel NA sebagian membuat kolom tergeser. Contoh literal PDF: `Kab. Bojonegoro 0,97 | NA | 3,38 | NA` → Silver menyimpan `value_pct(2025)=0.97`, `value_pct(2026)=3.38` (padahal 3,38 = jumlah RT ribu 2025), `households_thousand=NaN`. Serupa: Kapuas Hulu, Konawe Kepulauan, Malaka, Pegunungan Arfak, Pegunungan Bintang → **12 baris** Silver `backlog_1` dengan `qc_flag='source_label_repaired'` | PDF StatPer 2026 baris 2791 & seb.; Silver `fact_housing_backlog` |
| B8 | Potensi duplikasi: (a) tipe backlog **saling lepas** (populasi berbeda) → tidak ada duplikasi antar tipe; (b) duplikasi muncul bila digabung **tanpa** kolom `backlog_type`; (c) level provinsi (38) tumpang tindih dengan total kab/kota (514) → tidak boleh dijumlahkan bersama | definisi B1; struktur tabel Silver |

### 2.3 Opsi

| Opsi | Isi | Kelebihan | Risiko |
|---|---|---|---|
| **A** | Satu tabel `gold_housing_backlog` + kolom `backlog_type` (`ownership` / `habitability`) + `coverage_denominator` + `coverage_note` + `qc_flag` diteruskan | Grain, periode, dan sumber sama (B2, B3); definisi berbeda → harus dibedakan, bukan dipisah; join ke dimensi identik; menambah tipe baru cukup menambah enum | Satu tabel memuat 2 indikator berbeda → wajib `indicator_definition` per baris; laporan "total backlog" tanpa filter tipe akan salah |
| **B** | Dua tabel: `gold_backlog_ownership` & `gold_backlog_habitability` | Definisi terpisah total; tidak ada risiko salah agregasi | Grain/definisi/join identik → duplikasi struktur & CTE; 2 tabel untuk 1 sumber; menambah tipe baru = tabel baru |
| **C** | Satu tabel dengan kolom pivot per tipe (`pct_ownership_2025`, `pct_habitability_2025`, …) | Dashboard langsung; tapi | Lebar, rapuh, menambah tipe = menambah kolom; sulitwek stampel `qc_flag`/cakupan per tipe |

### 2.4 Rekomendasi

**Opsi A**, dengan kontrak:

| Kolom | Isi |
|---|---|
| `backlog_type` | `ownership` (backlog 1) / `habitability` (backlog 2) — **wajib**, tidak boleh nullable |
| `indicator_definition` | definisi lengkap per tipe (mengambil teks definisi B1) — 2 nilai berbeda dalam 1 tabel |
| `coverage_denominator` | 514 (kab/kota) per tipe; 38 (provinsi) per tipe |
| `coverage_note` | teks jujur per tipe; **wajib memuat kalimat persis**: "21 baris wilayah sumber menghasilkan 36 baris fact dengan kedua kolom NULL, atau 72 sel kosong." — mis. `"backlog 1: 514 dari 514 wilayah; 21 baris wilayah sumber menghasilkan 36 baris fact dengan kedua kolom NULL, atau 72 sel kosong."`; `"backlog 2: 514 dari 514 wilayah; 0 baris dengan celah nilai"` |
| `qc_flag`, `geography_name_source`, `candidate_codes` | diteruskan apa adanya dari Silver (tanpa dirapikan) |
| `is_source_value_missing` | TRUE bila nilai sumber NA/– (setelah Silver diperbaiki) |

**Syarat penting (blocking) — SUDAH TERPENUHI (2026-11-18):** 12 baris tergeser (B7) dan
30 baris hilang (B5) adalah **cacat Silver**, bukan masalah desain Gold. Perbaikannya dilakukan
di Silver: `scripts/extract_sp2026_backlog.py` ditulis ulang dengan sel berbasis **posisi**
(posisi kolom diambil dari baris header `(1)…(5)` per halaman), sehingga `NA`, `–`, `…`, sel
kosong, dan `~0` masing-masing menempati kolomnya sendiri; PDF dibaca read-only dan
`data/raw` tidak berubah (checksum 33/33, T16). Laporan: `docs/silver_backlog_remediation_report.md`.

Perilaku Gold yang aman (berlaku juga setelah remediasi):

- baris dengan `qc_flag='source_value_missing'` (36 baris) tetap dibaca sebagai **NULL**, bukan 0;
- `coverage_note` menyatakan cakupan aktual per tipe, bukan angka tetap.
- **Dua level ledger dibedakan** (revisi 2026-11-18): `data/audit/backlog_reconciliation.csv` =
  **2.224 baris** union before/after (2.170 `TIDAK_BERUBAH` + 36 `TIDAK_BERUBAH_MISSING` +
  12 `HILANG` + 6 `BARIS_BARU`); Silver `fact_housing_backlog` = **2.212 baris**
  = (514 + 39) × 2 tipe × 2 tahun. Angka 2.224 = ledger rekonsiliasi, 2.212 = isi tabel Silver.

### 2.5 Yang masih perlu persetujuan manusia

- [ ] Setuju bentuk tabel kanonik: **satu tabel + `backlog_type`** (Opsi A)?
- [x] **Selesai 2026-11-18 (disetujui & dieksekusi pada tahap Silver Backlog Remediation):**
      ekstraksi ulang backlog NA-aware. Checklist: (1) raw PDF read-only ✓, (2) tidak menulis ke
      `data/raw` ✓ (checksum 33/33, T16), (3) `data/processed/sp2026_backlog_*.csv` + Silver
      ditulis ulang ✓ (2.182 → 2.212 baris, T15 hanya tabel backlog yang berubah),
      (4) regression 17/17 PASS ✓.
- [ ] Bolehkah tabel Gold menyertakan 21 baris dengan nilai sumber kosong (15 wilayah semua sel
      kosong + 6 baris parsial, hanya pada `backlog_1`) sebagai baris NULL (cakupan penuh, nilai
      kosong) atau baris itu diomit dan hanya disebut di `coverage_note`? (Silver sudah menyimpan
      keduanya sebagai NULL dengan status sumber — keputusannya ada di Gold.)

### 2.6 Dampak ke desain Gold & pipeline

- `gold_data_contracts.md` §C: kontrak tabel backlog ditulis ulang — `backlog_type` jadi kolom
  kunci, `indicator_definition` per baris, 2 baris cakupan.
- `gold_join_matrix.md`: join backlog ke `dim_geo` per `geography_level` — Attention: 38 baris
  provinsi dan 514 baris kab/kota **tidak boleh dijumlahkan**; peta dashboard harus memilih satu
  level.
- `gold_dashboard_mapping.md`: angka lama "494 of 514" / "509 of 514" → angka cakupan jujur
  per tipe: **514/514 baris wilayah untuk kedua tipe** (509 nama distinct + 7 baris label
  terpotong), plus catatan **21 baris tanpa nilai sumber** (semua di `backlog_1`).
- Pipeline Gold: 1 tabel output. Pipeline Silver: skrip ekstraksi backlog **sudah diperbaiki**
  (2026-11-18) — tidak perlu langkah Silver tambahan untuk D2.

---

### 2.7 Angka final backlog: 21 vs 36 (rekonsiliasi 2026-11-18)

Dua angka appearing di dokumen berbeda **tidak bertentangan** — keduanya benar, tetapi
mengukur **level berbeda** dan **satuan berbeda**. Sumber: `data/processed/sp2026_backlog_*.csv`
(hasil ekstraksi PDF) dan `data/silver/bps/fact_housing_backlog` (fact per tahun).

| Kategori | Angka | Definisi | Cakupan |
|---|---|---|---|
| **Baris wilayah sumber dengan celah nilai** | **21** | baris tabel hasil ekstraksi (1 baris = 1 wilayah × 1 tipe backlog, memuat 4 sel: persen + RT untuk 2025 dan 2026) dengan ≥1 sel kosong | 21 baris — **semua `backlog_1`, semua kab/kota**; `backlog_2` = 0, provinsi = 0 |
| — seluruh 4 sel kosong | 15 wilayah | tanpa nilai sama sekali di kedua tahun | Deiyai, Dogiyai, Gianyar, Intan Jaya, Kolaka Timur, Konawe Utara, Lanny Jaya, Maybrat, Nduga, Paniai, Puncak, Puncak Jaya, Tolikara, Yalimo, Mamberamo Tengah |
| — 2 dari 4 sel kosong | 6 wilayah | ada nilai untuk 1 tahun, kosong untuk tahun lain | Bojonegoro, Kapuas Hulu, Konawe Kepulauan, Malaka, Pegunungan Arfak, Pegunungan Bintang |
| **Sel kosong di sumber** | **72** | 15×4 + 6×2 | `missing_source_na` 54, `missing_source_dash` 18 |
| **Baris fact Silver dengan nilai hilang** | **36** | baris fact pada grain (wilayah × tahun × tipe) yang punya ≥1 sel NULL | 18 baris (2025) + 18 baris (2026) — **semua `backlog_1`** |
| Baris Silver `value_pct` NULL | 36 | | |
| Baris Silver `households_thousand` NULL | 36 | | |
| Wilayah distinct terdampak | 21 | | 15 tanpa nilai + 6 parsial |
| `qc_flag='source_value_missing'` | 36 | | |

**Kenapa 21 ≠ 36:** 1 baris wilayah sumber diekspansi menjadi **2 baris fact Silver** (tahun 2025
dan 2026). 15 baris wilayah tanpa nilai → 30 baris fact (2 tahun); 6 baris wilayah parsial →
6 baris fact (hanya 1 tahun yang kosong, tahun lain punya nilai). 30 + 6 = **36 baris Silver**.
Sel kosong: 72 = 36 baris × 2 kolom.

**Catatan level (agar tidak tercampur):** pada level **sumber** satu baris provinsi = satu wilayah
per tipe, yaitu 39 baris (38 provinsi + 1 `Indonesia`); pada level **fact Silver** baris dipecah
per tahun, yaitu 78 baris per tipe = 76 `province` + 2 `national`. Kedua angka benar, level berbeda.

**Angka final yang dipakai seragam di semua dokumen:** "21 baris wilayah sumber dengan celah
nilai (15 tanpa nilai + 6 parsial)" dan "36 baris fact Silver dengan nilai NULL (18 per tahun,
semua `backlog_1`)". Frasa "36 baris hilang" tanpa keterangan level tidak lagi dipakai.

**Tidak ada data yang diubah untuk menyamakan angka.** Keduanya dihitung ulang dari sumber
(perintah: `scripts/backlog_reconciliation.py`, `scripts/test_backlog_remediation.py` T04/T08).

---

## 3. D3 — Grain `gold_supply_*_latest`

**Status: APPROVED (2026-12-07).** Usulan diajukan manusia 2026-11-18, diverifikasi terhadap artefak repo, lalu disetujui 2026-12-07.
Isi usulan: grain **proyek** untuk SUP-001 · latest recorded state **bukan** stok aktual ·
seluruh event **tidak** dijumlahkan sebagai stok · SUP-002 & SUP-003 dievaluasi terpisah
(status **OPEN** — belum masuk Silver).

### 3.1 Masalah

Silver v2 punya 5 tabel supply: `fact_supply_event` (274.825), `fact_supply_province_monthly_events`
(3.238), `fact_supply_province_latest_state` (287), `fact_supply_regency_latest_state` (2.014),
`fact_supply_developer_latest_state` (15.096). Semua dari SUP-001. Grain apa yang benar untuk
`gold_supply_*_latest`, dan apakah angka itu boleh disebut "stok tersedia"?

### 3.2 Bukti sumber

| # | Bukti | Sumber |
|---|---|---|
| B1 | Kolom sumber bernama **`updatedAt: Month`** = waktu pencatatan/pembaruan status, bukan periode stok. Rentang 2020-06 … 2026-11 (78 bulan) | `data/raw/bp_tapera/sup-001_data-supply-perumah.csv` header |
| B2 | (proyek, bulan) unik: 274.825 baris = 274.825 grup → grain event Silver valid | komputasi atas raw |
| B3 | Rekaman **bukan kumulatif**: satu proyek bisa turun lalu naik (contoh ` BATU CANAI`: 2026-01 = 114 unit, 2026-02 = 1, 2026-03 = 3). Hanya 8% dari seri multi-bulan monotonik | komputasi atas raw |
| B4 | **State terakhir per proyek hanya memuat 11,7% dari total resmi**: jumlah unit pada baris `max(bulan)` per proyek = **395.981**, sedangkan total SUP-003 (snapshot per kabupaten) = **3.390.002**. Silver `fact_supply_project_latest` = 34.470 baris; agregasi per wilayahnya = 395.981 unit | komputasi atas raw + `data/raw/bp_tapera/sup-003_data-supply-perumah-kabupaten.csv` |
| B5 | **Total semua baris SUP-001 = 3.390.013 ≈ headline 3.390.002** (selisih 11) → definisi Tapera sendiri adalah jumlah rekaman, bukan inventaris unit unik. Double count terbukti pada status `Subsidi-Terjual`: rasio jumlah antar-bulan / max bulanan median **1,80**, >1,5 pada 16.020 dari 26.647 grup | `data/audit/tapera_semantics_findings.json` (`units_total_recorded`, `headline_delta`) + komputasi |
| B6 | **Snapshot resmi per wilayah ada tapi tanpa tanggal**: SUP-002 = 38 provinsi, SUP-003 = 457 kabupaten, SUP-005 = 14.625 pengembang; **tanpa kolom `updatedAt`**; total ketiganya ≈ 3.390.002. SUP-006 (273.679) & SUP-007 (147) justru **berbulan** | `data/raw/bp_tapera/sup-002..007*.csv` |
| B7 | **Silver tidak memuat SUP-002/SUP-003/SUP-005/SUP-006/SUP-007** — semua tabel supply Silver hanya `source_dataset='BP Tapera SUP-001'` | `data/silver/bp_tapera/` + `scripts/build_silver_tapera.py` |
| B8 | Identitas proyek: Silver memakai key `(nama_perumahan, pengembang, tipe_rumah)` = 34.470; key + `kecamatan` = 34.502 → **22 key memuat >1 kecamatan** (proyek berbeda tercampur). `id_lokasi` tidak dipublikasikan | `scripts/analyze_tapera_semantics.py:277-283` + komputasi |
| B9 | Duplikasi grain terdeteksi: 39 grup / 79 baris `duplicate_grain_flag=true`; 2 baris duplikat penuh | `data/audit/tapera_semantics_findings.json` |
| B10 | Silver v2 sudah menyimpulkan: `snapshot_reconstructable=false`, `stock_series_valid=false`, `classification='rekaman status berkala per proyek … bukan snapshot stok bulunan'` | `data/audit/tapera_semantics_findings.json` |
| B11 | **Grain `state_year` bukan dimensi waktu wilayah**: `state_year` = tahun pembaruan terakhir tiap proyek. Distribusi proyek menurut tahun pembaruan terakhir: 2020=416, 2021=1.032, 2022=705, 2023=330, 2024=10.299, 2025=4.920, 2026=16.777. **Median provinsi hanya ~24,75% unit-nya ada di `state_year=2026`** | komputasi atas raw (setara `state_year` Silver) |
| B12 | Staleness: median proyek terakhir diperbarui **11 bulan** sebelum 2026-11; hanya **48,7%** proyek punya pembaruan pada 2026; 37% terakhir diperbarui 2024 atau lebih lama | komputasi atas raw |

### 3.3 Opsi

| Opsi | Grain `gold_supply_*_latest` | Kelebihan | Risiko |
|---|---|---|---|
| **A** | **Grain = proyek**: `gold_supply_project_latest` (34.470 baris) dengan kolom status + `state_as_of` + `age_months` + `is_stale`; **tanpa agregasi wilayah di Gold** | Tidak pernah salah baca sebagai stok; granularitas asli sumber terjaga; agregasi berikutnya bisa ditentukan sesuai kebutuhan dashboard | Terlalu granular untuk peta dashboard; butuh tabel turunan per wilayah |
| **B** | Grain = wilayah × tipe × `state_year` ( Silver F3/F4 apa adanya: 287 / 2.014) | Sudah ada di Silver; tanpa kerja tambahan | `state_year` **bukan waktu** (B11): baris 2026 hanya berisi proyek yang pembaruan terakhirnya 2026 → median provinsi kehilangan ~75% unit; membaca "2026" sebagai kondisi 2026 = salah |
| **C** | Grain = wilayah × tipe **tanpa tahun**: jumlahkan state terakhir semua proyek per wilayah (1 baris) | Sesuai "kondisi terkini" secara intuitif | Angka mewarisi as-of berbeda per proyek (B12) tanpa jejak; menutupi 88,3% unit yang tidak ada di rekaman terakhir (B4); **paling mudah disalahartikan sebagai stok** |
| **D** | Tambah tabel snapshot dari SUP-002/SUP-003 (per wilayah, tanpa tanggal) sebagai sumber "stok" | Angka resmi Tapera per wilayah, konsisten dengan headline | Memerlukan **kerja Silver baru** (B7); snapshot tanpa tanggal (`as_of` tidak diketahui); tetap definisi jumlah rekaman (B5), jadi bukan inventaris unit unik |

### 3.4 Rekomendasi

**Opsi A sebagai tabel `gold_supply_*_latest` inti, ditambah turunan D sebagai tabel terpisah.**

1. `gold_supply_project_latest` (34.470 baris, key = `perumahan` + `pengembang` + `tipe_rumah`
   + `kecamatan` — pakai `kecamatan` untuk mengurangi 22 key ambigu, B8). Kolom wajib:
   `state_as_of` (bulan pembaruan terakhir), `age_months` (terhadap `as_of` dataset = 2026-11),
   `is_stale` (mis. `age_months > 12`), `metric_basis='latest_recorded_state'`,
   `is_stock_snapshot=false`, `state_source_row_id` (penelusuran ke `fact_supply_event`).
2. **Tidak boleh** ada tabel Gold yang presentation-nya sebagai "stok tersedia"/"supply tersedia".
   Nama kolom memuat **nilai**, bukan "stok"; `is_stock_snapshot=false` di setiap baris.
3. Bila tabel per wilayah dibutuhkan (dashboard), turunannya **wajib** membawa:
   `unit_coverage_ratio` terhadap SUP-003, `state_as_of_min`, `state_as_of_max`,
   `projects_stale_share`, `metric_basis='sum_of_latest_per_project'`, dan
   `is_stock_snapshot=false`. Angka ini hanya bisa dibaca sebagai **"jumlah unit yang dilaporkan
   pada rekaman terakhir tiap proyek"** — bukan kondisi supply.
4. **Opsi D direkomendasikan sebagai tabel terpisah** (`gold_supply_regency_snapshot`,
   `gold_supply_province_snapshot`) — **tetapi hanya setelah** SUP-002/SUP-003 masuk Silver.
   Sifatnya: snapshot **tanpa tanggal**, `as_of_unknown=true`, `is_stock_snapshot=false`
   (karena totalnya = jumlah rekaman, B5), dipakai sebagai **pembanding** (reconciliation)
   terhadap hasil agregasi SUP-001, bukan sebagai angka stok.
5. `state_year` (Silver F3/F4) tetap dipertahankan di Silver sebagai **kohort pembaruan**, dengan
   nama/label semantics yang eksplisit di Gold (`cohort_basis='last_update_year'`) — **tidak**
   boleh dipakai sebagai sumbu waktu kondisi.

### 3.5 Yang masih perlu persetujuan manusia

- [ ] Setuju grain tabel inti = **proyek** (Opsi A), bukan wilayah × `state_year` (B) atau
      wilayah tanpa tahun (C)?
- [ ] Bolehkah Silver ditambah tabel dari SUP-002/SUP-003 (pekerjaan Silver baru: baca raw,
      tanpa mengubah raw, checksum tetap)?
- [ ] Terminologi tabel: nama tabel Gold tanpa kata "stok"/"supply tersedia" — misalnya
      `gold_supply_project_latest` — disetujui?
- [ ] Ambang `is_stale`: `age_months > 12` (≈ 1 tahun) atau lain?
- [ ] **Kunci tabel event (revisi 2026-11-18)**: setuju `event_id` **tidak** menjadi PK dan Gold
      memakai surrogate `supply_event_key` (274.825 distinct / 274.825 baris) + `record_fingerprint`
      (sha256 18 kolom sumber apa adanya)? Bukti: `event_id` 274.822, identitas-8 Silver 274.818,
      fingerprint ternormalisasi 274.823 → semuanya gagal; hanya fingerprint baris penuh sumber
      yang unik.
- [ ] **Tidak ada baris event yang dihapus/digabung** (6 baris dobel: 4 `source_whitespace_normalization`
      — `VILLA TAMARA` 2022-02 & `HERLITA RESIDENCE` 2024-05 (spasi akhir nama sumber) — dan 2
      `event_id_collision_distinct_location` — `Perumahan Griya Nagita` 2025-09: `KAB BATANG` vs
      `KAB PEKALONGAN`)? Setuju ditandai saja?
- [ ] **D3-f (baru)**: bolehkah Gold membaca ulang `data/raw/bp_tapera/sup-001_data-supply-perumah.csv`
      (checksum terverifikasi) saat build untuk memperoleh **ordinal baris sumber** yang membedakan
      4 baris whitespace-kolisi? Bila tidak: surrogate dari `event_id` + ordinal stabil Silver, dengan
      keterbatasan stabilitas antar-refresh didokumentasikan.
- [ ] **D3-g (baru)**: kosakata `metric_basis` final — normalisasi Gold
      (`latest_recorded_state_not_stock`) atau pertahankan literal Silver
      (`latest_recorded_state`)? Silver hanya menyimpan `metric_basis` di 5 tabel agregat.
- [ ] Penamaan metrik: setuju `project_combo_row_count` = 34.470, `distinct_project_name_count` =
      33.870, `multi_row_project_name_count` = 436, dengan larangan menyebut 33.870 sebagai
      "jumlah proyek unik"?

### 3.6 Dampak ke desain Gold & pipeline

- `gold_layer_design.md` §5 (F1–F5): F3/F4 berubah dari "wilayah × state_year" menjadi turunan
  dengan kolom cakupan & staleness; tabel baru F6 (snapshot SUP-002/003) masuk daftar.
- `gold_data_contracts.md` §F3/F4: `metric_basis` wajib per baris + `coverage_ratio` +
  `state_as_of_min/max`.
- `gold_join_matrix.md`: `dim_geo` join ke tabel supply harus toleran terhadap
  `geography_code=NULL` (Tapera 457 kabupaten, kode hanya sebagian) dan terhadap label tak
  terpetakan.
- Pipeline: Silver perlu tambahan 1 skrip (SUP-002/003) → Silver berubah → harus disetujui
  terpisah dan tidak boleh bercampur dengan implementasi Gold.

---

## 4. D4 — Anomali Samarinda 2022Q3 (BI SHPR)

**Status: APPROVED (2026-12-07).** Usulan diajukan manusia 2026-11-18, diverifikasi terhadap artefak repo, lalu disetujui 2026-12-07.
Isi usulan: nilai asli dipertahankan · anomaly flag pada 16 baris · 16 baris dikecualikan dari fitur
forecasting · nilai sumber tidak dihapus.

> **Koreksi audit 2026-11-18** (`docs/gold_pre_freeze_audit.md` §4): cakupan anomali adalah
> **16 baris**, bukan 8 — 8 baris `qoq` periode 2022Q3 **dan** 8 baris `yoy` periode 2023Q2.
> Keduanya menyentuh triwulan pra-rebase 2022Q2 pada indeks. Rentang selisih aktual
> 0,0823–0,3481 poin persen. Status **APPROVED (2026-12-07)**.

### 4.1 Masalah

16 baris pertumbuhan `SAMARINDA` — 8 baris `qoq` 2022Q3 + 8 baris `yoy` 2023Q2 (masing-masing
4 tipe bangunan × 2 vintage) — tidak konsisten dengan pertumbuhan yang dihitung ulang dari
indeks resmi yang dipublikasikan BI.

### 4.2 Bukti sumber

| # | Bukti | Sumber |
|---|---|---|
| B1 | Sumber resmi menyatakan perubahan metodologi mulai **triwulan III-2022**: "Mulai triwulan III-2022, IHPR Primer diolah menggunakan tahun dasar 2018=100, sedangkan IHPR Primer periode sebelumnya tahun dasarnya adalah 2002=100 dengan perbedaan metode penghitungan bobot kota untuk perhitungan indeks komposit nasional" | `data/raw/bank_indonesia/bi_shpr_metadata_2022.pdf` §5.4 "Konsistensi" |
| B2 | **2022Q3 adalah triwulan pertama** pada tahun dasar baru → tepat di batas perubahan | metadata §5.4 + deret periode |
| B3 | Nilai published vs rekomputasi (vintage `2026Q3`, TOTAL): published `0.27%`, rekomputasi `0.0285%` (selisih **0,2415 pp**); BESAR `-0.48` vs `-0.6993` (0,2193); MENENGAH `0.67` vs `0,3340` (0,3360); KECIL `1.17` vs `1,0877` (0,0823) | `data/processed/shpr_growth_2026Q3.csv`, `shpr_index_2026Q3.csv`; audit `data/audit/silver_bi_validation.json` |
| B4 | Vintage `2025Q3` (indeks presisi penuh) menunjukkan pola identik: TOTAL `0,273399` vs `0,029073` (0,2443 pp); BESAR 0,2275; MENENGAH 0,3399; KECIL 0,0830 | `data/processed/shpr_index_2025Q3.csv`, `shpr_growth_2025Q3.csv` |
| B5 | **Hanya SAMARINDA yang anomali**: di 2022Q3, 18 area lain punya selisih ≤ 3,5×10⁻¹⁴ (vintage 2025Q3) / ≤ 0,012 pp (vintage 2026Q3, indeks dibulatkan 2 desimal → pembulatan ikut menyumbang). Periode selain 2022Q3 pada pasangan `qoq`: selisih maksimum 0,0 (2025Q3) dan 0,012 (2026Q3) | komputasi atas `data/processed/shpr_index_*.csv` + `shpr_growth_*.csv` |
| B6 | Audit Silver v2 sudah menangkapnya: `growth_vs_index_outlier_cells=8`, `growth_vs_index_unique_outlier_cells=4`, `max_abs_diff=0.339867`, `growth_vs_index_ok=true` — **nilai sumber tidak diubah**. **Catatan:** audit Silver hanya membandingkan pasangan `qoq` (2.432 pasangan); audit pra-freeze 2026-11-18 menambahkan pasangan `yoy` (1.824 pasangan) dan menemukan **8 baris anomali tambahan** (`yoy` 2023Q2) | `data/audit/silver_bi_validation.json`; `docs/gold_pre_freeze_audit.md` §4 |
| B7 | Penyebab **kota** tidak dijelaskan sumber: metadata §5.4 menyebut perbedaan metode *bobot kota untuk indeks komposit nasional*, sementara SAMARINDA adalah seri kota. Sumber tidak menyebut SAMARINDA sama sekali | metadata §5.4 + PDF `SHPR_Tw_III_2026.pdf` |
| B8 | Silver v2 **belum** menandai sel-sel ini: `qc_flag` yang ada hanya `carried_forward` / `ok`; anomali baru terlihat lewat cross-check indeks↔pertumbuhan | `scripts/build_silver_bi.py:74-84`, `data/silver/bank_indonesia/fact_price_growth` |

### 4.3 Opsi

| Opsi | Isi | Kelebihan | Risiko |
|---|---|---|---|
| **A** | Simpan nilai sumber apa adanya; **tandai** 16 baris di Gold: `qc_flag='anomaly_rebase_2002_2018'`, `is_index_consistent=false`, `anomaly_note` (kutipan metadata §5.4), `anomaly_class='source_published_vs_index_inconsistent'` | Tidak mengubah observasi sumber (aman secara metodologis); jejjak penuh; data tetap dipakai untuk analisis yang tidak bergantung pertumbuhan | 16 baris tetap terlihat sebagai angka pertumbuhan yang salah → harus ada filter/QC di lapisan analisis & dashboard |
| **B** | Karantina 16 baris dari tabel Gold (masih ada di tabel QC, tapi tidak tampil di view default) | Melindungi dashboard & model dari nilai tak konsisten | Data hilang dari jalur utama tanpa penjelasan di tempat consumption; 16 baris dari 4.864 (0,33%) |
| **C** | Hitung ulang pertumbuhan dari indeks dan pakai sebagai pengganti nilai sumber | Konsisten dengan indeks | **Melanggar "jangan mengubah nilai sumber"**; hasil bukan angka BI → tidak boleh dipublikasikan sebagai pertumbuhan SHPR |
| **D** | Tidak melakukan apa-apa | Nol usaha | Anomali lolos ke model/forecast tanpa catatan |

### 4.4 Rekomendasi

**Opsi A** untuk penyimpanan, plus kebijakan penggunaan berikut.

**Penyimpanan** (nilai sumber dipertahankan):

- `growth_value_pct` = nilai published BI, tidak diubah.
- Tambah kolom pada tabel Gold: `anomaly_flag='anomaly_rebase_2002_2018'`,
  `qc_flag='anomaly_rebase_2002_2018'`, `is_index_consistent=false`,
  `anomaly_class='published_vs_index_inconsistent'`,
  `anomaly_note="Selisih >0,02 pp terhadap pertumbuhan yang dihitung dari indeks resmi; triwulan
  pertama tahun dasar 2018=100 (metadata BI §5.4)"`, `anomaly_source_ref='data/raw/bank_indonesia/bi_shpr_metadata_2022.pdf#5.4'`.
- 16 baris = `area='SAMARINDA'` ∧ (`growth_type='qoq'` ∧ `period='2022Q3'` ∨ `growth_type='yoy'` ∧
  `period='2023Q2'`) ∧ 4 `building_type` × 2 `vintage`.

**Kebijakan penggunaan untuk analisis & peramalan** (tanpa mengubah nilai sumber):

1. **Jangan pakai** `growth_value_pct` SAMARINDA `qoq` 2022Q3 maupun `yoy` 2023Q2 sebagai fitur
   model, benchmark, atau pembanding.
2. **Boleh pakai** `index_value` SAMARINDA (indeks tidak menunjukkan anomali: rekomputasi
   antar-kuartal lain identik).
3. Bila model butuh pertumbuhan 2022Q3 SAMARINDA: pakai QoQ **yang dihitung dari indeks resmi**,
   simpan sebagai kolom terpisah `growth_value_pct_derived_from_index` dengan
   `derivation='recomputed_from_published_index'` — bukan menimpa `growth_value_pct`.
4. Untuk peramalan: gunakan data mulai 2022Q4 untuk model SAMARINDA (membuat 2022Q3 titik
   pemisah), atau tambahkan dummy `anomaly_rebase_2002_2018` pada model yang dilatih
   dengan data penuh.
5. Compare antar-wilayah pada 2022Q3: pakai indeks, bukan pertumbuhan.
6. Dokumentasikan di DQ table (`gold_price_growth_qc` atau `gold_geography_exceptions` —
  (tabel mana pun yang disetujui)) dan di dashboard: 2022Q3 SAMARINDA tidak bisa dipakai untuk
   perbandingan pertumbuhan.

**Catatan validator (tambahan):** ambang `growth_vs_index` 0,02 pp cocok untuk vintage 2025Q3
(presisi penuh) tetapi **terlalu ketat untuk vintage 2026Q3** (indeks dibulatkan 2 desimal →
selisih pembulatan sampai 0,012 pp pada area normal). Rekomendasi: ambang 0,05 pp untuk vintage
2026Q3, atau toleransi berbasis pembulatan; tetap 0,02 pp untuk 2025Q3. Ini **perubahan
validator**, bukan perubahan data.

**Revisi 2026-11-18 (tinjauan manusia): flag wajib dihitung algoritma, bukan daftar hardcode.**
1. ambil `fact_price_index` (`base_year=2018`) dan `fact_price_growth` untuk area `SAMARINDA`;
2. hitung ulang pertumbuhan dari indeks — `qoq` → basis triwulan sebelumnya (Q1 memakai Q4 tahun
   sebelumnya), `yoy` → basis triwulan sama tahun sebelumnya;
3. `Δ = published_growth_pct − recomputed_growth_pct`;
4. **flag bila `|Δ| ≥ 0,05` poin persen** → `anomaly_flag='anomaly_rebase_2002_2018'`,
   `qc_flag='anomaly_rebase_2002_2018'`, `is_forecasting_eligible=false`.

Dengan ambang 0,05 pp tepat **16 baris** terflag (Δ = 0,0823–0,3481 pp) dan tidak ada baris lain
(bukti: `data/audit/gold_pre_freeze_audit/bi_growth_recomputed.csv`, 4.104 baris rekomputasi).
**Validator wajib mencakup `qoq` DAN `yoy`** — validasi Silver 2026-11-17 hanya membandingkan
pasangan `qoq` (2.432) → `yoy` menambah 8 baris. Nilai asli dipertahankan; indeks asli dan
seluruh baris Samarinda **tidak** dihapus.

### 4.5 Yang masih perlu persetujuan manusia

- [ ] Setuju penyimpanan: flag di Gold, nilai sumber dipertahankan (Opsi A)?
- [ ] Setuju kebijakan penggunaan poin 1–6 (terutama: bolehkah `growth_value_pct_derived_from_index`
      dipakai di produksi/analisis)?
- [ ] Setuju penyesuaian ambang validator BI (0,02 → 0,05 pp untuk vintage 2026Q3)?
- [ ] Nama tabel QC: `gold_price_growth_qc` (baru) vs gabung ke `gold_geography_exceptions`?

### 4.6 Dampak ke desain Gold & pipeline

- `gold_price_growth`: menambah 4 kolom QC/anomali; 8 baris tersaring otomatis lewat `qc_flag`.
- `gold_quality_rules.md`: aturan baru (mis. V-50: "sel growth yang flagged tidak boleh dipakai
  sebagai fitur model") + revisi ambang V-27.
- Pipeline: filter di layer serve/analitik, bukan saat ingest (nilai tetap masuk Silver/Gold).

---

## 5. Temuan baru di luar 4 keputusan (perlu keputusan tersendiri)

| # | Temuan | Bukti | Dampak | Usulan |
|---|---|---|---|---|
| **BARU-1** | **12 baris `fact_housing_backlog` (`backlog_1`) punya kolom tergeser**: `value_pct` memuat jumlah RT (ribu), `households_thousand` = NaN. Wilayah: Bojonegoro, Kapuas Hulu, Konawe Kepulauan, Malaka, Pegunungan Arfak, Pegunungan Bintang (2 tahun masing-masing) — **STATUS 2026-11-18: SUDAH DIPERBAIKI** (nilai kini di kolom benar; nama wilayah rusak juga dibersihkan) | PDF StatPer 2026 baris `2791:Kab. Bojonegoro 0,97 NA 3,38 NA`; Silver `qc_flag='source_label_repaired'` | Angka salah di Silver; akan terbawa ke Gold | Perbaiki ekstraktor Silver (NA-aware). **Tidak boleh diperbaiki di Gold** — sudah dilakukan di Silver (T09/T10: 0 mismatch) |
| **BARU-2** | **30 baris Silver `backlog_1` hilang** (15 wilayah × 2 tahun) karena `flush()` membuang baris dengan <2 angka — **STATUS 2026-11-18: SUDAH DIPERBAIKI** (30 baris kembali dengan nilai NULL + status sumber `missing_source_na`/`missing_source_dash`) | 15 wilayah B5 | Cakupan 499/514, bukan kesalahan definisi | Perbaikan ekstraktor yang sama — sudah dilakukan |
| **BARU-3** | Klaim dokumen "dua tipe backlog punya cakupan berbeda (499 vs 514 baris sumber)" **salah**: cakupan sumber identik 514/514; selisihnya 15 wilayah tanpa nilai (BARU-2) | B2, B5 | Salah memandu desain Gold | Koreksi di `gold_data_contracts.md`, `gold_join_matrix.md`, `gold_dashboard_mapping.md`, `silver_readiness_for_gold.md` |
| **BARU-4** | **SUP-002/SUP-003/SUP-005 (snapshot per wilayah, tanpa tanggal) belum masuk Silver** — padahal totalnya = headline resmi 3.390.002 | B6, B7 | Sumber terdekat "kondisi per wilayah" terabaikan | Masukkan ke Silver (perlu persetujuan) → lihat D3 Opsi D |
| **BARU-5** | Ambang validator `growth_vs_index` 0,02 pp terlalu ketat untuk vintage 2026Q3 (indeks 2 desimal → diff hingga 0,012 pp) | B5 | Potensi false-positive bila indeks dibulatkan | Ambang per-vintage (lihat §4.4) |
| **BARU-6** | 22 key proyek Silver memuat >1 kecamatan (proyek berbeda tercampur) karena `id_lokasi` tidak dipublikasikan | B8 | Units bisa salah atribusi wilayah | Masukkan `kecamatan` ke key tabel Gold (D3 Opsi A) |
| **BARU-7** | **Recheck D1 (2026-11-18):** klaim "Pasangkayu berada di Kalimantan Tengah" **tidak didukung sumber mana pun**; satu-satunya kode BPS yang menyebut Pasangkayu = 7605 di blok 76 (Sulawesi Barat), Tapera juga menaruhnya di `SULAWESI BARAT`. Penyebab masalah = **vintage** (master dari snapshot 2026-04-30) + **cakupan nilai 7605 tidak terdefinisi di sumber** — bukan skema kode | §1.0 C1–C3, B4–B9 | Alasan rekomendasi D1 berubah; argumen "provinsi salah" harus dibuang | Opsi A tetap; alasan & nama status diperbarui (§1.3, §1.4) |
| **BARU-8** | Payload BPS 2026-11-05 memuat **dua kode berlabel identik** `Tolikara` (9418, 9704); 9418 tanpa baris data | B12 | Membangun master dari snapshot terbaru (Opsi D) menghasilkan label tidak unik | Tetap di Opsi A (master v1 + suksesor berbasis nama) |
| **BARU-9** | Silver backlog punya **36 baris tanpa `geography_code`** = 9 wilayah: 2 struktural (Pasangkayu, Kepulauan Tanimbar) + 7 baris dari 2 label PDF terpotong (`Kab. Bolaang Mongondow` ×4, `Kab. Ogan Komering Ulu` ×3) | B10, T12 | Cakupan per kode = 505 dari 514 wilayah | Sama seperti D1: 2 wilayah struktural menunggu D1; 7 baris terpotong tetap karantina (tidak dipaksakan) |
| **BARU-10** | **Angka "36 baris missing" vs "21 baris tanpa nilai sumber" appearing berbeda** — keduanya benar, level berbeda (§2.7): 21 = baris wilayah sumber dengan celah nilai (15 tanpa nilai + 6 parsial, semua `backlog_1`); 36 = baris fact Silver dengan nilai NULL (18 per tahun) | §2.7; `data/processed/sp2026_backlog_*.csv` vs `data/silver/bps/fact_housing_backlog`; T04/T08 | Salah baca bisa membuat dashboard salah hitung (21 vs 36 baris "hilang") | Gunakan kosakata final §2.7 di semua dokumen; tidak mengubah data |

---

## 6. Ringkasan keputusan yang menunggu persetujuan manusia

> Diperbarui 2026-12-07: D1, D1b, D1-f, D2, D2c, D3, D4, D4b sudah **APPROVED** dan
eksekusi. Yang masih menunggu: **D3b** (SUP-002/003, **OPEN**) serta keputusan dokumen lain
D-3, D-7, D-11, D-12, D-13, D-14 (**PROPOSED**).

| ID | Keputusan | Opsi rekomendasi | Status | butuh persetujuan | Blokir Gold? |
|---|---|---|---|---|---|
| D1 | Master wilayah | A — master v1 514 + tabel suksesor berbasis nama (alasan diperbarui §1.0) | **APPROVED** (2026-12-07) | Sudah disetujui | Tidak (terimplementasi di `dim_wilayah_successor`) |
| D1b | Nama status wilayah unresolved: `unmapped_vintage_2026_renamed` vs `unmapped_post_2026_split` | recheck: `unmapped_vintage_2026_renamed` | **APPROVED** (2026-12-07) | Sudah disetujui | Tidak (kosmetik, tapi affects Q) |
| D2 | Bentuk tabel backlog | A — 1 tabel + `backlog_type` + kolom cakupan | **APPROVED** (2026-12-07) | Sudah disetujui | Tidak (kontrak tabel C terimplementasi) |
| D2c | 21 baris wilayah sumber dengan celah nilai (36 baris fact NULL): dibawa sebagai baris NULL atau cukup di `coverage_note`? | bawa sebagai NULL + status sumber | **APPROVED** (2026-12-07) | Sudah disetujui | Tidak (isi tabel C terimplementasi) |
| D2b | Perbaikan ekstraksi backlog Silver (BARU-1, BARU-2) | **Selesai 2026-11-18** — ekstraktor berbasis posisi + NA-aware; PDF read-only; 17/17 regression PASS | **APPROVED & dieksekusi** | Sudah disetujui | Tidak lagi memblokir |
| D3 | Grain `gold_supply_*_latest` | A — grain proyek + turunan dengan coverage | **APPROVED** (2026-12-07) | Sudah disetujui | Tidak (F1–F5 terimplementasi) |
| D3b | Tambah SUP-002/SUP-003 ke Silver (BARU-4) | Ya | **OPEN** | Ya | Tidak (opsional) |
| D4 | Anomali Samarinda 2022Q3 | A — flag di Gold, nilai sumber dipertahankan | **APPROVED** (2026-12-07) | Sudah disetujui | Tidak (aturan kualitas growth terimplementasi) |
| D4b | Penyesuaian ambang validator BI | 0,05 pp untuk vintage 2026Q3 | **APPROVED** (2026-12-07) | Sudah disetujui | Tidak |
| BARU-3 | Koreksi 4 dokumen Gold/readiness | Koreksi faktual | Tidak (koreksi fakta) | — |

---

## 7. Dampak ke desain Gold & pipeline (ringkas)

| Area Gold | Perubahan yang akan terjadi setelah keputusan |
|---|---|
| `dim_geo` | +1 tabel metadata suksesor (D1) |
| `gold_housing_backlog` | Kontrak baru: `backlog_type`, `indicator_definition`, `coverage_denominator`, `coverage_note`, `is_source_value_missing`, `value_pct_status`, `households_thousand_status`, `source_page`/`source_line`/`source_text` (D2). Silver sudah benar (D2b selesai 2026-11-18): **36 baris fact** bernilai NULL dibaca sebagai NULL (bukan 0); 21 baris wilayah sumber dengan celah nilai (§2.7) |
| `gold_price_growth` | +4 kolom QC/anomali; 16 baris anomali SAMARINDA terflag (D4); aturan "tidak boleh dipakai sebagai fitur model" (D4) |
| `gold_supply_*` | Tabel inti grain proyek (D3); turunan wilayah wajib membawa `coverage_ratio` + staleness; opsional +2 tabel snapshot (D3b) |
| `gold_geography_exceptions` | Kategori baru: `unmapped_vintage_2026_renamed` (2 wilayah struktural, 8 baris), `unmapped_truncated_source_label` (2 label PDF terpotong, 28 baris), `source_value_missing` (36 baris NULL) (D1, D2b) |
| Pipeline Silver | 1 skrip ekstraksi backlog **sudah diperbaiki** (D2b, 2026-11-18); 1 skrip baru SUP-002/003 (D3b, **OPEN**); 1 penyesuaian validator BI (D4b) — perubahan Silver yang tersisa masing-masing perlu persetujuan dan re-run validasi penuh |
| Pipeline Gold | Belum ada tabel Gold yang dibuat — seluruh keputusan di atas harus disetujui lebih dulu |

---

## 8. Apa yang **tidak** dilakukan dalam review ini

- Tidak ada tabel Gold yang dibuat.
- Tidak ada file `data/raw/**` yang diubah — checksum 33/33 tetap cocok (T16).
- Tabel Silver **non-backlog** tidak berubah sama sekali — fingerprint isi identik untuk 17 dari 18
  tabel Silver (T15); hanya `bps/fact_housing_backlog` yang berubah (2.182 → 2.212 baris).
- Tidak ada kode wilayah, nama wilayah, atau angka yang dibuat/rekayasa; bagian yang buktinya
  tidak cukup ditulis eksplisit (§1.3 Opsi B, §4.2 B7).
- Tidak ada nilai sumber yang diubah menjadi 0; tidak ada nilai sumber yang dihapus; tidak ada
  baris yang dipaksakan ke kode wilayah yang tidak pasti (2 label PDF terpotong tetap karantina).
- Rekomendasi di dokumen ini **belum** merupakan keputusan yang disetujui.

---

## 9. Gold Decision Freeze Preparation (2026-11-18)

Tahap ini **menerapkan** D1–D4 sebagai **usulan (PROPOSED)** ke dokumen desain Gold dan menyiapkan
rencana implementasi. `data/raw` dan `data/silver` tidak diubah.

**Status 2026-12-07:** D1–D4 naik ke **APPROVED** dan dieksekusi — 10 tabel Gold Parquet
(49.394 baris) dibangun, validator 132 PASS / 0 WARNING / 0 FAIL.

| Keputusan | Usulan | Status | Dokumen yang diperbarui |
|---|---|---|---|
| D1 master wilayah | Master v1 514 + `dim_wilayah_successor` (nama-based, tanpa kode baru) + status unresolved | **APPROVED** (2026-12-07) | `gold_layer_design.md` §5/§7, `gold_data_contracts.md`, `gold_join_matrix.md`, `gold_quality_rules.md` |
| D2 backlog | Satu tabel + `backlog_type` + `coverage_denominator`/`coverage_note` + NULL berstatus | **APPROVED** (2026-12-07) | idem + `silver_readiness_for_gold.md` |
| D3 Tapera | Grain proyek; state ≠ stok; event ≠ stok; SUP-002/003 terpisah | **APPROVED** (2026-12-07) (SUP-002/003 **OPEN**) | idem |
| D4 Samarinda | Nilai asli + anomaly flag + 16 baris di luar forecasting | **APPROVED** (2026-12-07) | idem |
| — | Rencana implementasi Gold | — | `docs/gold_implementation_plan.md` (baru) |

Teks usulan yang diajukan: `docs/gold_decision_freeze.md`.

Rujukan angka tunggal (Silver v3): `data/audit/gold_design/silver_schema_freeze.{json,md}`,
`docs/silver_backlog_remediation_report.md`, `data/audit/backlog_reconciliation.csv`,
`data/audit/backlog_regression_report.md` (17/17 PASS).

**Audit pra-freeze 2026-11-18** (`docs/gold_pre_freeze_audit.md`): D1 **WARNING**, D2 **PASS**,
D3 **WARNING**, D4 **ERROR (cakupan sel)**. Koreksi faktual yang sudah diterapkan ke dokumen:
cakupan anomali Samarinda 8 → **16 baris** (`qoq` 2022Q3 + `yoy` 2023Q2), "33.870 proyek
distinct" → **33.870 nama proyek** (34.470 kombinasi unik), `event_id` **tidak unik**
(274.822 distinct / 274.825 baris), `metric_basis`/`state_year` = kolom **turunkan Gold** pada
tabel proyek, dan cakupan tabel suksesor 3 baris (hanya ganti-nama; 26 entri Papua ganti-kode
= item terbuka **D1-e**). Status keputusan **tidak** berubah oleh audit ini.

**Revisi tinjauan manusia 2026-11-18** (`docs/gold_human_decision_review.md`): kontrak D1–D4
direvisi — D1 (kandidat `join_eligible=false`, Toba metadata, D1-e 26 entri Papua), D2 (kalimat
`coverage_note` dikunci; ledger 2.224 vs tabel Silver 2.212), D3 (PK surrogate `supply_event_key`,
`record_fingerprint`, `duplicate_class`, aturan `metric_basis`/`state_year`, penamaan metrik), D4
(16 baris, algoritma ambang 0,05 pp, validator qoq & yoy). Item **D1-e**, **D3-f**, **D3-g**
ikut ditutup.

**Persetujuan manusia 2026-12-07:** seluruh butir P1–P16 diverifikasi terhadap artefak repo dan
ditandatangani. D1, D1-e, D1-f, D2, D3, D3-f, D3-g, D4 → **APPROVED**. Tabel Gold dibangun
(10 tabel Parquet, 49.394 baris); validator 132 PASS / 0 WARNING / 0 FAIL.

**Yang masih membutuhkan persetujuan manusia (per 2026-12-07):**

1. **D3b** — SUP-002/SUP-003 ke Silver (**OPEN**, opsional, tidak memblokir).
2. Keputusan dokumen lain: D-3 (kode kecamatan, **OPEN**), D-7, D-11, D-12, D-13, D-14 (**PROPOSED**).

D-14 (cakupan `gold_supply_project_event`) tetap **PROPOSED**: tabel event penuh di luar daftar
target Gold yang dibangun; tabel `gold_supply_project_latest` (34.470 baris) yang dipakai.
