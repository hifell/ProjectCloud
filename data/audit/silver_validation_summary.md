# Silver Validation Summary
Generated: 2026-12-08T07:05:52+00:00 · Pemeriksa: `scripts/validate_silver.py`
## Status per kategori
| Status | Jumlah Pemeriksaan |
|---|---|
| LOLOS_VALIDASI | 232 |
| BELUM_DAPAT_DIPAKAI | 29 |
| BERHASIL_DIBANGUN | 18 |
| BERHASIL_DIBACA_KEMBALI | 18 |
| LOLOS_DENGAN_CATATAN | 13 |

Severity: **PASS 270 · WARNING 40 · ERROR 0**

## 1. Tabel Silver (hasil bangun)
| Tabel | Baris | Kolom |
|---|---|---|
| bank_indonesia/fact_price_index | 2680 | 23 |
| bank_indonesia/fact_price_growth | 4864 | 20 |
| bps/fact_housing_backlog | 2212 | 28 |
| bps/fact_housing_condition | 1148 | 17 |
| bps/fact_socioeconomic | 623 | 18 |
| bp_tapera/fact_supply_event | 274825 | 32 |
| bp_tapera/fact_supply_project_latest | 34470 | 34 |
| bp_tapera/fact_supply_province_latest_state | 287 | 21 |
| bp_tapera/fact_supply_regency_latest_state | 2019 | 22 |
| bp_tapera/fact_supply_developer_latest_state | 15096 | 21 |
| bp_tapera/fact_supply_province_monthly_events | 3238 | 21 |
| bp_tapera/fact_supply_type_monthly_events | 147 | 19 |
| dimensions/dim_province | 38 | 8 |
| dimensions/dim_regency | 514 | 9 |
| dimensions/dim_district | 2682 | 12 |
| dimensions/dim_geography | 3235 | 10 |
| dimensions/dim_period | 35 | 7 |
| dimensions/dim_property_type | 4 | 6 |

## 2. Delta verification (dibaca ulang di Spark session BARU)
| Tabel | Format | Read-back | Baris | Kolom |
|---|---|---|---|---|
| bank_indonesia/fact_price_index | delta | OK | 2680 | 23 |
| bank_indonesia/fact_price_growth | delta | OK | 4864 | 20 |
| bps/fact_housing_backlog | delta | OK | 2212 | 28 |
| bps/fact_housing_condition | delta | OK | 1148 | 17 |
| bps/fact_socioeconomic | delta | OK | 623 | 18 |
| bp_tapera/fact_supply_event | delta | OK | 274825 | 32 |
| bp_tapera/fact_supply_project_latest | delta | OK | 34470 | 34 |
| bp_tapera/fact_supply_province_latest_state | delta | OK | 287 | 21 |
| bp_tapera/fact_supply_regency_latest_state | delta | OK | 2019 | 22 |
| bp_tapera/fact_supply_developer_latest_state | delta | OK | 15096 | 21 |
| bp_tapera/fact_supply_province_monthly_events | delta | OK | 3238 | 21 |
| bp_tapera/fact_supply_type_monthly_events | delta | OK | 147 | 19 |
| dimensions/dim_province | delta | OK | 38 | 8 |
| dimensions/dim_regency | delta | OK | 514 | 9 |
| dimensions/dim_district | delta | OK | 2682 | 12 |
| dimensions/dim_geography | delta | OK | 3235 | 10 |
| dimensions/dim_period | delta | OK | 35 | 7 |
| dimensions/dim_property_type | delta | OK | 4 | 6 |

## 3. Delta time travel (bukti versi lama masih bisa dibaca)
| Tabel | Jumlah versi | Versi terakhir | Operasi | Baca versi lama | Baris versi lama | Baris sekarang |
|---|---|---|---|---|---|---|
| bank_indonesia/fact_price_index | 4 | 3 | WRITE | versionAsOf=2 | 2680 | 2680 |
| bank_indonesia/fact_price_growth | 4 | 3 | WRITE | versionAsOf=2 | 4864 | 4864 |
| bps/fact_housing_backlog | 6 | 5 | WRITE | versionAsOf=4 | 2212 | 2212 |
| bps/fact_housing_condition | 6 | 5 | WRITE | versionAsOf=4 | 1148 | 1148 |
| bps/fact_socioeconomic | 6 | 5 | WRITE | versionAsOf=4 | 623 | 623 |
| bp_tapera/fact_supply_event | 4 | 3 | WRITE | versionAsOf=2 | 274825 | 274825 |
| bp_tapera/fact_supply_project_latest | 4 | 3 | WRITE | versionAsOf=2 | 34470 | 34470 |
| bp_tapera/fact_supply_province_latest_state | 8 | 7 | OPTIMIZE | versionAsOf=6 | 287 | 287 |
| bp_tapera/fact_supply_regency_latest_state | 4 | 3 | MERGE | versionAsOf=2 | 2019 | 2019 |
| bp_tapera/fact_supply_developer_latest_state | 5 | 4 | OPTIMIZE | versionAsOf=3 | 15096 | 15096 |
| bp_tapera/fact_supply_province_monthly_events | 4 | 3 | MERGE | versionAsOf=2 | 3238 | 3238 |
| bp_tapera/fact_supply_type_monthly_events | 3 | 2 | MERGE | versionAsOf=1 | 147 | 147 |
| dimensions/dim_province | 9 | 8 | WRITE | versionAsOf=7 | 38 | 38 |
| dimensions/dim_regency | 9 | 8 | WRITE | versionAsOf=7 | 514 | 514 |
| dimensions/dim_district | 9 | 8 | WRITE | versionAsOf=7 | 2682 | 2682 |
| dimensions/dim_geography | 9 | 8 | WRITE | versionAsOf=7 | 3235 | 3235 |
| dimensions/dim_period | 4 | 3 | WRITE | versionAsOf=2 | 35 | 35 |
| dimensions/dim_property_type | 4 | 3 | WRITE | versionAsOf=2 | 4 | 4 |

## 4. Rekonsiliasi sumber -> Silver
| Dataset | Ukuran | Sumber | Silver | Selisih | Status |
|---|---|---|---|---|---|
| bank_indonesia/fact_price_index | jumlah baris sumber vs Silver | 2680 | 2680 | 0 | LOLOS_VALIDASI |
| bank_indonesia/fact_price_growth | jumlah baris sumber vs Silver | 4864 | 4864 | 0 | LOLOS_VALIDASI |
| bank_indonesia/fact_price_index | nilai indeks & tahun observasi tidak berubah saat transformasi | 2680 baris (2 vintage) | 2680 baris, index_value identik | 0 | LOLOS_VALIDASI |
| bps/fact_housing_backlog | cakupan wilayah kab/kota (tabel BPS 514 vs ekstraksi PDF) | 514 | 509 | 9 | LOLOS_DENGAN_CATATAN |
| bps/fact_housing_backlog | tahun observasi (tidak diubah jadi triwulanan) | 2025;2026 | 2025;2026 | 0 | LOLOS_VALIDASI |
| bp_tapera/fact_supply_event | total rekaman status unit (indikator administratif, bukan stok) | 3390013 | 3390013 | 0 | LOLOS_VALIDASI |
| bp_tapera/fact_supply_province_monthly_events | inflasi jumlah bila dijumlahkan lintas bulan (indikasi double counting) | 1.0 | 1.735 | 0.735 | LOLOS_DENGAN_CATATAN |
| bank_indonesia/fact_price_growth | label area unik (fragmen TABEL 3 digabung ke satu seri) | 21 | 19 | -2 | LOLOS_VALIDASI |
| bank_indonesia/fact_price_growth | baris pertumbuhan (tidak ada baris hilang saat konsolidasi label) | 4864 | 4864 | 0 | LOLOS_VALIDASI |
| bank_indonesia/fact_price_index | kode geografi agregat 'GABUNGAN 18 KOTA' (sebelumnya '99', kini NULL) | 99 (salah semantik) | NULL | 0 | LOLOS_VALIDASI |
| bps/fact_socioeconomic | baris per level geografis (level dari kode_mentah, bukan tebakan nama) | national=3;province=106;regency=514 | national=3;province=106;regency=514 | 0 | LOLOS_VALIDASI |
| bps/fact_housing_backlog | baris karantina (label sumber terpotong, tanpa kode wilayah) | 28 | 28 | 0 | LOLOS_DENGAN_CATATAN |
| bps/fact_housing_backlog | baris dengan label sumber diperbaiki ('NA NA'), teks mentah disimpan | 0 | 0 | 0 | LOLOS_VALIDASI |

## 5. Audit pemetaan wilayah
| Ukuran | Nilai |
|---|---|
| Baris mapping | 4149 |
| Provinsi terpetakan (kode resmi) | 115 |
| Kabupaten/kota terpetakan (kode resmi) | 1415 |
| Kecamatan terpetakan via nama + parent kabupaten (tanpa kode resmi) | 2567 |
| Total tanpa kode resmi | 2567 |
| Ambigu | 4 |
| Tidak ada kandidat | 10 |

Rincian per sumber:

|                                            |   ambiguous_multi_region |   ambiguous_truncated_name |   matched |   name_matched_no_official_code |   non_geographic_aggregate |   unmatched |
|:-------------------------------------------|-------------------------:|---------------------------:|----------:|--------------------------------:|---------------------------:|------------:|
| ('bi_shpr_2025q3', 'city')                 |                        1 |                          0 |        17 |                               0 |                          1 |           0 |
| ('bi_shpr_2025q3', 'national')             |                        0 |                          0 |         1 |                               0 |                          0 |           0 |
| ('bi_shpr_2026q3', 'city')                 |                        1 |                          0 |        17 |                               0 |                          1 |           0 |
| ('bi_shpr_2026q3', 'national')             |                        0 |                          0 |         1 |                               0 |                          0 |           0 |
| ('bps_statistik_perumah_2026', 'province') |                        0 |                          0 |        39 |                               0 |                          0 |           0 |
| ('bps_statistik_perumah_2026', 'regency')  |                        0 |                          2 |       505 |                               0 |                          0 |           2 |
| ('tapera_sup001', 'district')              |                        0 |                          0 |         0 |                            2567 |                          0 |           4 |
| ('tapera_sup001', 'province')              |                        0 |                          0 |        38 |                               0 |                          0 |           0 |
| ('tapera_sup001', 'regency')               |                        0 |                          0 |       455 |                               0 |                          0 |           2 |
| ('tapera_sup_002', 'province')             |                        0 |                          0 |        38 |                               0 |                          0 |           0 |
| ('tapera_sup_003', 'regency')              |                        0 |                          0 |       455 |                               0 |                          0 |           2 |

**Tidak ada kode kecamatan yang dikarang.** Sumber resmi (Kemendagri/BPS) tidak dapat diakses dari lingkungan ini, jadi `dim_district.geography_code` NULL dengan status `name_matched_no_official_code`. Dimensi wilayah diverifikasi bebas duplikasi kode pada (geography_level, geography_code) sehingga join ke fact tidak many-to-many.

## 6. Validasi khusus Tapera

- Semua tabel agregat punya `metric_basis` (dicek tidak ada NULL) dan `is_stock_snapshot` = false.
- Tabel bulanan berlabel `event_sum_not_stock`; menjumlahkan lintas bulan menghitung ulang unit (faktor 1.735x) - tidak boleh dibaca sebagai stok.
- `latest_recorded_state` = state terakhir yang tercatat per proyek, bukan stok aktual.
- Angka 3,390,013 = jumlah rekaman status (indikator administratif), bukan stok belum terjual. Stok historis tidak dapat direkonstruksi (tanpa id unit).

## 7. Temuan yang masih terbuka

- **bank_indonesia/fact_price_index** / null_values: null pada kolom: {'geography_code': '256 (wilayah tidak terpetakan, sesuai status mapping)', 'area_label_variant': 2680}
- **bank_indonesia/fact_price_growth** / null_values: null pada kolom: {'geography_code': '512 (wilayah tidak terpetakan, sesuai status mapping)', 'area_label_variant': 4608}
- **bps/fact_housing_backlog** / null_values: null pada kolom: {'geography_code': '36 (wilayah tidak terpetakan, sesuai status mapping)'}
- **bps/fact_housing_condition** / null_values: null pada kolom: {'geography_code': '3 (wilayah tidak terpetakan, sesuai status mapping)'}
- **bp_tapera/fact_supply_event** / duplicate_key: 3 grup duplikat pada key ['event_id']
- **bp_tapera/fact_supply_event** / null_values: null pada kolom: {'regency_code': 62}
- **dimensions/dim_district** / null_values: null pada kolom: {'regency_code': 4}
- **dimensions/dim_geography** / null_values: null pada kolom: {'geography_code': 2682}
- **bank_indonesia/fact_price_index** / delta_merge_used: tabel belum pernah di-MERGE (hanya WRITE)
- **bank_indonesia/fact_price_index** / delta_optimize_used: tabel belum pernah di-OPTIMIZE
- **bank_indonesia/fact_price_growth** / delta_merge_used: tabel belum pernah di-MERGE (hanya WRITE)
- **bank_indonesia/fact_price_growth** / delta_optimize_used: tabel belum pernah di-OPTIMIZE
- **bps/fact_housing_backlog** / delta_merge_used: tabel belum pernah di-MERGE (hanya WRITE)
- **bps/fact_housing_backlog** / delta_optimize_used: tabel belum pernah di-OPTIMIZE
- **bps/fact_housing_condition** / delta_merge_used: tabel belum pernah di-MERGE (hanya WRITE)
- **bps/fact_housing_condition** / delta_optimize_used: tabel belum pernah di-OPTIMIZE
- **bps/fact_socioeconomic** / delta_merge_used: tabel belum pernah di-MERGE (hanya WRITE)
- **bps/fact_socioeconomic** / delta_optimize_used: tabel belum pernah di-OPTIMIZE
- **bp_tapera/fact_supply_event** / delta_merge_used: tabel belum pernah di-MERGE (hanya WRITE)
- **bp_tapera/fact_supply_event** / delta_optimize_used: tabel belum pernah di-OPTIMIZE
- **bp_tapera/fact_supply_project_latest** / delta_merge_used: tabel belum pernah di-MERGE (hanya WRITE)
- **bp_tapera/fact_supply_project_latest** / delta_optimize_used: tabel belum pernah di-OPTIMIZE
- **bp_tapera/fact_supply_regency_latest_state** / delta_optimize_used: tabel belum pernah di-OPTIMIZE
- **bp_tapera/fact_supply_province_monthly_events** / delta_optimize_used: tabel belum pernah di-OPTIMIZE
- **bp_tapera/fact_supply_type_monthly_events** / delta_optimize_used: tabel belum pernah di-OPTIMIZE
- **dimensions/dim_province** / delta_merge_used: tabel belum pernah di-MERGE (hanya WRITE)
- **dimensions/dim_province** / delta_optimize_used: tabel belum pernah di-OPTIMIZE
- **dimensions/dim_regency** / delta_merge_used: tabel belum pernah di-MERGE (hanya WRITE)
- **dimensions/dim_regency** / delta_optimize_used: tabel belum pernah di-OPTIMIZE
- **dimensions/dim_district** / delta_merge_used: tabel belum pernah di-MERGE (hanya WRITE)
- **dimensions/dim_district** / delta_optimize_used: tabel belum pernah di-OPTIMIZE
- **dimensions/dim_geography** / delta_merge_used: tabel belum pernah di-MERGE (hanya WRITE)
- **dimensions/dim_geography** / delta_optimize_used: tabel belum pernah di-OPTIMIZE
- **dimensions/dim_period** / delta_merge_used: tabel belum pernah di-MERGE (hanya WRITE)
- **dimensions/dim_period** / delta_optimize_used: tabel belum pernah di-OPTIMIZE
- **dimensions/dim_property_type** / delta_merge_used: tabel belum pernah di-MERGE (hanya WRITE)
- **dimensions/dim_property_type** / delta_optimize_used: tabel belum pernah di-OPTIMIZE

## 8. Checklist pemeriksaan otomatis

Schema · data type · null · duplicate key · referential integrity · pemetaan geografi · validasi periode · rekonsiliasi baris sumber->Silver · rekonsiliasi nilai numerik · Delta read-back di session baru · checksum raw.
