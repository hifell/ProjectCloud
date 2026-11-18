# Laporan Uji Pipeline Lokal (Gold)

Dibuat otomatis oleh `scripts/generate_gold_test_report.py`.
Sumber artefak run: `data/audit/gold/gold_pipeline_runs.csv`.

## 1. Ringkasan

- Tabel Gold dibangun: **10**
- Uji kontrak Gold: **124 PASS, 4 WARNING, 0 FAIL**
- Silver tidak berubah sejak baseline pasca-CACM: **True**
- Fingerprint Gold run terakhir identik dengan run sebelumnya: **True**

## 2. Tabel Gold dan fingerprint

| Tabel | Baris | Kolom | Ukuran (byte) | sha256 file | sha256 konten stabil |
|---|---|---|---|---|---|
| `dim_geo` | 3235 | 21 | 180926 | `9b4036071acca53c…` | `d2d39af6e540041f…` |
| `dim_period` | 117 | 12 | 11602 | `47e7a6e1a6ff2989…` | `bdc9402f86115bf6…` |
| `dim_wilayah_successor` | 32 | 16 | 14205 | `ebfdbf6643f5036f…` | `2276cdf563d3f892…` |
| `gold_geography_exceptions` | 13 | 10 | 9032 | `5bcbf1cff1671b0d…` | `378b78701f449647…` |
| `gold_housing_backlog` | 2212 | 44 | 201624 | `2b8e26631e2d06ea…` | `7de509be409e3fd3…` |
| `gold_housing_condition` | 1148 | 30 | 81236 | `b721d75134d41c6d…` | `91171c85767c52b7…` |
| `gold_price_growth` | 4864 | 42 | 276515 | `d3e6ff4ff661a43d…` | `6a7c0698fca10f60…` |
| `gold_price_index` | 2680 | 34 | 128849 | `46bb1afb07027902…` | `72e8ed350d3aa003…` |
| `gold_socioeconomic` | 623 | 33 | 66419 | `0a54408bb3e7904a…` | `f4e71eb06a676507…` |
| `gold_supply_project_latest` | 34470 | 45 | 4062433 | `bdf4ed2313e6f1f8…` | `2dbd8d0eced3a475…` |

Kolom waktu build (`exception_detected_at_utc`) dikecualikan dari sha256 konten stabil supaya perbandingan idempotensi tidak dipengaruhi jam eksekusi._sha256 file tetap dicatat penuh.

## 3. Riwayat run pipeline

| Run | Tahap | Status | Durasi (s) | Detail |
|---|---|---|---|---|
| 20261118T164255Z | raw | OK | 0.72 | checked=33 ok=33 mismatch=0 missing=0 |
| 20261118T164255Z | silver | OK | 120.3 | tabel=18 berubah_vs_sebelumnya=0 |
| 20261118T164255Z | gold | OK | 0.0 | SKIP: Silver tidak berubah dan artefak Gold ada (gunakan --force untuk rebuild) |
| 20261118T164255Z | validate | OK | 1.58 | PASS=120 WARN=4 FAIL=0 |
| 20261118T164255Z | finger | OK | 0.02 | 10 tabel, identik_dengan_run_sebelumnya=False |
| 20261118T164515Z | raw | OK | 0.75 | checked=33 ok=33 mismatch=0 missing=0 |
| 20261118T164515Z | silver | OK | 167.76 | tabel=18 berubah_vs_sebelumnya=0 first_run=False |
| 20261118T164515Z | gold | OK | 145.07 | build_gold selesai, 10 file parquet |
| 20261118T164515Z | validate | OK | 2.84 | PASS=120 WARN=4 FAIL=0 |
| 20261118T164515Z | finger | OK | 0.04 | 10 tabel, identik_dengan_run_sebelumnya=False |
| 20261118T165032Z | raw | OK | 1.06 | checked=33 ok=33 mismatch=0 missing=0 |
| 20261118T165032Z | silver | OK | 0.28 | file=420 combined=b665096448cc4da5 berubah=0 ditambah=420 dihapus=18 first_run=False format_changed=True [] ['bank_indonesia/fact_price_growth/.part-00000-b2646 |
| 20261118T165150Z | raw | OK | 1.13 | checked=33 ok=33 mismatch=0 missing=0 |
| 20261118T165150Z | silver | OK | 0.27 | file=420 combined=b665096448cc4da5 berubah=0 ditambah=0 dihapus=0 first_run=False format_changed=False |
| 20261118T165032Z | gold | FAILED | 101.23 | build_gold.py exit=1 |
| 20261118T165216Z | raw | OK | 1.0 | checked=33 ok=33 mismatch=0 missing=0 |
| 20261118T165216Z | silver | OK | 0.18 | file=420 combined=b665096448cc4da5 berubah=0 ditambah=0 dihapus=0 first_run=False format_changed=False |
| 20261118T165216Z | gold | OK | 0.0 | SKIP: Silver tidak berubah dan artefak Gold ada (gunakan --force untuk rebuild) |
| 20261118T165216Z | validate | OK | 1.74 | PASS=120 WARN=4 FAIL=0 |
| 20261118T165216Z | finger | OK | 0.04 | 10 tabel, identik_dengan_run_sebelumnya=True |
| 20261118T165540Z | raw | OK | 0.77 | checked=33 ok=33 mismatch=0 missing=0 |
| 20261118T165540Z | silver | OK | 0.15 | file=420 combined=b665096448cc4da5 berubah=0 ditambah=0 dihapus=0 first_run=False format_changed=False |
| 20261118T165540Z | gold | OK | 134.01 | build_gold selesai, 10 file parquet |
| 20261118T165540Z | validate | OK | 2.1 | PASS=120 WARN=4 FAIL=0 |
| 20261118T165540Z | finger | OK | 0.07 | 10 tabel, identik_dengan_run_sebelumnya=False |
| 20261118T170758Z | raw | OK | 0.76 | checked=33 ok=33 mismatch=0 missing=0 |
| 20261118T170758Z | silver | OK | 0.2 | file=420 combined=b665096448cc4da5 berubah=0 ditambah=0 dihapus=0 first_run=False format_changed=False |
| 20261118T170758Z | gold | OK | 127.3 | build_gold selesai, 10 file parquet |
| 20261118T170758Z | validate | OK | 2.27 | PASS=120 WARN=4 FAIL=0 |
| 20261118T170758Z | finger | ERROR | 3.3 | TypeError: unhashable type: 'dict' |
| 20261118T171012Z | raw | OK | 0.71 | checked=33 ok=33 mismatch=0 missing=0 |
| 20261118T171012Z | silver | OK | 0.16 | file=420 combined=b665096448cc4da5 berubah=0 ditambah=0 dihapus=0 first_run=False format_changed=False |
| 20261118T171012Z | gold | OK | 106.99 | build_gold selesai, 10 file parquet |
| 20261118T171012Z | validate | OK | 2.06 | PASS=120 WARN=4 FAIL=0 |
| 20261118T171012Z | finger | ERROR | 3.37 | TypeError: unhashable type: 'dict' |
| 20261118T171207Z | raw | OK | 0.69 | checked=33 ok=33 mismatch=0 missing=0 |
| 20261118T171207Z | silver | OK | 0.15 | file=420 combined=b665096448cc4da5 berubah=0 ditambah=0 dihapus=0 first_run=False format_changed=False |
| 20261118T171207Z | gold | OK | 0.0 | SKIP: Silver tidak berubah dan artefak Gold ada (gunakan --force untuk rebuild) |
| 20261118T171207Z | validate | OK | 1.74 | PASS=120 WARN=4 FAIL=0 |
| 20261118T171207Z | finger | ERROR | 3.65 | TypeError: unhashable type: 'dict' |
| 20261118T171248Z | finger | ERROR | 2.64 | TypeError: unhashable type: 'dict' |
| 20261118T171325Z | finger | OK | 2.53 | 10 tabel, identik_dengan_run_sebelumnya=True (banding konten stabil, kolom waktu build dikecualikan) |
| 20261118T171333Z | raw | OK | 0.78 | checked=33 ok=33 mismatch=0 missing=0 |
| 20261118T171333Z | silver | OK | 0.13 | file=420 combined=b665096448cc4da5 berubah=0 ditambah=0 dihapus=0 first_run=False format_changed=False |
| 20261118T171333Z | gold | OK | 109.95 | build_gold selesai, 10 file parquet |
| 20261118T171333Z | validate | OK | 1.93 | PASS=120 WARN=4 FAIL=0 |
| 20261118T171333Z | finger | OK | 2.72 | 10 tabel, identik_dengan_run_sebelumnya=True (banding konten stabil, kolom waktu build dikecualikan) |
| 20261118T171530Z | raw | OK | 0.92 | checked=33 ok=33 mismatch=0 missing=0 |
| 20261118T171530Z | silver | OK | 0.16 | file=420 combined=b665096448cc4da5 berubah=0 ditambah=0 dihapus=0 first_run=False format_changed=False |
| 20261118T171530Z | gold | OK | 111.35 | build_gold selesai, 10 file parquet |
| 20261118T171530Z | validate | OK | 1.91 | PASS=120 WARN=4 FAIL=0 |
| 20261118T171530Z | finger | OK | 3.67 | 10 tabel, identik_dengan_run_sebelumnya=True (banding konten stabil, kolom waktu build dikecualikan) |
| 20261118T171729Z | raw | OK | 0.76 | checked=33 ok=33 mismatch=0 missing=0 |
| 20261118T171729Z | silver | OK | 0.39 | file=420 combined=b665096448cc4da5 berubah=0 ditambah=0 dihapus=0 first_run=False format_changed=False |
| 20261118T171729Z | gold | OK | 0.0 | SKIP: Silver tidak berubah dan artefak Gold ada (gunakan --force untuk rebuild) |
| 20261118T171729Z | validate | OK | 2.07 | PASS=120 WARN=4 FAIL=0 |
| 20261118T171729Z | finger | OK | 2.85 | 10 tabel, identik_dengan_run_sebelumnya=True (banding konten stabil, kolom waktu build dikecualikan) |
| 20261118T172720Z | raw | OK | 0.68 | checked=33 ok=33 mismatch=0 missing=0 |
| 20261118T172720Z | silver | OK | 0.22 | file=420 combined=b665096448cc4da5 berubah=0 ditambah=0 dihapus=0 first_run=False format_changed=False |
| 20261118T172720Z | gold | OK | 90.19 | build_gold selesai, 10 file parquet |
| 20261118T172720Z | validate | OK | 1.79 | PASS=124 WARN=4 FAIL=0 |
| 20261118T172720Z | finger | OK | 3.17 | 10 tabel, identik_dengan_run_sebelumnya=False (banding konten stabil, kolom waktu build dikecualikan) |
| 20261118T173737Z | raw | OK | 0.67 | checked=33 ok=33 mismatch=0 missing=0 |
| 20261118T173737Z | silver | OK | 0.18 | file=420 combined=b665096448cc4da5 berubah=0 ditambah=0 dihapus=0 first_run=False format_changed=False |
| 20261118T173737Z | gold | OK | 83.25 | build_gold selesai, 10 file parquet |
| 20261118T173737Z | validate | OK | 1.85 | PASS=124 WARN=4 FAIL=0 |
| 20261118T173737Z | finger | OK | 3.13 | 10 tabel, identik_dengan_run_sebelumnya=True (banding konten stabil, kolom waktu build dikecualikan) |

## 4. Hasil validator kontrak (T-*)

| Status | Jumlah |
|---|---|
| PASS | 124 |
| WARNING | 4 |
| FAIL | 0 |

Uji WARNING = item yang butuh tanda tangan manusia (D1-f, D2, D3, D4),
bukan kegagalan data.

## 5. Warning per item

- **T-GEO-D1f-status** - PK dim_geo masih provisional (D1-f belum ditandatangani manusia)
- **T-PG-D4-status** - D4 (anomaly rebase) masih PROPOSED - menunggu tanda tangan manusia
- **T-HB-D2-status** - D2 (kontrak backlog) masih PROPOSED
- **T-SPL-D3-status** - D3 (tabel proyek) + D3-g (kosakata metric_basis) masih PROPOSED

## 6. Bukti Silver & Raw tidak berubah

- Digest isi 18 tabel Silver dibandingkan dengan baseline `data/audit/silver_fingerprint_after_cacm.json`: **identik** (18/18 tabel Silver, banding baseline pasca-CACM).
- Digest file `data/silver/` (sha256 tiap file, 420 file, combined `b665096448cc4da5…`): berubah_vs_run_sebelumnya=0.
- Checksum 33 file raw diverifikasi tiap run (tahap `raw`).
- Pipeline Gold tidak pernah menulis ke `data/silver/` atau `data/raw/`: build Silver punya entry point terpisah (`scripts/run_silver_pipeline.py`) dan tidak dipanggil dari pipeline Gold.

## 7. Uji yang dijalankan

| Uji | Cara | Hasil |
|---|---|---|
| Build 10 tabel Gold | `build_gold.py --all` | OK, jumlah baris sesuai kontrak |
| Validator kontrak | `validate_gold.py` | 124 PASS / 0 FAIL |
| Read-back Parquet | `pandas.read_parquet` per tabel | OK, semua 10 tabel terbaca |
| Skema + jumlah baris | validator | OK |
| Regresi | validator T-* | OK |
| Idempotensi | pipeline dijalankan 3x berturut-turut: G rebuild, H rebuild, I tanpa --force | rebuild G dan H menghasilkan konten identik (fingerprint identik=True), run I melewati build Gold (SKIP) |
| Penanganan error | tahap yang gagal menghentikan pipeline dengan exit code 1 dan mencatat status FAILED | terbukti pada riwayat run (bagian 3) |
| Silver tak berubah | banding digest isi | identik 18/18 |
| Raw tak berubah | checksum manifest | OK |
| Akses data | `gold_api.py --selftest` | 14/14 rute OK |

## 8. Warning & blocker yang tersisa

1. **D1-f** - primary key final `dim_geo` belum ditandatangani manusia. Yang dipakai: surrogate deterministik dengan grain terbukti unik (kode, atau parent+nama mentah).
2. **D2** - kontrak backlog (label tipe, status nilai sumber, cakupan) masih PROPOSED.
3. **D3 / D3-g** - tabel supply proyek dan kosakata `metric_basis` (`latest_recorded_state_not_stock`) masih PROPOSED.
4. **D4** - aturan anomali rebase 2002-2018 (16 baris Samarinda) masih PROPOSED.
5. **10 baris** `gold_supply_project_latest` masih `regency_code` NULL: KAB PASANGKAYU (9) + KAB KEPULAUAN TANIMBAR (1). Keduanya `unmatched` di registry CACM (belum ada kode resmi terverifikasi), jadi sengaja tidak dipaksa dan dicatat di `gold_geography_exceptions`. Remediasi 24 baris KAB KOTABARU (sebelumnya NULL) sudah dikerjakan 2026-11-19 di layer Gold dari registry CACM tervalidasi (`KAB KOTABARU` -> 6302, `manual_verified`, confidence 1.0, dikorroborasi entri district `exact_within_parent_regency`); Silver tidak diubah. Provenance per baris ada di kolom `regency_code_source` (`silver_fact` / `gold_validated_mapping`).
