# Laporan Penyelesaian Person 1 — Data Engineering (LOCAL-FIRST)

Tanggal: 2026-11-18
Lingkup: Mandat "COMPLETE PERSON 1 DATA ENGINEERING (LOCAL-FIRST)" — Phase 1 s.d. 5.

---

## 1. Ringkasan eksekusi

| Phase | Hasil |
|---|---|
| Phase 1 — Finalisasi & implementasi Gold | **Selesai.** 10 tabel Gold dibangun ke Parquet lokal (9 tabel target + tabel karantina). |
| Phase 2 — Pipeline lokal Raw→Bronze→Silver→Gold→Parquet | **Selesai.** Entry point 5 tahap, log per tahap, exit code, idempotensi, backup otomatis. |
| Phase 3 — Data handoff untuk Anggota 2 | **Selesai.** Kamus data + panduan handoff + API lokal (inti `route()` portabel ke Azure Functions). |
| Phase 4 — Uji end-to-end | **Selesai.** Build, read-back Parquet, validator kontrak, 3x run pipeline (idempotensi), Silver & Raw tidak berubah, query contoh diuji. |
| Phase 5 — Dokumentasi | **Selesai.** 5 dokumen (panduan pipeline, kamus data, handoff, laporan uji, laporan ini). |

Tidak ada resource cloud dibuat. Tidak ada langganan, akun, atau layanan
berbayar. Tidak ada tabel Silver yang diubah. Tidak ada file raw yang diubah.

---

## 2. Tabel Gold yang dibangun

Lokasi semua output: `data/gold/parquet/<nama_tabel>.parquet` (Parquet, snappy).

| # | Tabel | Baris | Grain | Sumber Silver | Status keputusan |
|---|---|---|---|---|---|
| 1 | `dim_geo` | 3.235 | satu baris per wilayah | `dimensions/dim_geography` + dim_province/regency | `provisional_pending_D1f` |
| 2 | `dim_wilayah_successor` | 32 | (nama_baru, nama_lama) | bukti D1/D1-e (bukan tabel Silver) | `provisional_pending_D1` |
| 3 | `dim_period` | 117 | (period_type, period_key) | `dimensions/dim_period` + turunan Tapera/BPS | `provisional_pending_D1` |
| 4 | `gold_price_index` | 2.680 | (area, building_type, period, vintage) | `bank_indonesia/fact_price_index` | `approved_contract_A` |
| 5 | `gold_price_growth` | 4.864 | (…, growth_type) | `bank_indonesia/fact_price_growth` | `provisional_pending_D4` |
| 6 | `gold_housing_backlog` | 2.212 | (level, nama, occurrence, tipe backlog, tahun) | `bps/fact_housing_backlog` | `provisional_pending_D2` |
| 7 | `gold_housing_condition` | 1.148 | (level, nama, indikator, tahun) | `bps/fact_housing_condition` | `approved_contract_D` |
| 8 | `gold_socioeconomic` | 623 | (level, nama, indikator, subkategori, tahun) | `bps/fact_socioeconomic` | `approved_contract_E` |
| 9 | `gold_supply_project_latest` | 34.470 | (perumahan, pengembang, tipe, kecamatan) | `bp_tapera/fact_supply_project_latest` | `provisional_pending_D3_D3g` |
| 10 | `gold_geography_exceptions` | 13 | per (tabel, jenis, wilayah) | semua fact Gold | karantina (D1/D2/D4) |

Jumlah baris Gold = jumlah baris Silver sumber untuk 9 tabel fact/dimensi
terpeta (fan-out 0 pada semua join ke `dim_geo`).

Catatan hash: `gold_geography_exceptions` punya kolom `exception_detected_at_utc`
(jam deteksi karantina) sehingga sha256 *file*-nya berubah tiap build. Karena itu
fingerprint membandingkan sha256 *konten stabil* (kolom waktu build dikecualikan);
9 tabel lain identik byte-per-byte.

---

## 3. Cara menjalankan pipeline

```bash
cd <path-repo-ini>
python3 scripts/run_gold_pipeline.py          # raw -> silver -> gold -> validate -> finger
python3 scripts/run_gold_pipeline.py --force   # paksa build ulang Gold
python3 scripts/run_gold_pipeline.py --stages validate finger
```

Komponen:

| Script | Fungsi |
|---|---|
| `scripts/_gold_lib.py` | surrogate key deterministik, tulis Parquet, fingerprint, normalisasi nama |
| `scripts/_gold_build.py` | builder semua tabel Gold (fungsi murni, tanpa I/O Spark di luar pembacaan Silver) |
| `scripts/build_gold.py` | CLI build: `--all`, `--stage {dimensions,price,bps,supply}`, `--tables ...` |
| `scripts/validate_gold.py` | 127 uji kontrak (T-* dari dokumen kontrak) |
| `scripts/run_gold_pipeline.py` | entry point pipeline 5 tahap |
| `scripts/gold_api.py` | API lokal (stdlib), inti `route()` portabel ke Azure Functions |
| `scripts/generate_gold_data_dictionary.py` | generate kamus data dari Parquet |
| `scripts/generate_gold_test_report.py` | generate laporan uji dari artefak run |

Detail lengkap: `docs/local_pipeline_guide.md`.

---

## 4. Hasil pengujian

| Uji | Hasil |
|---|---|
| Build 10 tabel Gold | OK — jumlah baris sesuai kontrak |
| Read-back Parquet | OK — 10/10 tabel terbaca |
| Validator kontrak | 127 uji: **120 PASS, 4 WARNING, 0 FAIL**. Keempat WARNING = keputusan manusia tertunda (D1-f, D2, D3/D3-g, D4) |
| Idempotensi | 3 run berturut-turut (G rebuild, H rebuild, I tanpa `--force`): G dan H menghasilkan konten 10 tabel identik (`identical_to_previous_run=True`, kolom waktu build dikecualikan); run I melewati build Gold (SKIP) |
| Penanganan error | Tahap gagal menghentikan pipeline dengan exit code 1 dan status FAILED tercatat di `gold_pipeline_runs.csv` (terbukti saat satu tahap build gagal) |
| Silver tidak berubah | Digest isi 18 tabel Silver identik dengan baseline pasca-CACM (`silver_content_fingerprint.json`: 18/18, 0 berbeda); digest file `data/silver/` (420 file, combined `b665096448cc4da5…`) tidak berubah antar run |
| Raw tidak berubah | Checksum 33 file raw OK tiap run |
| Akses data | `gold_api.py --selftest` → 14/14 rute OK |

Rincian: `docs/local_pipeline_test_report.md`, artefak di `data/audit/gold/`.

---

## 5. Status kualitas data

- **Nilai hilang tidak pernah diganti 0.** 36 baris backlog bernilai NULL
  (nilai sumber hilang) dengan status sel eksplisit (`missing_source_na`,
  `missing_source_dash`, `missing_source_ellipsis`, `missing_source_empty`,
  `approx_zero_source`) dan `is_source_value_missing=true`.
- **Setiap NULL geografi punya alasan**: `validation_status` / `geography_status`
  / `exception_type` di `gold_geography_exceptions`.
- **Seri multi-wilayah tidak dipaksa jadi satu kota**: `GABUNGAN 18 KOTA` dan
  `JABODEBEK-BANTEN` punya `geography_code` NULL,
  `series_type='multi_city_aggregate'`.
- **Semantik "bukan stok" ditegakkan**: `gold_supply_project_latest`
  `metric_basis='latest_recorded_state_not_stock'`, `is_stock_snapshot=false`,
  plus `age_months`/`is_stale` untuk Ukuran kedalaman data.
- **IHPR Primer (BI) terpisah dari IHPP (BPS)**: hanya indeks SHPR/IHPR Primer
  yang diimpor (`index_type='IHPR_Primer'`); tidak ada campuran basis indeks.
- **Periode observasi vs waktu refresh dibedakan**: `observation_year` +
  `observation_period_type='annual'` untuk fact BPS; `state_as_of`/`state_year`/
  `age_months` untuk Tapera; `vintage` (2025Q3 / 2026Q3) untuk BI.
- **Provenance per tabel/baris**: `source_table`, `source_file`,
  `source_dataset`, `source_institution`, `retrieved_at_utc`, `metric_class`,
  `metric_basis`.
- **Anomali sumber ditandai, nilai tidak diubah**: 16 baris SAMARINDA
  (`anomaly_flag='anomaly_rebase_2002_2018'`, `is_forecasting_eligible=false`),
  dihitung algoritma (rekomputasi qoq/yoy dari `fact_price_index`, ambang
  0,05 poin persen).

---

## 6. Backlog yang tersisa (butuh keputusan manusia)

| ID | Isu | Dampak | Saran |
|---|---|---|---|
| D1-f | Primary key final `dim_geo` belum ditandatangani. Digunakan surrogate deterministik dengan grain terbukti-unik: berkode → (level, kode); tanpa kode → (level, parent_code, nama mentah). 91 grup duplikat `(level, name_key)` dihindari. | Tabel tetap valid & konsisten; hanya statusnya provisional | Tanda tangan D1-f; kalau grain disetujui, cukup ubah `scripts/_gold_build.py` dan rebuild Gold |
| D1 (b) | Status masuk Gold untuk `dim_wilayah_successor` & `dim_period` |Tidak memengaruhi data | Tanda tangan |
| D2 | Kontrak backlog (`geography_status`, `coverage_denominator`, `coverage_note`) |Tidak memengaruhi data | Tanda tangan D2 |
| D3 / D3-g | Tabel proyek supply + kosakata `metric_basis` |Tidak memengaruhi data | Tanda tangan D3 |
| D4 | Aturan anomali rebase 2002-2018 | 16 baris, ditandai eksplisit | Tanda tangan D4 |
| Silver | **Selesai 2026-11-19 (remediasi layer Gold).** 24 baris KAB KOTABARU yang tertinggal tanpa `regency_code` diisi dari registry CACM tervalidasi (`mapping_tapera_geography.csv`: KAB KOTABARU → 6302, `manual_verified`, confidence 1.0, dikonfirmasi korroborasi district `exact_within_parent_regency`). Silver tidak diubah. | 24 dari 34.470 baris kini punya kode kabupaten; sisa 10 baris (Pasangkayu 9 + Kepulauan Tanimbar 1) tetap NULL | Tidak perlu rebuild Silver |

---

## 7. Yang sengaja ditunda (deferred ke cloud)

Bukan kegagalan, bukan bagian penyelesaian lokal:

- Azure Data Factory (orkestrasi), ADLS Gen2 (penyimpanan), Azure Functions
  (runtime API), Azure SQL, Key Vault, Private Endpoint.
- Deployment cloud, CI/CD cloud, scheduling, autentikasi/otorisasi API,
  rate limiting, monitoring cloud.
- Migrasi data historis ke cloud.

Desain dibuat portabel: logika bisnis Gold ada di Python murni
(`scripts/_gold_build.py`), API lokal Already memakai fungsi dispatch
`route(method, path, params)` yang bisa dipetakan satu-ke-satu ke Azure
Functions tanpa mengubah frontend. Penyimpanan cukup diganti dari Parquet lokal
ke ADLS Gen2 tanpa mengubah tabel.

---

## 8. Dokumen yang dihasilkan

| Dokumen | Isi |
|---|---|
| `docs/local_pipeline_guide.md` | lingkungan, peta folder, entry point, tahap & prasyarat, idempotensi, backup, troubleshooting, jejak audit |
| `docs/gold_final_data_dictionary.md` | kamus data lengkap per tabel (kolom, tipe, NULL, peran, contoh nilai) — generated dari Parquet |
| `docs/anggota_2_data_handoff.md` | tabel tersedia, kunci & relasi, kasus penggunaan, contoh query, batas NULL & aturan agregasi, provenance, status keputusan |
| `docs/local_pipeline_test_report.md` | hasil uji end-to-end, fingerprint, riwayat run, bukti Silver/Raw tak berubah, warning & blocker |
| `docs/person_1_completion_report.md` | dokumen ini |

---

## 9. Bukti integritas Silver & Raw

| Artefak | Lokasi |
|---|---|
| Fingerprint Silver (isi 18 tabel, metode `silver_fingerprint.py`) | `data/audit/gold/silver_content_fingerprint.json`, baseline `data/audit/silver_fingerprint_after_cacm.json` (hasil banding: 18/18 identik, 0 berbeda) |
| Digest file `data/silver/` (sha256 per file) | `data/audit/gold/silver_digest.json` |
| Checksum raw | `data/metadata/checksums.csv` (33 file), diverifikasi tiap run |
| Fingerprint Gold (sha256 file + sha256 konten stabil per tabel) | `data/audit/gold/gold_fingerprint.json` |
| Audit build per tabel (baris, kolom, durasi) | `data/audit/gold/gold_build_audit.json` |
| Log pipeline | `data/audit/gold/gold_pipeline.log`, `data/audit/gold/gold_pipeline_runs.csv` |
| Backup Gold sebelum overwrite | `backups/ProjectCloud_gold_<timestamp>/` (atau `PROJECTCLOUD_BACKUP_ROOT`) |
| Backup Silver (remediasi CACM) | `backups/ProjectCloud_geography_cacm_20261118_215302` (lokal Anh1) |

Tidak ada skrip Gold yang menulis ke `data/silver/` atau `data/raw/`;
build Silver tetap punya entry point terpisah dan tidak dipanggil pipeline Gold.
