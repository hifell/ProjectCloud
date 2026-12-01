# Laporan Regression Test - Remediasi Backlog Silver (StatPer 2026)

- Dibuat: 2026-12-01T14:37:18+00:00
- Hasil: 16/17 PASS, 1 FAIL

| Test | Status | Detail |
|---|---|---|
| T01_SOURCE_ROW_COUNTS | PASS | baris hasil ekstraksi per tabel PDF: {'rows_tabel_2_1': 39, 'rows_tabel_2_2': 514, 'rows_tabel_2_3': 39, 'rows_tabel_2_4': 514, 'rows_provinsi': 78, 'rows_kabkota': 1028} |
| T02_SOURCE_ANCHOR_DIM | PASS | Tabel 2.2/2.4 == dim_regency (514), Tabel 2.1/2.3 == dim_province+1 (38+1 = 39) |
| T03_QUARANTINE_EMPTY | PASS | baris karantina: 0 (harus 0; baris tak pasti dibuang, bukan dipaksakan) |
| T04_MISSING_COUNTS | PASS | baris >=1 sel missing: 21 (semua sel missing: 15, parsial: 6) |
| T05_NO_MISSING_AS_ZERO | PASS | sel berstatus missing yang bernilai 0: 0 (harus 0) |
| T06_STATUS_VOCABULARY | PASS | status yang dipakai: ['missing_source_dash', 'missing_source_na', 'value'] |
| T07_SILVER_ROW_COUNT | PASS | baris Silver fact_housing_backlog: 2212 (39 provinsi + 514 kab/kota) x 2 tipe backlog x 2 tahun = 2212) |
| T08_SILVER_MISSING_MATCHES_SOURCE | PASS | value_pct null: 36, households_thousand null: 36 (sumber: 18 sel 2025 + 18 sel 2026 = 36 per kolom) |
| T09_VALUE_PER_REGION | PASS | baris tidak ter-pasangkan: 0, beda value_pct: 0, beda households_thousand: 0, beda status: 0 |
| T10_SILVER_NO_MISSING_AS_ZERO | PASS | baris Silver dengan sel missing bernilai 0: 0 (harus 0) |
| T11_COVERAGE_PER_BACKLOG_TYPE | PASS | baris sumber {('backlog_1', 'kabkota'): 514, ('backlog_1', 'provinsi'): 39, ('backlog_2', 'kabkota'): 514, ('backlog_2', 'provinsi'): 39}; nama distinct sumber {('backlog_1', 'kabkota'): 509, ('backlog_1', 'provinsi'): 39, ('backlog_2', 'kabkota'): 509, ('backlog_2', 'provinsi'): 39}; baris Silver {('backlog_1', 'national'): 2, ('backlog_1', 'province'): 76, ('backlog_1', 'regency'): 1028, ('backlog_2', 'national'): 2, ('backlog_2', 'province'): 76, ('backlog_2', 'regency'): 1028}; himpunan wilayah backlog_1 == backlog_2: True |
| T12_SILVER_UNMAPPED_REGIONS | PASS | tanpa kode: ['Kab. Bolaang Mongondow', 'Kab. Kepulauan Tanimbar', 'Kab. Ogan Komering Ulu', 'Kab. Pasangkayu'] (36 baris). Struktural (perubahan nama wilayah BPS): ['Kab. Kepulauan Tanimbar', 'Kab. Pasangkayu'] (8 baris). Label PDF terpotong: ['Kab. Bolaang Mongondow', 'Kab. Ogan Komering Ulu'] (28 baris) |
| T13_UNITS_AND_RANGES | PASS | value_pct dalam [0,100]: True; households_thousand >= 0: True; unit_pct=['persen']; unit_households=['ribu rumah tangga'] |
| T14_TRACEABILITY_TO_PDF | PASS | baris Silver yang source_text-nya tidak cocok dengan baris PDF pada source_line: 0 |
| T15_NON_BACKLOG_UNCHANGED | FAIL | tabel yang berubah: ['bps/fact_housing_backlog', 'bp_tapera/fact_supply_event', 'bp_tapera/fact_supply_project_latest', 'bp_tapera/fact_supply_province_latest_state', 'bp_tapera/fact_supply_regency_latest_state', 'bp_tapera/fact_supply_province_monthly_events', 'dimensions/dim_district', 'dimensions/dim_geography']; baris backlog 2182 -> 2212; tabel non-backlog berubah: 7 |
| T16_RAW_CHECKSUMS_UNCHANGED | PASS | raw dicek=33 cocok=33 mismatch=0 hilang=0 tambahan=0 |
| T17_DELTA_READBACK | PASS | Delta read-back 18 tabel; jumlah baris tidak sama dengan fingerprint: tidak ada |

## Nilai emas (golden values)

```json
{
  "rows_tabel_2_1": 39,
  "rows_tabel_2_2": 514,
  "rows_tabel_2_3": 39,
  "rows_tabel_2_4": 514,
  "rows_provinsi": 78,
  "rows_kabkota": 1028,
  "karantina": 0,
  "baris_missing": 21,
  "missing_semua": 15,
  "missing_partial": 6,
  "silver_rows": 2212,
  "silver_value_pct_null": 36,
  "silver_households_null": 36,
  "silver_unmatched_wilayah": 4,
  "silver_unmatched_rows": 36,
  "silver_unmapped_structural": 2,
  "silver_unmapped_structural_rows": 8,
  "silver_truncated_labels": 2,
  "silver_truncated_rows": 28,
  "distinct_wilayah_names": 509
}
```
