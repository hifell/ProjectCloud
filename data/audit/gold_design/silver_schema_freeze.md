# Skema Silver v3 - Inventaris untuk Desain Gold

- Dibuat: 2026-11-18T06:21:41+00:00
- Sumber: Delta Silver (read-only)

## `bank_indonesia/fact_price_index` — 2680 baris, 23 kolom

| Kolom | Tipe | Nullable |
|---|---|---|
| `level` | string | True |
| `area` | string | True |
| `area_label_variant` | string | True |
| `area_label_source` | string | True |
| `area_label_source_en` | string | True |
| `building_type` | string | True |
| `period` | string | True |
| `index_value` | double | True |
| `geography_code` | string | True |
| `geography_match_status` | string | True |
| `matched_official_name` | string | True |
| `geography_level` | string | True |
| `vintage` | string | True |
| `source_file` | string | True |
| `source_institution` | string | True |
| `source_dataset` | string | True |
| `base_year` | bigint | True |
| `index_type` | string | True |
| `market_segment` | string | True |
| `area_source_note` | string | True |
| `retrieved_at_utc` | string | True |
| `qc_flag` | string | True |
| `qc_note` | string | True |

Nilai NULL:

- `area_label_variant`: 2680
- `area_label_source_en`: 2608
- `geography_code`: 256
- `matched_official_name`: 128

Nilai kategori (teratas):

- `level`: {'city': 2432, 'national': 248}
- `area`: {'NASIONAL': 248, 'BALIKPAPAN': 128, 'BANDUNG': 128, 'BANDAR LAMPUNG': 128, 'BANJARMASIN': 128, 'BATAM': 128, 'GABUNGAN 18 KOTA': 128, 'DENPASAR': 128}
- `building_type`: {'BESAR': 670, 'KECIL': 670, 'MENENGAH': 670, 'TOTAL': 670}
- `geography_match_status`: {'matched': 2424, 'non_geographic_aggregate': 128, 'ambiguous_multi_region': 128}
- `geography_level`: {'regency': 2176, 'national': 248, 'aggregate_group': 128, 'city': 128}
- `source_institution`: {'Bank Indonesia': 2680}
- `index_type`: {'IHPR_Primer': 2680}
- `qc_flag`: {'ok': 2263, 'carried_forward': 417}

## `bank_indonesia/fact_price_growth` — 4864 baris, 20 kolom

| Kolom | Tipe | Nullable |
|---|---|---|
| `area` | string | True |
| `building_type` | string | True |
| `period` | string | True |
| `growth_type` | string | True |
| `area_label_variant` | string | True |
| `area_label_source` | string | True |
| `area_label_source_en` | string | True |
| `geography_code` | string | True |
| `geography_match_status` | string | True |
| `matched_official_name` | string | True |
| `geography_level` | string | True |
| `vintage` | string | True |
| `source_file` | string | True |
| `source_institution` | string | True |
| `source_dataset` | string | True |
| `base_year` | bigint | True |
| `growth_value_pct` | double | True |
| `area_source_note` | string | True |
| `qc_flag` | string | True |
| `qc_note` | string | True |

Nilai NULL:

- `area_label_variant`: 4608
- `area_label_source_en`: 4864
- `geography_code`: 512
- `matched_official_name`: 256

Nilai kategori (teratas):

- `area`: {'BALIKPAPAN': 256, 'BANDAR LAMPUNG': 256, 'BANDUNG': 256, 'BANJARMASIN': 256, 'BATAM': 256, 'DENPASAR': 256, 'GABUNGAN 18 KOTA': 256, 'JABODEBEK-BANTEN': 256}
- `building_type`: {'BESAR': 1216, 'KECIL': 1216, 'MENENGAH': 1216, 'TOTAL': 1216}
- `growth_type`: {'qoq': 2432, 'yoy': 2432}
- `geography_match_status`: {'matched': 4352, 'non_geographic_aggregate': 256, 'ambiguous_multi_region': 256}
- `geography_level`: {'regency': 4352, 'aggregate_group': 256, 'city': 256}
- `source_institution`: {'Bank Indonesia': 4864}
- `qc_flag`: {'ok': 4680, 'carried_forward': 184}

## `bps/fact_housing_backlog` — 2212 baris, 28 kolom

| Kolom | Tipe | Nullable |
|---|---|---|
| `geography_level` | string | True |
| `geography_code` | string | True |
| `geography_name` | string | True |
| `geography_name_source` | string | True |
| `geography_name_occurrence` | bigint | True |
| `matched_official_name` | string | True |
| `geography_match_status` | string | True |
| `candidate_codes` | string | True |
| `qc_flag` | string | True |
| `backlog_type` | string | True |
| `observation_year` | bigint | True |
| `value_pct` | double | True |
| `households_thousand` | double | True |
| `value_pct_status` | string | True |
| `households_thousand_status` | string | True |
| `unit_pct` | string | True |
| `unit_households` | string | True |
| `extraction_status` | string | True |
| `source_page` | bigint | True |
| `source_line` | bigint | True |
| `source_text` | string | True |
| `indicator_definition` | string | True |
| `source_institution` | string | True |
| `source_publication` | string | True |
| `source_table` | string | True |
| `source_file` | string | True |
| `frequency` | string | True |
| `retrieved_at_utc` | string | True |

Nilai NULL:

- `geography_code`: 36
- `matched_official_name`: 36
- `candidate_codes`: 2184
- `value_pct`: 36
- `households_thousand`: 36

Nilai kategori (teratas):

- `geography_level`: {'regency': 2056, 'province': 152, 'national': 4}
- `geography_match_status`: {'matched': 2176, 'ambiguous_truncated_name': 28, 'unmatched': 8}
- `qc_flag`: {'ok': 2148, 'source_value_missing': 36, 'ambiguous_truncated_source_name': 28}
- `backlog_type`: {'backlog_1': 1106, 'backlog_2': 1106}
- `source_institution`: {'BPS': 2212}
- `frequency`: {'tahunan': 2212}

## `bps/fact_housing_condition` — 1148 baris, 17 kolom

| Kolom | Tipe | Nullable |
|---|---|---|
| `geography_level` | string | True |
| `geography_code` | string | True |
| `geography_name` | string | True |
| `matched_official_name` | string | True |
| `geography_match_status` | string | True |
| `source_geography_key` | string | True |
| `indicator_code` | string | True |
| `indicator_subcategory` | string | True |
| `indicator_definition` | string | True |
| `observation_year` | bigint | True |
| `value` | double | True |
| `unit` | string | True |
| `source_institution` | string | True |
| `source_publication` | string | True |
| `source_table` | string | True |
| `frequency` | string | True |
| `retrieved_at_utc` | string | True |

Nilai NULL:

- `geography_code`: 3
- `matched_official_name`: 3

Nilai kategori (teratas):

- `geography_level`: {'regency': 1028, 'province': 114, 'national': 3, 'settlement_type': 3}
- `geography_match_status`: {'matched': 1145, 'not_geographic': 3}
- `indicator_code`: {'hunian_layak': 553, 'luas_lantai_ge7_2': 514, 'sanitasi_layak': 39, 'status_kepemilikan_milik_sendiri': 39, 'air_minum_layak': 3}
- `indicator_subcategory`: {'': 1145, 'Perkotaan': 1, 'Perdesaan': 1, 'Perkotaan + Perdesaan': 1}
- `unit`: {'persen': 1148}
- `source_institution`: {'BPS': 1148}
- `frequency`: {'tahunan': 1148}

## `bps/fact_socioeconomic` — 623 baris, 18 kolom

| Kolom | Tipe | Nullable |
|---|---|---|
| `geography_level` | string | True |
| `geography_code` | string | True |
| `geography_name` | string | True |
| `matched_official_name` | string | True |
| `geography_match_status` | string | True |
| `source_geography_key` | string | True |
| `indicator_code` | string | True |
| `indicator_subcategory` | string | True |
| `subcategory_source` | string | True |
| `indicator_definition` | string | True |
| `observation_year` | bigint | True |
| `value` | double | True |
| `unit` | string | True |
| `source_institution` | string | True |
| `source_publication` | string | True |
| `source_table` | string | True |
| `frequency` | string | True |
| `retrieved_at_utc` | string | True |

Nilai kategori (teratas):

- `geography_level`: {'regency': 514, 'province': 106, 'national': 3}
- `geography_match_status`: {'matched': 623}
- `indicator_code`: {'pengeluaran_per_kapita': 553, 'proporsi_milik_dan_sewa': 70}
- `indicator_subcategory`: {'': 553, 'Milik Sendiri': 35, 'Sewa/Kontrak': 35}
- `unit`: {'ribu rupiah/orang/tahun': 553, 'persen': 70}
- `source_institution`: {'BPS': 623}
- `frequency`: {'tahunan': 623}

## `bp_tapera/fact_supply_event` — 274825 baris, 32 kolom

| Kolom | Tipe | Nullable |
|---|---|---|
| `perumahan` | string | True |
| `pengembang` | string | True |
| `asosiasi` | string | True |
| `provinsi` | string | True |
| `kabupaten` | string | True |
| `kecamatan` | string | True |
| `province_code` | string | True |
| `regency_code` | string | True |
| `geography_mapping_status` | string | True |
| `tipe_rumah` | string | True |
| `bulan` | string | True |
| `bulan_source_date` | string | True |
| `Subsidi-Kavling` | double | True |
| `Subsidi-Pembangunan` | double | True |
| `Subsidi-Dibooking` | double | True |
| `Subsidi-Ready` | double | True |
| `Subsidi-Terjual` | double | True |
| `Komersil` | double | True |
| `Komersil-Pembangunan` | double | True |
| `Komersil-Dibooking` | double | True |
| `Komersil-Tersedia` | double | True |
| `Komersil-Terjual` | double | True |
| `total_units_recorded` | double | True |
| `duplicate_grain_flag` | boolean | True |
| `event_id` | string | True |
| `source_file` | string | True |
| `source_dataset` | string | True |
| `data_nature` | string | True |
| `metric_class` | string | True |
| `metric_class_note` | string | True |
| `is_stock_snapshot` | boolean | True |
| `retrieved_at_utc` | string | True |

Nilai NULL:

- `asosiasi`: 2108
- `regency_code`: 284

Nilai kategori (teratas):

- `geography_mapping_status`: {'matched': 274541, 'unmatched': 284}
- `tipe_rumah`: {'tapak': 271697, 'susun': 3128}
- `duplicate_grain_flag`: {'False': 274746, 'True': 79}
- `data_nature`: {'status_change_record': 274825}
- `metric_class`: {'administrative_status_record': 274825}
- `is_stock_snapshot`: {'False': 274825}

## `bp_tapera/fact_supply_project_latest` — 34470 baris, 34 kolom

| Kolom | Tipe | Nullable |
|---|---|---|
| `perumahan` | string | True |
| `pengembang` | string | True |
| `asosiasi` | string | True |
| `provinsi` | string | True |
| `kabupaten` | string | True |
| `kecamatan` | string | True |
| `province_code` | string | True |
| `regency_code` | string | True |
| `geography_mapping_status` | string | True |
| `tipe_rumah` | string | True |
| `bulan` | string | True |
| `bulan_source_date` | string | True |
| `Subsidi-Kavling` | double | True |
| `Subsidi-Pembangunan` | double | True |
| `Subsidi-Dibooking` | double | True |
| `Subsidi-Ready` | double | True |
| `Subsidi-Terjual` | double | True |
| `Komersil` | double | True |
| `Komersil-Pembangunan` | double | True |
| `Komersil-Dibooking` | double | True |
| `Komersil-Tersedia` | double | True |
| `Komersil-Terjual` | double | True |
| `total_units_recorded` | double | True |
| `duplicate_grain_flag` | boolean | True |
| `event_id` | string | True |
| `state_as_of` | string | True |
| `source_file` | string | True |
| `source_dataset` | string | True |
| `data_nature` | string | True |
| `metric_class` | string | True |
| `metric_class_note` | string | True |
| `is_stock_snapshot` | boolean | True |
| `note` | string | True |
| `retrieved_at_utc` | string | True |

Nilai NULL:

- `asosiasi`: 475
- `regency_code`: 34

Nilai kategori (teratas):

- `geography_mapping_status`: {'matched': 34436, 'unmatched': 34}
- `tipe_rumah`: {'tapak': 34139, 'susun': 331}
- `duplicate_grain_flag`: {'False': 34466, 'True': 4}
- `data_nature`: {'latest_recorded_state': 34470}
- `metric_class`: {'administrative_status_record': 34470}
- `is_stock_snapshot`: {'False': 34470}

## `bp_tapera/fact_supply_province_latest_state` — 287 baris, 21 kolom

| Kolom | Tipe | Nullable |
|---|---|---|
| `province_code` | string | True |
| `provinsi` | string | True |
| `tipe_rumah` | string | True |
| `state_year` | int | True |
| `Subsidi-Kavling` | double | True |
| `Subsidi-Pembangunan` | double | True |
| `Subsidi-Dibooking` | double | True |
| `Subsidi-Ready` | double | True |
| `Subsidi-Terjual` | double | True |
| `Komersil` | double | True |
| `Komersil-Pembangunan` | double | True |
| `Komersil-Dibooking` | double | True |
| `Komersil-Tersedia` | double | True |
| `Komersil-Terjual` | double | True |
| `projects` | bigint | True |
| `state_as_of` | string | True |
| `metric_basis` | string | True |
| `metric_class` | string | True |
| `is_stock_snapshot` | boolean | True |
| `source_dataset` | string | True |
| `retrieved_at_utc` | string | True |

Nilai kategori (teratas):

- `tipe_rumah`: {'tapak': 248, 'susun': 39}
- `state_year`: {'2024': 46, '2026': 46, '2025': 43, '2022': 42, '2021': 40, '2023': 37, '2020': 33}
- `metric_basis`: {'latest_recorded_state': 287}
- `metric_class`: {'administrative_status_record': 287}
- `is_stock_snapshot`: {'False': 287}

## `bp_tapera/fact_supply_regency_latest_state` — 2014 baris, 22 kolom

| Kolom | Tipe | Nullable |
|---|---|---|
| `regency_code` | string | True |
| `kabupaten` | string | True |
| `province_code` | string | True |
| `tipe_rumah` | string | True |
| `state_year` | int | True |
| `Subsidi-Kavling` | double | True |
| `Subsidi-Pembangunan` | double | True |
| `Subsidi-Dibooking` | double | True |
| `Subsidi-Ready` | double | True |
| `Subsidi-Terjual` | double | True |
| `Komersil` | double | True |
| `Komersil-Pembangunan` | double | True |
| `Komersil-Dibooking` | double | True |
| `Komersil-Tersedia` | double | True |
| `Komersil-Terjual` | double | True |
| `projects` | bigint | True |
| `state_as_of` | string | True |
| `metric_basis` | string | True |
| `metric_class` | string | True |
| `is_stock_snapshot` | boolean | True |
| `source_dataset` | string | True |
| `retrieved_at_utc` | string | True |

Nilai kategori (teratas):

- `tipe_rumah`: {'tapak': 1921, 'susun': 93}
- `state_year`: {'2026': 444, '2024': 413, '2025': 377, '2021': 273, '2022': 189, '2020': 162, '2023': 156}
- `metric_basis`: {'latest_recorded_state': 2014}
- `metric_class`: {'administrative_status_record': 2014}
- `is_stock_snapshot`: {'False': 2014}

## `bp_tapera/fact_supply_developer_latest_state` — 15096 baris, 21 kolom

| Kolom | Tipe | Nullable |
|---|---|---|
| `pengembang` | string | True |
| `asosiasi` | string | True |
| `provinsi` | string | True |
| `tipe_rumah` | string | True |
| `Subsidi-Kavling` | double | True |
| `Subsidi-Pembangunan` | double | True |
| `Subsidi-Dibooking` | double | True |
| `Subsidi-Ready` | double | True |
| `Subsidi-Terjual` | double | True |
| `Komersil` | double | True |
| `Komersil-Pembangunan` | double | True |
| `Komersil-Dibooking` | double | True |
| `Komersil-Tersedia` | double | True |
| `Komersil-Terjual` | double | True |
| `projects` | bigint | True |
| `state_as_of` | string | True |
| `metric_basis` | string | True |
| `metric_class` | string | True |
| `is_stock_snapshot` | boolean | True |
| `source_dataset` | string | True |
| `retrieved_at_utc` | string | True |

Nilai NULL:

- `asosiasi`: 312

Nilai kategori (teratas):

- `tipe_rumah`: {'tapak': 14844, 'susun': 252}
- `metric_basis`: {'latest_recorded_state': 15096}
- `metric_class`: {'administrative_status_record': 15096}
- `is_stock_snapshot`: {'False': 15096}

## `bp_tapera/fact_supply_province_monthly_events` — 3238 baris, 21 kolom

| Kolom | Tipe | Nullable |
|---|---|---|
| `province_code` | string | True |
| `provinsi` | string | True |
| `bulan` | string | True |
| `tipe_rumah` | string | True |
| `event_Subsidi-Kavling` | double | True |
| `event_Subsidi-Pembangunan` | double | True |
| `event_Subsidi-Dibooking` | double | True |
| `event_Subsidi-Ready` | double | True |
| `event_Subsidi-Terjual` | double | True |
| `event_Komersil` | double | True |
| `event_Komersil-Pembangunan` | double | True |
| `event_Komersil-Dibooking` | double | True |
| `event_Komersil-Tersedia` | double | True |
| `event_Komersil-Terjual` | double | True |
| `event_records` | bigint | True |
| `projects` | bigint | True |
| `metric_basis` | string | True |
| `metric_class` | string | True |
| `is_stock_snapshot` | boolean | True |
| `source_dataset` | string | True |
| `retrieved_at_utc` | string | True |

Nilai kategori (teratas):

- `tipe_rumah`: {'tapak': 2773, 'susun': 465}
- `metric_basis`: {'event_sum_not_stock': 3238}
- `metric_class`: {'administrative_status_record': 3238}
- `is_stock_snapshot`: {'False': 3238}

## `bp_tapera/fact_supply_type_monthly_events` — 147 baris, 19 kolom

| Kolom | Tipe | Nullable |
|---|---|---|
| `tipe_rumah` | string | True |
| `bulan` | string | True |
| `event_Subsidi-Kavling` | double | True |
| `event_Subsidi-Pembangunan` | double | True |
| `event_Subsidi-Dibooking` | double | True |
| `event_Subsidi-Ready` | double | True |
| `event_Subsidi-Terjual` | double | True |
| `event_Komersil` | double | True |
| `event_Komersil-Pembangunan` | double | True |
| `event_Komersil-Dibooking` | double | True |
| `event_Komersil-Tersedia` | double | True |
| `event_Komersil-Terjual` | double | True |
| `event_records` | bigint | True |
| `projects` | bigint | True |
| `metric_basis` | string | True |
| `metric_class` | string | True |
| `is_stock_snapshot` | boolean | True |
| `source_dataset` | string | True |
| `retrieved_at_utc` | string | True |

Nilai kategori (teratas):

- `tipe_rumah`: {'tapak': 78, 'susun': 69}
- `metric_basis`: {'event_sum_not_stock': 147}
- `metric_class`: {'administrative_status_record': 147}
- `is_stock_snapshot`: {'False': 147}

## `dimensions/dim_geography` — 3235 baris, 10 kolom

| Kolom | Tipe | Nullable |
|---|---|---|
| `geography_level` | string | True |
| `geography_code` | string | True |
| `geography_name` | string | True |
| `parent_code` | string | True |
| `parent_name` | string | True |
| `valid_from` | string | True |
| `valid_to` | string | True |
| `source` | string | True |
| `reference_year` | bigint | True |
| `validation_status` | string | True |

Nilai NULL:

- `geography_code`: 2682
- `parent_code`: 160
- `parent_name`: 39
- `valid_to`: 3235

Nilai kategori (teratas):

- `geography_level`: {'district': 2682, 'regency': 514, 'province': 38, 'national': 1}
- `reference_year`: {'2026': 2682, '2025': 553}
- `validation_status`: {'name_matched_no_official_code': 2561, 'verified': 553, 'unmatched_code': 121}

## `dimensions/dim_province` — 38 baris, 8 kolom

| Kolom | Tipe | Nullable |
|---|---|---|
| `province_code` | string | True |
| `province_name` | string | True |
| `geography_level` | string | True |
| `valid_from` | string | True |
| `valid_to` | string | True |
| `source` | string | True |
| `reference_year` | bigint | True |
| `validation_status` | string | True |

Nilai NULL:

- `valid_to`: 38

Nilai kategori (teratas):

- `geography_level`: {'province': 38}
- `reference_year`: {'2025': 38}
- `validation_status`: {'verified': 38}

## `dimensions/dim_regency` — 514 baris, 9 kolom

| Kolom | Tipe | Nullable |
|---|---|---|
| `regency_code` | string | True |
| `regency_name` | string | True |
| `province_code` | string | True |
| `geography_level` | string | True |
| `valid_from` | string | True |
| `valid_to` | string | True |
| `source` | string | True |
| `reference_year` | bigint | True |
| `validation_status` | string | True |

Nilai NULL:

- `valid_to`: 514

Nilai kategori (teratas):

- `geography_level`: {'regency': 514}
- `reference_year`: {'2025': 514}
- `validation_status`: {'verified': 514}

## `dimensions/dim_district` — 2682 baris, 12 kolom

| Kolom | Tipe | Nullable |
|---|---|---|
| `district_code` | string | True |
| `district_name` | string | True |
| `regency_code` | string | True |
| `regency_name_tapera` | string | True |
| `province_code` | string | True |
| `province_name_tapera` | string | True |
| `geography_level` | string | True |
| `valid_from` | string | True |
| `valid_to` | string | True |
| `source` | string | True |
| `reference_year` | bigint | True |
| `validation_status` | string | True |

Nilai NULL:

- `district_code`: 2682
- `regency_code`: 121
- `province_code`: 73
- `valid_to`: 2682

Nilai kategori (teratas):

- `geography_level`: {'district': 2682}
- `reference_year`: {'2026': 2682}
- `validation_status`: {'name_matched_no_official_code': 2561, 'unmatched_code': 121}

## `dimensions/dim_period` — 35 baris, 7 kolom

| Kolom | Tipe | Nullable |
|---|---|---|
| `period` | string | True |
| `year` | bigint | True |
| `quarter` | bigint | True |
| `quarter_label` | string | True |
| `period_index` | bigint | True |
| `is_quarter_end` | boolean | True |
| `source_institution` | string | True |

Nilai kategori (teratas):

- `source_institution`: {'Bank Indonesia': 35}

## `dimensions/dim_property_type` — 4 baris, 6 kolom

| Kolom | Tipe | Nullable |
|---|---|---|
| `building_type` | string | True |
| `building_type_label` | string | True |
| `min_building_area_sqm` | double | True |
| `max_building_area_sqm` | double | True |
| `definition_source` | string | True |
| `source_institution` | string | True |

Nilai NULL:

- `min_building_area_sqm`: 1
- `max_building_area_sqm`: 2

Nilai kategori (teratas):

- `building_type`: {'KECIL': 1, 'MENENGAH': 1, 'TOTAL': 1, 'BESAR': 1}
- `source_institution`: {'Bank Indonesia': 4}
