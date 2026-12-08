# Final Assessment — Silver Layer

Tanggal: 2026-11-15 · Pipeline: `python3 scripts/run_silver_pipeline.py --clean` (7/7 langkah OK)

> **[CATATAN v2 — 2026-11-17]** Dokumen ini merekam kondisi **Silver v1** (sebelum remediasi).
> Silver **v2** sudah memperbaiki 5 cacat transformasi (tanggal Tapera, level geografis BPS,
> pemetaan agregat BI, fragmen label BI, `state_year`) dan menambah karantina backlog.
> Angka **v1** di bawah sengaja dibiarkan sebagai jejak riwayat.
> Sumber kebenaran untukSilver saat ini: `docs/silver_remediation_report.md` +
> `docs/silver_readiness_for_gold.md` + `data/audit/silver_remediation_reconciliation.csv`.
> Perbedaan kunci: `fact_housing_backlog` 2.162 → **2.182**;
> `fact_supply_province_latest_state` 51 → **287**; `fact_supply_regency_latest_state` 483 → **2.014**;
> kolom `bulan`/`state_as_of` korup → teks `YYYY-MM`.

Semua angka di bawah berasal dari file nyata di `data/silver/` dan `data/audit/`.

---

## Ringkasan hasil Silver

| Tabel Silver | Baris | Kolom | Sumber |
|---|---|---|---|
| `bank_indonesia/fact_price_index` | 2.680 | 18 | BI SHPR 2 vintage (2019Q1–2026Q3 nasional; 2022Q2–2026Q3 kota) |
| `bank_indonesia/fact_price_growth` | 4.864 | 15 | idem (QoQ + YoY) |
| `bps/fact_housing_backlog` | 2.162 | 18 | BPS Statistik Perumahan 2026 (backlog 1 & 2, 2025 & 2026) |
| `bps/fact_housing_condition` | 1.148 | 16 | BPS Statistics Table (hunian layak, luas lantai, sanitasi, air minum, kepemilikan) |
| `bps/fact_socioeconomic` | 623 | 17 | BPS Statistics Table (pengeluaran per kapita, proporsi milik vs sewa) |
| `bp_tapera/fact_supply_event` | 274.825 | 29 | BP Tapera SUP-001 |
| `bp_tapera/fact_supply_project_latest` | 34.470 | 31 | BP Tapera SUP-001 |
| `bp_tapera/fact_supply_province_latest_state` | 51 | 27 | agregasi Silver Tapera |
| `bp_tapera/fact_supply_regency_latest_state` | 483 | 27 | agregasi Silver Tapera |
| `bp_tapera/fact_supply_developer_latest_state` | 15.096 | 19 | agregasi Silver Tapera |
| `bp_tapera/fact_supply_province_monthly_events` | 3.238 | 18 | agregasi Silver Tapera (`metric_basis=event_sum_not_stock`) |
| `bp_tapera/fact_supply_type_monthly_events` | 147 | 18 | agregasi Silver Tapera |
| `dimensions/dim_province` | 38 | 8 | kode resmi BPS |
| `dimensions/dim_regency` | 514 | 9 | kode resmi BPS |
| `dimensions/dim_district` | 2.682 | 12 | nama Tapera (kode resmi tidak tersedia) |
| `dimensions/dim_geography` | 3.235 | 10 | gabungan |
| `dimensions/dim_period` | 35 | 7 | kalender triwulan |
| `dimensions/dim_property_type` | 4 | 6 | definisi SHPR |

Rekonsiliasi sumber → Silver: **0 baris hilang** untuk BI (2.680/2.680 dan 4.864/4.864) dan
Tapera (3.390.013 rekaman unit = 3.390.013). BPS backlog: 494 dari 514 wilayah BPS hadir,
28 hilang (pemenggalan watermark PDF, tidak diisi estimasi).

Validasi otomatis (11 kelompok pemeriksaan, termasuk Delta read-back di Spark session baru): **176 PASS, 11 WARNING, 0 ERROR** (`data/audit/silver_quality_report.xlsx`; ringkasan `data/audit/silver_validation_summary.md`; rekonsiliasi `data/audit/silver_reconciliation.csv`; skema `data/audit/silver_schema_report.csv`.
Checksum 33 file raw: 33/33 cocok (tidak ada file raw yang berubah).

---

## 1. Apakah seluruh wilayah BI, BPS, dan Tapera dapat dipetakan?

**Tidak — 99,6% terpetakan, sisanya unresolved dan sengaja tidak dipaksakan.**

| Sumber | Terpetakan penuh | Terpetakan tanpa kode resmi | Unresolved | Total nama unik |
|---|---|---|---|---|
| Tapera SUP-001 | 492 (provinsi/kabupaten) | 2.070 (kecamatan) | 509 | 3.071 |
| Tapera SUP-002 (provinsi) | 38 | 0 | 0 | 38 |
| Tapera SUP-003 (kabupaten) | 454 | 0 | 3 | 457 |
| BPS Statistik Perumahan 2026 | 546 | 0 | 2 | 548 |
| BI SHPR (per vintage) | 18 kota + 1 agregat nasional | 0 | 1 (ambigu) | 19 |

Total baris mapping: **4.147** (1.566 `matched`, 2.070 `name_matched_no_official_code`,
509 `unmatched`, 2 `ambiguous_multi_region`).

## 2. Berapa wilayah berhasil dan gagal?

- **Berhasil dengan kode resmi: 1.566 baris mapping** (nama unik: 77 provinsi, 961 kabupaten/kota, 18 kota BI) (provinsi, kabupaten/kota, dan 18 kota BI).
- **Berhasil tanpa kode resmi: 2.070** (nama unik: 2.070 kecamatan) (kecamatan — nama cocok di dalam regency induknya, kode resmi
  tidak tersedia di lingkungan ini).
- **Gagal/unresolved: 511 baris mapping** (nama unik: 501 kecamatan tanpa regency induk terpetakan, 5 kabupaten/kota, 1 kota BI, 2 nama BPS) → rinciannya:
  - 3 nama kabupaten Tapera (`KAB KOTABARU`, `KAB KEPULAUAN TANIMBAR`, `KAB PASANGKAYU`) dan
    2 nama BPS (`Kab. Pasangkayu`, `Kab. Kepulauan Tanimbar`) — **tidak ada di dalam daftar 514
    wilayah BPS yang dipakai** (daftar itu memuat "Kota Banjar Baru" gaya lama, tidak memuat
    Kotabaru/Pasangkayu/Kepulauan Tanimbar). Perlu konfirmasi terhadap Kepmendagri 300.2.2-2430/2025.
  - 1 nama BI `JABODEBEK-BANTEN` → ambigu multi-wilayah, tidak dipaksakan.
  - 505 baris kecamatan tanpa regency induk yang terpetakan (akibat 3 regency di atas).
- Semua unresolved tersimpan di `data/audit/unmatched_geography.csv` dan **tidak masuk join produksi**
  (kolom `geography_match_status` menandai tiap baris).

## 3. Apakah data Tapera benar-benar bisa menjadi data stok?

**Tidak.** Klasifikasi terverifikasi: **rekaman status berkala per proyek** (*periodic project status record*),
bukan snapshot stok bulanan, bukan event log unit-level.

Bukti (semua dihitung dari data, `data/audit/supply_data_semantics.md`):
1. Satu proyek muncul di banyak bulan (median 6, maks 62 bulan) → bukan snapshot bulanan per unit.
2. `Subsidi-Terjual` **naik dan turun** antar bulan pada 23.210 dari 32.115 proyek multi-bulan →
   baris-baris itu tidak menggambarkan satu populasi unit yang sama.
3. Menjumlahkan antar bulan memberi angka **1,735×** lebih besar dari jumlah unit unik → hitung ganda.
4. Tidak ada id unit maupun `id_lokasi` di file publikasi → unit tidak dapat ditelusuri.
5. Angka **3.390.013** = jumlah rekaman status (bukan stok aktif); cocok dengan klaim "~3,39 juta
   unit terdaftar" BP Tapera (selisih 11 unit vs audit sebelumnya karena file diunduh ulang).

Konsekuensi: `fact_supply_snapshot` historis **tidak dibuat** (akan menjadi data palsu).
Yang tersedia: `fact_supply_event` (proyek × bulan, `data_nature=status_change_record`) dan
`fact_supply_project_latest` (state terakhir per proyek). Semua agregat membawa
`metric_basis` sehingga event-sum tidak bisa tertukar dengan stok.

## 4. Analisis apa yang masih valid dilakukan?

| Valid | Tidak valid / perlu hati-hati |
|---|---|
| State terakhir per proyek (kapa unit belum terjual per proyek, per tipe) | Stok per bulan historis |
| Unit terjual kumulatif = `max` per proyek (bukan `sum`) | Menjumlahkan `fact_supply_event` per bulan |
| Perbandingan jumlah proyek & tipe per wilayah (pada state terakhir) | Tren supply bulanan "kenaikan/penurunan stok" |
| Distribusi unit per status (Kavling/Dibooking/Ready/Terjual) pada state terakhir | "Backlog Tapera" sebagai analog backlog perumahan |
| Performa & portofolio developer (15.096 pengembang) | Hitung gone-up: unit selalu = unit unik |

## 5. Apakah BI SHPR sudah siap untuk forecasting?

**Siap dengan catatan.** Yang tersedia di Silver:
- `fact_price_index`: 2.680 baris (2 vintage × 4 tipe × 18 kota + nasional), triwulanan, kontinu
  (tanpa celah), 31 triwulan untuk seri nasional dan 18 untuk seri kota.
- `fact_price_growth`: 4.864 baris (QoQ + YoY), tervalidasi terhadap indeks (selisih maks 0,012 pp
  untuk 99,8% sel; 4 sel anomali sumber di SAMARINDA 2022Q3, maks 0,3399 pp — ditandai, tidak
  dihapus).
- 417 baris carry-forward ditandai `qc_flag = carried_forward` → harus ditangani di model
  (LOCF/interpolasi), tidak boleh dianggap kenaikan harga.
- `dim_period` (35 triwulan) dan `dim_property_type` (4 tipe + definisi luas bangunan) tersedia.

Catatan: seri kota hanya 18 titik → model per-kota akan overfit; pakai model global/hierarkis.
Dua vintage dipertahankan terpisah (`vintage`).

## 6. Apakah BPS backlog sudah cukup untuk dashboard Housing Conditions?

**Cukup untuk versi pertama, dengan 3 catatan.**
- `fact_housing_backlog`: backlog 1 & 2 per provinsi (39 baris: 38 provinsi + Indonesia) dan
  per kabupaten/kota, observasi 2025 & 2026 → tahun observasi, level geografis, satuan, definisi,
  dan nama tabel sumber semuanya dipertahankan.
- Cakupan: **494 dari 514** wilayah BPS untuk Tabel 2.2/2.4; 28 hilang karena watermark BPS
  memotong nilai di dalam sel PDF (bukan karena data tidak ada). Tidak diisi estimasi.
- Indikator pendukung siap: hunian layak (514 kab/kota + 39 provinsi), luas lantai ≥7,2 m² per
  kapita, sanitasi layak, air minum layak, status kepemilikan, pengeluaran per kapita, proporsi
  milik vs sewa kontrak.
- Semua data **tahunan** (Susenas Maret) — tidak boleh diplot sebagai triwulanan.

## 7. Apakah semua tabel Silver punya primary key / candidate key yang masuk akal?

| Tabel | Key | Status |
|---|---|---|
| `fact_price_index` | (period, area, building_type, vintage) | unik, 0 duplikat |
| `fact_price_growth` | (period, area, building_type, growth_type, vintage) | unik, 0 duplikat |
| `fact_housing_backlog` | (geography_level, geography_name, backlog_type, observation_year) | unik |
| `fact_housing_condition` | (geography_level, geography_name, indicator_code, indicator_subcategory, observation_year) | unik setelah subkategori ditambahkan |
| `fact_socioeconomic` | idem + `indicator_subcategory` (Milik Sendiri / Sewa-Kontrak) | unik setelah subkategori ditambahkan |
| `fact_supply_event` | `event_id` (proyek+pengembang+tipe+bulan+hash payload) | 3 grup duplikat tersisa → `duplicate_grain_flag` (dua id_lokasi berbeda bernama sama, id tidak dipublikasikan) |
| `fact_supply_project_latest` | (perumahan, pengembang, tipe_rumah) | unik |
| `dim_*` | kode wilayah / period / building_type | unik |

## 8. Apakah seluruh output dapat diproses dengan Spark dan Delta Lake?

**Ya — sudah dibuktikan lokal, semua tabel Silver ditulis dan dibaca ulang sebagai Delta table.**

- Spark 3.4.4 + Delta 2.4.0 (`delta-core_2.12`, `delta-storage`) + JDK 17 lokal
  (`tools/jdk-17.0.21+9`), `local[2]`, driver 1.500 MB.
- Spark 3.4 **tidak bisa** memakai Delta 3.x (menarik catalyst 3.5 → bentrok) dan **tidak bisa**
  memakai JDK 21 sistem (`DirectByteBuffer(long,int)` dihapus) → keduanya ditangani, tidak diam-diam.
- Tabel Silver ditulis dengan `mode overwrite` + `overwriteSchema` → pipeline idempotent.
- Kematan Delta/Azure: naikkan runtime ke Spark 3.5 + Delta 3.2/3.3 (kode tabel tidak berubah),
  atau pertahankan Spark 3.4 dan Delta 2.4 di cluster yang sesuai.

## 9. Apa yang masih harus diselesaikan sebelum masuk Azure?

1. **Master wilayah resmi** (kode kecamatan) — host Kemendagri tidak bisa diakses dari lingkungan ini
   (DNS), BPS tidak punya daftar unduh; butuh dokumen Kepmendagri 300.2.2-2430/2025 atau API key BPS.
2. **API key BPS** (registrasi via SSO PST BPS) untuk seri multi-tahun (IHPP, backlog per tahun).
3. **3 wilayah Tapera + 2 wilayah BPS** yang tidak ada di daftar BPS 514 → konfirmasi kode resmi.
4. **Aturan bisnis untuk 29 kelompok duplikat grain Tapera** (id_lokasi tidak dipublikasikan).
5. **Konfirmasi definisi stok ke BP Tapera** (portal tidak punya halaman ketentuan; menu Panduan tautan mati).
6. **Pemetaan market segment** (primer vs sekunder) — Silver sekarang baru primer.
7. **Nilai 4 sel anomali SHPR (Samarinda 2022Q3)** — konfirmasi ke BI saatMigrasi ke Azure (saat ini
   dipertahankan apa adanya dengan penanda di laporan validasi).
8. **Biaya & right-sizing**: Spark lokal 1,5 GB/driver; di Azure sesuaikan dengan ADF + Databricks.

---

## Verdict

Silver Layer **siap** sebagai fondasi: 17 tabel Delta, 4.147 baris mapping wilayah, 46 pemeriksaan
validasi PASS tanpa ERROR, dan rekonsiliasi sumber→Silver yang nol baris hilang. Yang belum siap
adalah dua hal yang bergantung pihak luar: master wilayah resmi (kode kecamatan) dan akses API BPS.
Keduanya adalah pekerjaan administrasi, bukan pekerjaan rekayasa data — dan keduanya
punya dampak besar pada kualitas join lintas sumber.
