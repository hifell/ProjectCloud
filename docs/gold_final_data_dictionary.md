# Kamus Data Gold (final)

Dibuat otomatis oleh `scripts/generate_gold_data_dictionary.py` dari file Parquet Gold.
Sumber kebenaran = `data/gold/parquet/*.parquet`.

## Konvensi umum

- Semua tabel Gold berada di `data/gold/parquet/<nama_tabel>.parquet` (Parquet, snappy).
- Setiap fact membawa `source_table`, `source_file`, `source_dataset`, `source_institution`, `retrieved_at_utc`, `metric_class`, `metric_basis`, `is_stock_snapshot`.
- Kolom `*_pct` = persen, `*_thousand` = ribu unit, `value`/`index_value` sesuai definisi tabel.
- `NULL` pada kolom geografi berarti **tidak ada kode resmi** - bukan data hilang akibat error pipeline.
- `decision_status` mencatat status keputusan kontrak tiap tabel; seluruh tabel berstatus `approved_contract_*` setelah D1, D1-f, D2, D3/D3-g, dan D4 disetujui manusia (2026-12-07).
- Kunci surrogate dibuat deterministik (sha256 atas grain) sehingga build ulang menghasilkan file byte identik.

## `dim_geo`

- **Tujuan**: Dimensi geografi konform: level, kode, status validasi, kelayakan join.
- **Grain**: satu baris per wilayah (kode bila ada; tanpa kode memakai parent+raw name)
- **Primary key**: geo_key (surrogate deterministik) - disetujui manusia (D1-f, 2026-12-07)
- **Jumlah baris**: 3.235
- **Periode**: master wilayah 2026-04-30; kecamatan dari BP Tapera SUP-001
- **Catatan**: NULL pada geography_code = 'tidak ada kode resmi', bukan bug. join_eligible hanya untuk national/province/regency.
- **Lokasi**: `data/gold/parquet/dim_geo.parquet`

| Kolom | Tipe | NULL | % NULL | Peran | Contoh nilai |
|---|---|---|---|---|---|
| `geo_key` | string | 0 | 0.0% | PK (surrogate) | geo_e9ff604decd4c669 | geo_e6c4a6ed02f70658 | geo_e4012ac592714ec4 |
| `geography_level` | string | 0 | 0.0% |  | district | national | province |
| `geography_code` | string | 2682 | 82.9% |  | 99 | 11 | 12 |
| `geography_name` | string | 0 | 0.0% |  | 2 x 11 Kayu Tanam | Abang | Abeli |
| `geography_name_norm` | string | 0 | 0.0% |  | 2 x 11 kayu tanam | abang | abeli |
| `geography_name_key` | string | 0 | 0.0% |  | 2 x 11 kayu tanam | abang | abeli |
| `parent_geography_code` | string | 43 | 1.3% |  | 1306 | 5107 | 7471 |
| `parent_geography_name` | string | 39 | 1.2% |  | KAB PADANG PARIAMAN | KAB KARANGASEM | KOTA KENDARI |
| `province_code` | string | 5 | 0.2% |  | 13 | 51 | 74 |
| `province_name` | string | 5 | 0.2% |  | SUMATERA BARAT | BALI | SULAWESI TENGGARA |
| `valid_from` | string | 0 | 0.0% |  | 2026-01-01 | 2025-01-01 |
| `valid_to` | string | 3235 | 100.0% |  |  |
| `master_vintage` | string | 2682 | 82.9% |  | 2026-04-30 |
| `source` | string | 0 | 0.0% |  | BP Tapera SUP-001 (nama kecamatan; kode resmi tidak tersedia di lingkungan ini)  |
| `reference_year` | bigint | 0 | 0.0% |  | [2025, 2026] |
| `validation_status` | string | 0 | 0.0% |  | name_matched_no_official_code | unmatched_code | verified |
| `is_official_code` | boolean | 0 | 0.0% |  | ['False', 'True'] |
| `join_eligible` | boolean | 0 | 0.0% |  | ['False', 'True'] |
| `is_unmapped_renamed` | boolean | 0 | 0.0% |  | ['False', 'True'] |
| `key_basis` | string | 0 | 0.0% |  | level+parent_geography_code+geography_name | level+parent_geography_name+geograp |
| `decision_status` | string | 0 | 0.0% | metadata semantik | approved_contract_D1f |

## `dim_period`

- **Tujuan**: Dimensi periode terunified: triwulan (BI), bulan (Tapera), tahunan (BPS).
- **Grain**: satu baris per (period_type, period_key)
- **Primary key**: period_key_id (surrogate deterministik) + (period_type, period_key)
- **Jumlah baris**: 117
- **Periode**: 2018Q1 .. 2026Q3 (quarter), 2020-06 .. 2026-11 (month), 2019/2023/2025/2026 (annual)
- **Catatan**: period_index dihitung ulang mulai 1 per period_type (Silver mulai 8073).
- **Lokasi**: `data/gold/parquet/dim_period.parquet`

| Kolom | Tipe | NULL | % NULL | Peran | Contoh nilai |
|---|---|---|---|---|---|
| `period_key_id` | string | 0 | 0.0% | PK (surrogate) | per_5ec5e91fcdec4365 | per_9d06230c20e1291e | per_7a39f14fc428ce4d |
| `period_type` | string | 0 | 0.0% |  | annual | month | quarter |
| `period_key` | string | 0 | 0.0% |  | 2019 | 2023 | 2025 |
| `year` | bigint | 0 | 0.0% |  | [2018, 2019, 2020, 2021] |
| `quarter` | bigint | 82 | 70.1% |  | [1, 2, 3, 4] |
| `quarter_label` | string | 82 | 70.1% |  | Q1 | Q2 | Q3 |
| `month` | bigint | 39 | 33.3% |  | [1, 2, 3, 4] |
| `period_label` | string | 0 | 0.0% |  | 2019 | 2023 | 2025 |
| `period_index` | bigint | 0 | 0.0% |  | [1, 2, 3, 4] |
| `is_period_end` | boolean | 0 | 0.0% |  | ['False', 'True'] |
| `source_institution` | string | 0 | 0.0% | provenance | BPS | BP Tapera | Bank Indonesia |
| `decision_status` | string | 0 | 0.0% | metadata semantik | approved_contract_D1 |

## `dim_wilayah_successor`

- **Tujuan**: Metadata perubahan nama wilayah. TABEL METADATA, bukan tabel join.
- **Grain**: satu baris per (nama_baru, nama_lama)
- **Primary key**: successor_key (surrogate deterministik) + (nama_baru, nama_lama)
- **Jumlah baris**: 32
- **Periode**: bukti BPS snapshot 2026-11-05 vs master v1 (2026-04-30)
- **Catatan**: Semua baris join_eligible=false. Tidak pernah dipakai sebagai kunci join.
- **Lokasi**: `data/gold/parquet/dim_wilayah_successor.parquet`

| Kolom | Tipe | NULL | % NULL | Peran | Contoh nilai |
|---|---|---|---|---|---|
| `successor_key` | string | 0 | 0.0% | PK (surrogate) | succ_068bb99c218b0f39 | succ_14302fe371beb0f1 | succ_246ba639708093c7 |
| `nama_baru` | string | 0 | 0.0% |  | Nabire | Intan Jaya | Yahukimo |
| `nama_lama` | string | 0 | 0.0% |  | Nabire | Intan Jaya | Yahukimo |
| `kode_lama` | string | 0 | 0.0% |  | 9604 | 9606 | 9707 |
| `nama_lama_canonical` | string | 0 | 0.0% |  | Nabire | Intan Jaya | Yahukimo |
| `provinsi_kode_lama` | string | 0 | 0.0% |  | 96 | 97 | 95 |
| `bukti_sumber` | string | 0 | 0.0% |  | BPS Statistics Table 2026-11-05 label (kode payload 9404) vs master v1 (kode 960 |
| `cakupan_tidak_terdefinisi` | boolean | 0 | 0.0% |  | ['False', 'True'] |
| `status_terpetakan` | string | 0 | 0.0% |  | not_mapped_code_change_only | mapped_same_code | unmapped_vintage_2026_renamed |
| `master_vintage` | string | 0 | 0.0% |  | 2026-04-30 |
| `jenis_perubahan` | string | 0 | 0.0% |  | ganti_kode | label_pemendekan | ganti_nama_gabungan_tanpa_kode_terpisah |
| `confidence` | string | 0 | 0.0% |  | sedang | tinggi | rendah |
| `join_eligible` | boolean | 0 | 0.0% |  | ['False'] |
| `dampak_join` | string | 0 | 0.0% |  | Nihil saat ini: Silver konsisten memakai kode master v1 dan kode baru tidak puny |
| `source` | string | 0 | 0.0% |  | D1-e (docs/gold_human_decision_review.md §1.3) | D1 (docs/gold_decision_freeze.m |
| `decision_status` | string | 0 | 0.0% | metadata semantik | approved_contract_D1 |

## `gold_geography_exceptions`

- **Tujuan**: Karantina seluruh baris Gold yang gagal dipetakan atau punya karakter khusus.
- **Grain**: satu baris per (source_table, exception_type, wilayah/label)
- **Primary key**: tanpa PK (tabel audit); kunci alami = source_table + exception_type + raw_region_name
- **Jumlah baris**: 13
- **Periode**: sesuai sumber
- **Catatan**: affected_row_count = jumlah baris terdampak per kelompok. Tabel QA/audit, bukan untuk dashboard.
- **Lokasi**: `data/gold/parquet/gold_geography_exceptions.parquet`

| Kolom | Tipe | NULL | % NULL | Peran | Contoh nilai |
|---|---|---|---|---|---|
| `source_table` | string | 0 | 0.0% | provenance | gold_housing_backlog | gold_housing_condition | gold_price_growth |
| `source_row_key` | string | 0 | 0.0% | kunci jejak audit | regency␟Kab. Bolaang Mongondow␟1␟backlog_2␟2025 | regency␟Kab. Ogan Komering Ulu |
| `source_file` | string | 0 | 0.0% | provenance | bps_statistik_perumah_2026.pdf | BPS Statistics Table | shpr_series_2025Q3.xlsx |
| `exception_type` | string | 0 | 0.0% |  | unmapped_truncated_source_label | unmapped_vintage_2026_renamed | settlement_typ |
| `exception_reason` | string | 0 | 0.0% |  | Label sumber tidak punya kode wilayah resmi yang dapat dibuktikan; nilai tetap N |
| `raw_region_name` | string | 0 | 0.0% |  | Kab. Bolaang Mongondow | Kab. Ogan Komering Ulu | Kab. Kepulauan Tanimbar |
| `raw_geography_code` | string | 9 | 69.2% |  | 7101,7107,7110,7111 | 1601,1608,1609 | 6472 |
| `source_vintage` | string | 0 | 0.0% |  | 2025 | 2019 | 2025Q3; 2026Q3 |
| `affected_row_count` | bigint | 0 | 0.0% |  | [1, 3, 4, 8] |
| `exception_detected_at_utc` | string | 0 | 0.0% |  | 2026-12-07T18:05:17+00:00 |

## `gold_housing_backlog`

- **Tujuan**: Backlog perumahan (Backlog 1 & 2) per wilayah dan tahun observasi.
- **Grain**: (geography_level, geography_name, geography_name_occurrence, backlog_type, observation_year)
- **Primary key**: backlog_key + grain
- **Jumlah baris**: 2.212
- **Periode**: 2025, 2026 (tahunan)
- **Catatan**: backlog_1 dan backlog_2 TIDAK boleh dijumlahkan. 36 baris bernilai NULL (nilai sumber hilang) - NULL bukan 0. unit: persen dan ribu rumah tangga.
- **Lokasi**: `data/gold/parquet/gold_housing_backlog.parquet`

| Kolom | Tipe | NULL | % NULL | Peran | Contoh nilai |
|---|---|---|---|---|---|
| `backlog_key` | string | 0 | 0.0% | PK (surrogate) | hb_002de7d5805c9bfa | hb_005fcb9709b948cb | hb_0060b3b4c6c18bc5 |
| `source_row_key` | string | 0 | 0.0% | kunci jejak audit | regency␟Kota Sawah Lunto␟1␟backlog_2␟2026 | regency␟Kab. Asahan␟1␟backlog_1␟2025 |
| `geography_level` | string | 0 | 0.0% |  | regency | province | national |
| `geography_code` | string | 36 | 1.6% |  | 1373 | 1208 | 3215 |
| `geography_name` | string | 0 | 0.0% |  | Kota Sawah Lunto | Kab. Asahan | Kab. Karawang |
| `geography_name_source` | string | 0 | 0.0% |  | Kota Sawah Lunto | Kab. Asahan | Kab. Karawang |
| `geography_name_occurrence` | bigint | 0 | 0.0% |  | [1, 2, 3, 4] |
| `geography_name_canonical` | string | 36 | 1.6% |  | Kota Sawah Lunto | Asahan | Karawang |
| `geography_match_status` | string | 0 | 0.0% |  | matched | unmatched | ambiguous_truncated_name |
| `geography_status` | string | 0 | 0.0% |  | mapped_official_code | unmapped_vintage_2026_renamed | unmapped_truncated_source |
| `candidate_codes` | string | 2184 | 98.7% |  | 7101,7107,7110,7111 | 1601,1608,1609 |
| `name_match_method` | string | 0 | 0.0% |  | official_code | unmatched |
| `is_official_code` | boolean | 0 | 0.0% |  | ['False', 'True'] |
| `join_eligible` | boolean | 0 | 0.0% |  | ['False', 'True'] |
| `backlog_type` | string | 0 | 0.0% |  | backlog_2 | backlog_1 |
| `backlog_type_label` | string | 0 | 0.0% |  | Backlog 2 - pemilik rumah tidak layak huni | Backlog 1 - tinggal di rumah bukan  |
| `observation_year` | bigint | 0 | 0.0% |  | [2025, 2026] |
| `observation_period_type` | string | 0 | 0.0% |  | annual |
| `frequency` | string | 0 | 0.0% |  | tahunan |
| `backlog_pct` | double | 36 | 1.6% |  | 17.77, 16.53, 8 |
| `backlog_households_thousand` | double | 36 | 1.6% |  | 2.93, 31.22, 53.02 |
| `value_pct_status` | string | 0 | 0.0% |  | value | missing_source_na | missing_source_dash |
| `households_thousand_status` | string | 0 | 0.0% |  | value | missing_source_na | missing_source_dash |
| `is_source_value_missing` | boolean | 0 | 0.0% |  | ['False', 'True'] |
| `unit_pct` | string | 0 | 0.0% |  | persen |
| `unit_households` | string | 0 | 0.0% |  | ribu rumah tangga |
| `indicator_definition` | string | 0 | 0.0% |  | Backlog 1 = rumah tangga tinggal di rumah bukan milik sendiri dan tidak memiliki |
| `coverage_denominator` | bigint | 0 | 0.0% |  | [39, 514] |
| `coverage_note` | string | 0 | 0.0% |  | 21 baris wilayah sumber menghasilkan 36 baris fact dengan kedua kolom NULL, atau |
| `is_national_aggregate` | boolean | 0 | 0.0% |  | ['False', 'True'] |
| `qc_flag` | string | 0 | 0.0% |  | ok | ambiguous_truncated_source_name | source_value_missing |
| `extraction_status` | string | 0 | 0.0% |  | ok |
| `source_page` | bigint | 0 | 0.0% |  | [41, 42, 43, 44] |
| `source_line` | bigint | 0 | 0.0% |  | [2081, 2082, 2083, 2084] |
| `source_text` | string | 0 | 0.0% |  | Kota Sawah Lunto              18,13                17,77           2,96          |
| `source_table` | string | 0 | 0.0% | provenance | Tabel 2.4 | Tabel 2.2 | Tabel 2.1 |
| `source_file` | string | 0 | 0.0% | provenance | bps_statistik_perumah_2026.pdf |
| `source_institution` | string | 0 | 0.0% | provenance | BPS |
| `source_publication` | string | 0 | 0.0% | provenance | Statistik Perumahan 2026 (katalog 3303002) |
| `retrieved_at_utc` | string | 0 | 0.0% | provenance | 2026-11-30T05:01:38+00:00 | 2026-11-30T05:01:37+00:00 | 2026-11-30T05:01:39+00:0 |
| `metric_class` | string | 0 | 0.0% | metadata semantik | housing_backlog_share |
| `metric_basis` | string | 0 | 0.0% | metadata semantik | backlog_1_and_backlog_2_not_additive |
| `is_stock_snapshot` | boolean | 0 | 0.0% | metadata semantik | ['False'] |
| `decision_status` | string | 0 | 0.0% | metadata semantik | approved_contract_D2 |

## `gold_housing_condition`

- **Tujuan**: Indikator kondisi perumahan per wilayah, indikator, dan tahun.
- **Grain**: (geography_level, geography_name, indicator_code, observation_year)
- **Primary key**: condition_key + grain
- **Jumlah baris**: 1.148
- **Periode**: 2019 (3 baris settlement_type), 2025
- **Catatan**: value = persen, tidak additive. 3 baris settlement_type bukan wilayah (geography_code NULL, join_eligible=false).
- **Lokasi**: `data/gold/parquet/gold_housing_condition.parquet`

| Kolom | Tipe | NULL | % NULL | Peran | Contoh nilai |
|---|---|---|---|---|---|
| `condition_key` | string | 0 | 0.0% | PK (surrogate) | hc_01433542d7ff907e | hc_01eb010fccd40881 | hc_01fe5f4eabe35142 |
| `source_row_key` | string | 0 | 0.0% | kunci jejak audit | regency␟Tanah Datar␟luas_lantai_ge7_2␟2025 | regency␟Takalar␟hunian_layak␟2025 | |
| `geography_level` | string | 0 | 0.0% |  | regency | province | settlement_type |
| `geography_code` | string | 3 | 0.3% |  | 1305 | 7305 | 9271 |
| `geography_name` | string | 0 | 0.0% |  | Tanah Datar | Takalar | Kota Sorong |
| `geography_name_canonical` | string | 3 | 0.3% |  | Tanah Datar | Takalar | Kota Sorong |
| `geography_match_status` | string | 0 | 0.0% |  | matched | not_geographic |
| `is_official_code` | boolean | 0 | 0.0% |  | ['False', 'True'] |
| `join_eligible` | boolean | 0 | 0.0% |  | ['False', 'True'] |
| `name_match_method` | string | 0 | 0.0% |  | official_code | unmatched |
| `indicator_code` | string | 0 | 0.0% |  | luas_lantai_ge7_2 | hunian_layak | status_kepemilikan_milik_sendiri |
| `indicator_subcategory` | string | 0 | 0.0% |  |  | Perkotaan + Perdesaan | Perdesaan |
| `indicator_definition` | string | 0 | 0.0% |  | Persentase rumah tangga dengan luas lantai per kapita >= 7,2 m2 | Persentase rum |
| `settlement_type` | string | 1145 | 99.7% |  | Perkotaan + Perdesaan | Perdesaan | Perkotaan |
| `observation_year` | bigint | 0 | 0.0% |  | [2019, 2025] |
| `observation_period_type` | string | 0 | 0.0% |  | annual |
| `is_outlier_year` | boolean | 0 | 0.0% |  | ['False', 'True'] |
| `frequency` | string | 0 | 0.0% |  | tahunan |
| `value` | double | 0 | 0.0% |  | 97.77, 85.06, 87.87 |
| `unit` | string | 0 | 0.0% |  | persen |
| `is_national_aggregate` | boolean | 0 | 0.0% |  | ['False', 'True'] |
| `source_table` | string | 0 | 0.0% | provenance | luas_lantai_ge7_2_m2_per_kapita_per_kabupaten_kota | hunian_layak_per_kabupaten_ |
| `source_file` | string | 0 | 0.0% | provenance | BPS Statistics Table |
| `source_publication` | string | 0 | 0.0% | provenance | BPS Statistics Table |
| `source_institution` | string | 0 | 0.0% | provenance | BPS |
| `retrieved_at_utc` | string | 0 | 0.0% | provenance | 2026-11-30T05:01:39+00:00 |
| `metric_class` | string | 0 | 0.0% | metadata semantik | housing_condition_indicator |
| `metric_basis` | string | 0 | 0.0% | metadata semantik | bps_survey_observation |
| `is_stock_snapshot` | boolean | 0 | 0.0% | metadata semantik | ['False'] |
| `decision_status` | string | 0 | 0.0% | metadata semantik | approved_contract_D |

## `gold_price_growth`

- **Tujuan**: Pertumbuhan indeks SHPR (qoq & yoy) dengan penanda anomali sumber.
- **Grain**: (area, building_type, period, vintage, growth_type)
- **Primary key**: price_growth_key + (area, building_type, period, vintage, growth_type)
- **Jumlah baris**: 4.864
- **Periode**: sama dengan gold_price_index
- **Catatan**: growth_value_pct = persen. 16 baris anomali (anomaly_flag) is_forecasting_eligible=false. Nilai sumber tidak diubah.
- **Lokasi**: `data/gold/parquet/gold_price_growth.parquet`

| Kolom | Tipe | NULL | % NULL | Peran | Contoh nilai |
|---|---|---|---|---|---|
| `price_growth_key` | string | 0 | 0.0% | PK (surrogate) | pg_00288f2118dfb360 | pg_0029659f06272326 | pg_002e46cf668911e5 |
| `source_row_key` | string | 0 | 0.0% | kunci jejak audit | JABODEBEK-BANTEN␟KECIL␟2026Q3␟2026Q3␟yoy | BANDAR LAMPUNG␟KECIL␟2022Q3␟2026Q3␟yo |
| `area` | string | 0 | 0.0% |  | JABODEBEK-BANTEN | BANDAR LAMPUNG | YOGYAKARTA |
| `area_label_variant` | string | 4608 | 94.7% |  | GABUNGAN 16 KOTA (TERMASUK JABODEBEK DAN BANTEN) |
| `area_label_source` | string | 0 | 0.0% |  | JABODEBEK-BANTEN | BANDAR LAMPUNG | YOGYAKARTA |
| `series_type` | string | 0 | 0.0% |  | multi_city_aggregate | city |
| `geography_level` | string | 0 | 0.0% |  | city | regency | aggregate_group |
| `geography_code` | string | 512 | 10.5% |  | 1871 | 3471 | 3374 |
| `geography_name` | string | 256 | 5.3% |  | Kota Bandar Lampung | Kota Yogyakarta | Kota Semarang |
| `geography_match_status` | string | 0 | 0.0% |  | ambiguous_multi_region | matched | non_geographic_aggregate |
| `is_official_code` | boolean | 0 | 0.0% |  | ['False', 'True'] |
| `join_eligible` | boolean | 0 | 0.0% |  | ['False', 'True'] |
| `building_type` | string | 0 | 0.0% |  | KECIL | MENENGAH | TOTAL |
| `building_type_label` | string | 0 | 0.0% |  | Rumah tipe kecil/sederhana | Rumah tipe menengah | Gabungan semua tipe bangunan |
| `period` | string | 0 | 0.0% |  | 2026Q3 | 2022Q3 | 2025Q3 |
| `year` | bigint | 0 | 0.0% |  | [2022, 2023, 2024, 2025] |
| `quarter` | bigint | 0 | 0.0% |  | [1, 2, 3, 4] |
| `vintage` | string | 0 | 0.0% |  | 2026Q3 | 2025Q3 |
| `growth_type` | string | 0 | 0.0% |  | yoy | qoq |
| `growth_value_pct` | double | 0 | 0.0% |  | 0.37, 1.45, 4.11271 |
| `base_year` | bigint | 0 | 0.0% |  | [2018] |
| `index_constructor` | string | 0 | 0.0% |  | Bank Indonesia |
| `anomaly_flag` | string | 0 | 0.0% |  | none | anomaly_rebase_2002_2018 |
| `anomaly_detail` | string | 4848 | 99.7% |  | published_growth_pct=-0.478519 vs recomputed_growth_pct=-0.705996; delta=0.22747 |
| `anomaly_severity` | string | 0 | 0.0% |  | none | material |
| `is_forecasting_eligible` | boolean | 0 | 0.0% |  | ['False', 'True'] |
| `is_excluded_aggregate_fragment` | boolean | 0 | 0.0% |  | ['False'] |
| `qoq_available` | boolean | 0 | 0.0% |  | ['True'] |
| `growth_recomputed_pct` | double | 1292 | 26.6% |  | 0.373167, 4.11271, 0.659322 |
| `delta_pp` | double | 1292 | 26.6% |  | -0.00316748, 0, 0.000678407 |
| `qc_flag` | string | 0 | 0.0% |  | ok | carried_forward | anomaly_rebase_2002_2018 |
| `qc_note` | string | 0 | 0.0% |  |  | nilai identik dengan triwulan sebelumnya |
| `source_table` | string | 0 | 0.0% | provenance | bank_indonesia/fact_price_growth |
| `source_file` | string | 0 | 0.0% | provenance | shpr_series_2026Q3.xlsx | shpr_series_2025Q3.xlsx |
| `source_institution` | string | 0 | 0.0% | provenance | Bank Indonesia |
| `source_dataset` | string | 0 | 0.0% | provenance | SHPR Pasar Primer (IHPR Primer) |
| `retrieved_at_utc` | string | 0 | 0.0% | provenance | 2026-11-30T04:56:39+00:00 |
| `retrieved_at_utc_source` | string | 0 | 0.0% |  | derived_from_fact_price_index_same_source_file |
| `metric_class` | string | 0 | 0.0% | metadata semantik | growth_rate |
| `metric_basis` | string | 0 | 0.0% | metadata semantik | published_growth_pct_vs_recomputed_index |
| `is_stock_snapshot` | boolean | 0 | 0.0% | metadata semantik | ['False'] |
| `decision_status` | string | 0 | 0.0% | metadata semantik | approved_contract_D4 |

## `gold_price_index`

- **Tujuan**: Indeks harga properti primer BI (IHPR Primer) per area, tipe bangunan, triwulan, vintage.
- **Grain**: (area, building_type, period, vintage)
- **Primary key**: price_index_key + (area, building_type, period, vintage)
- **Jumlah baris**: 2.680
- **Periode**: 2018Q1 .. 2026Q3; vintage 2025Q3 dan 2026Q3
- **Catatan**: index_value adalah INDEKS (base_year 2018), bukan rupiah. Tidak boleh diagregasi lintas area (sum/avg antar-kota dilarang).
- **Lokasi**: `data/gold/parquet/gold_price_index.parquet`

| Kolom | Tipe | NULL | % NULL | Peran | Contoh nilai |
|---|---|---|---|---|---|
| `price_index_key` | string | 0 | 0.0% | PK (surrogate) | pi_0031aa8cc531fc05 | pi_00563a782a417a56 | pi_005a0933baaa3119 |
| `source_row_key` | string | 0 | 0.0% | kunci jejak audit | SURABAYA␟TOTAL␟2024Q2␟2026Q3 | BANDUNG␟MENENGAH␟2026Q1␟2026Q3 | MANADO␟TOTAL␟202 |
| `area` | string | 0 | 0.0% |  | SURABAYA | BANDUNG | MANADO |
| `area_label_variant` | string | 2680 | 100.0% |  |  |
| `area_label_source` | string | 0 | 0.0% |  | SURABAYA | BANDUNG | MANADO |
| `series_type` | string | 0 | 0.0% |  | city | national | multi_city_aggregate |
| `geography_level` | string | 0 | 0.0% |  | regency | national | city |
| `geography_code` | string | 256 | 9.6% |  | 3578 | 3273 | 7171 |
| `geography_name` | string | 128 | 4.8% |  | Kota Surabaya | Kota Bandung | Kota Manado |
| `geography_match_status` | string | 0 | 0.0% |  | matched | ambiguous_multi_region | non_geographic_aggregate |
| `is_official_code` | boolean | 0 | 0.0% |  | ['False', 'True'] |
| `join_eligible` | boolean | 0 | 0.0% |  | ['False', 'True'] |
| `building_type` | string | 0 | 0.0% |  | TOTAL | MENENGAH | BESAR |
| `building_type_label` | string | 0 | 0.0% |  | Gabungan semua tipe bangunan | Rumah tipe menengah | Rumah tipe besar |
| `period` | string | 0 | 0.0% |  | 2024Q2 | 2026Q1 | 2024Q4 |
| `year` | bigint | 0 | 0.0% |  | [2018, 2019, 2020, 2021] |
| `quarter` | bigint | 0 | 0.0% |  | [1, 2, 3, 4] |
| `vintage` | string | 0 | 0.0% |  | 2026Q3 | 2025Q3 |
| `index_value` | double | 0 | 0.0% |  | 108.21, 111.7, 112.94 |
| `base_year` | bigint | 0 | 0.0% |  | [2018] |
| `index_type` | string | 0 | 0.0% |  | IHPR_Primer |
| `market_segment` | string | 0 | 0.0% |  | primer |
| `index_constructor` | string | 0 | 0.0% |  | Bank Indonesia |
| `qc_flag` | string | 0 | 0.0% |  | ok | carried_forward |
| `qc_note` | string | 0 | 0.0% |  |  | nilai identik dengan triwulan sebelumnya |
| `source_table` | string | 0 | 0.0% | provenance | bank_indonesia/fact_price_index |
| `source_file` | string | 0 | 0.0% | provenance | shpr_series_2026Q3.xlsx | shpr_series_2025Q3.xlsx |
| `source_institution` | string | 0 | 0.0% | provenance | Bank Indonesia |
| `source_dataset` | string | 0 | 0.0% | provenance | SHPR Pasar Primer (IHPR Primer) |
| `retrieved_at_utc` | string | 0 | 0.0% | provenance | 2026-11-30T04:56:39+00:00 |
| `metric_class` | string | 0 | 0.0% | metadata semantik | index_level |
| `metric_basis` | string | 0 | 0.0% | metadata semantik | index_value_base_year_2018 |
| `is_stock_snapshot` | boolean | 0 | 0.0% | metadata semantik | ['False'] |
| `decision_status` | string | 0 | 0.0% | metadata semantik | approved_contract_A |

## `gold_socioeconomic`

- **Tujuan**: Konteks daya beli dan status kepemilikan per wilayah dan tahun.
- **Grain**: (geography_level, geography_name, indicator_code, indicator_subcategory, observation_year)
- **Primary key**: socioeconomic_key + grain
- **Jumlah baris**: 623
- **Periode**: 2026 (pengeluaran per kapita), 2023 (proporsi milik/sewa)
- **Catatan**: Dua panel berbeda tahun; jangan digabung. Unit berbeda antar indikator (ribu rupiah/orang/tahun vs persen) - wajib cek unit saat membandingkan.
- **Lokasi**: `data/gold/parquet/gold_socioeconomic.parquet`

| Kolom | Tipe | NULL | % NULL | Peran | Contoh nilai |
|---|---|---|---|---|---|
| `socioeconomic_key` | string | 0 | 0.0% | PK (surrogate) | so_002407fd541821f5 | so_0124b7ba550906b2 | so_012cc5bb0947e9a8 |
| `source_row_key` | string | 0 | 0.0% | kunci jejak audit | regency␟Bolaang Mongondow Timur␟pengeluaran_per_kapita␟␟2026 | province␟SULAWESI |
| `geography_level` | string | 0 | 0.0% |  | regency | province | national |
| `geography_code` | string | 0 | 0.0% |  | 7111 | 76 | 9409 |
| `geography_name` | string | 0 | 0.0% |  | Bolaang Mongondow Timur | SULAWESI BARAT | Biak Numfor |
| `geography_name_canonical` | string | 0 | 0.0% |  | Bolaang Mongondow Timur | SULAWESI BARAT | Biak Numfor |
| `geography_match_status` | string | 0 | 0.0% |  | matched |
| `is_official_code` | boolean | 0 | 0.0% |  | ['True'] |
| `join_eligible` | boolean | 0 | 0.0% |  | ['True'] |
| `name_match_method` | string | 0 | 0.0% |  | official_code |
| `entity_type` | string | 0 | 0.0% |  | regency | province | national |
| `entity_type_source` | string | 0 | 0.0% |  | silver_geography_level |
| `indicator_code` | string | 0 | 0.0% |  | pengeluaran_per_kapita | proporsi_milik_dan_sewa |
| `indicator_subcategory` | string | 0 | 0.0% |  |  | Sewa/Kontrak | Milik Sendiri |
| `subcategory_source` | string | 0 | 0.0% |  |  | kode var dari kunci payload BPS; label mengikuti judul tabel resmi BPS |
| `indicator_definition` | string | 0 | 0.0% |  | Pengeluaran per kapita (metode baru) | Proporsi rumah tangga menurut status kepe |
| `panel_id` | string | 0 | 0.0% |  | per_capita_expenditure | ownership_share |
| `observation_year` | bigint | 0 | 0.0% |  | [2023, 2026] |
| `observation_period_type` | string | 0 | 0.0% |  | annual |
| `frequency` | string | 0 | 0.0% |  | tahunan |
| `value` | double | 0 | 0.0% |  | 10958, 10766, 11215 |
| `unit` | string | 0 | 0.0% |  | ribu rupiah/orang/tahun | persen |
| `is_national_aggregate` | boolean | 0 | 0.0% |  | ['False', 'True'] |
| `source_geography_key` | string | 0 | 0.0% |  | 711141601260 | 760041601260 | 940941601260 |
| `source_table` | string | 0 | 0.0% | provenance | pengeluaran_per_kapita_disesuaikan_metode_baru | proporsi_status_kepemilikan_mil |
| `source_file` | string | 0 | 0.0% | provenance | BPS Statistics Table |
| `source_publication` | string | 0 | 0.0% | provenance | BPS Statistics Table |
| `source_institution` | string | 0 | 0.0% | provenance | BPS |
| `retrieved_at_utc` | string | 0 | 0.0% | provenance | 2026-11-30T05:01:39+00:00 |
| `metric_class` | string | 0 | 0.0% | metadata semantik | socioeconomic_indicator |
| `metric_basis` | string | 0 | 0.0% | metadata semantik | bps_panel_observation |
| `is_stock_snapshot` | boolean | 0 | 0.0% | metadata semantik | ['False'] |
| `decision_status` | string | 0 | 0.0% | metadata semantik | approved_contract_E |

## `gold_supply_project_latest`

- **Tujuan**: Status TERAKHIR YANG TERCATAT per proyek Tapera (bukan stok).
- **Grain**: (perumahan, pengembang, tipe_rumah, kecamatan)
- **Primary key**: supply_project_latest_key + grain
- **Jumlah baris**: 34.470
- **Periode**: state_as_of 2020-06 .. 2026-11 (78 bulan)
- **Catatan**: TIDAK boleh dijumlahkan menjadi stok/portofolio belum terjual. metric_basis=latest_recorded_state_not_stock, is_stock_snapshot=false. age_months/is_stale mengukur kedalaman data (ambang 12 bulan, PROPOSED).
- **Lokasi**: `data/gold/parquet/gold_supply_project_latest.parquet`

| Kolom | Tipe | NULL | % NULL | Peran | Contoh nilai |
|---|---|---|---|---|---|
| `supply_project_latest_key` | string | 0 | 0.0% | PK (surrogate) | spl_0002598e5c5492b9 | spl_000270b33cdb378e | spl_0004d0c97d685539 |
| `source_row_key` | string | 0 | 0.0% | kunci jejak audit | Griya Bhina Karya 8|PT PUTRA BHINA KARYA|tapak | Mutiara Tegalbang|PT DIPO MAKMU |
| `state_source_row_id` | string | 0 | 0.0% | kunci jejak audit | Griya Bhina Karya 8|PT PUTRA BHINA KARYA|tapak | Mutiara Tegalbang|PT DIPO MAKMU |
| `perumahan` | string | 0 | 0.0% |  | Griya Bhina Karya 8 | Mutiara Tegalbang | GRIYA TRILOKA LALOMBAKU |
| `pengembang` | string | 0 | 0.0% |  | PT PUTRA BHINA KARYA | PT DIPO MAKMUR SENTOSA | GRIYA TRILOKA UTAMA |
| `asosiasi` | string | 475 | 1.4% |  | HIMPERRA | REI | APERSI |
| `provinsi` | string | 0 | 0.0% |  | JAWA TENGAH | JAWA TIMUR | SULAWESI TENGGARA |
| `province_code` | string | 0 | 0.0% |  | 33 | 35 | 74 |
| `kabupaten` | string | 0 | 0.0% |  | KAB SRAGEN | KAB TUBAN | KOTA KENDARI |
| `regency_code` | string | 10 | 0.0% |  | 3314 | 3523 | 7471 |
| `regency_code_source` | string | 0 | 0.0% |  | silver_fact |
| `kecamatan` | string | 0 | 0.0% |  | Sragen | Palang | Wua-Wua |
| `geography_mapping_status` | string | 0 | 0.0% |  | matched | unmatched |
| `is_official_code` | boolean | 0 | 0.0% |  | ['False', 'True'] |
| `join_eligible` | boolean | 0 | 0.0% |  | ['False', 'True'] |
| `tipe_rumah` | string | 0 | 0.0% |  | tapak | susun |
| `state_as_of` | string | 0 | 0.0% |  | 2025-05 | 2026-10 | 2024-05 |
| `state_as_of_month` | string | 0 | 0.0% |  | 2025-05 | 2026-10 | 2024-05 |
| `state_year` | bigint | 0 | 0.0% |  | [2020, 2021, 2022, 2023] |
| `age_months` | bigint | 0 | 0.0% |  | [0, 1, 2, 3] |
| `is_stale` | boolean | 0 | 0.0% |  | ['False', 'True'] |
| `subsidi_kavling` | double | 0 | 0.0% |  | 0, 1, 5 |
| `subsidi_pembangunan` | double | 0 | 0.0% |  | 0, 1, 5 |
| `subsidi_dibooking` | double | 0 | 0.0% |  | 0, 4, 1 |
| `subsidi_ready` | double | 0 | 0.0% |  | 1, 0, 16 |
| `subsidi_terjual` | double | 0 | 0.0% |  | 1, 2, 55 |
| `komersil` | double | 0 | 0.0% |  | 0, 1, 2 |
| `komersil_pembangunan` | double | 0 | 0.0% |  | 0, 1, 2 |
| `komersil_dibooking` | double | 0 | 0.0% |  | 0, 1, 56 |
| `komersil_tersedia` | double | 0 | 0.0% |  | 0, 2, 1 |
| `komersil_terjual` | double | 0 | 0.0% |  | 0, 1, 7 |
| `total_units_recorded` | double | 0 | 0.0% |  | 2, 55, 1 |
| `is_duplicate_grain` | boolean | 0 | 0.0% |  | ['False', 'True'] |
| `duplicate_group_size` | bigint | 0 | 0.0% |  | [1, 2, 3, 4] |
| `data_nature` | string | 0 | 0.0% |  | latest_recorded_state |
| `metric_class` | string | 0 | 0.0% | metadata semantik | administrative_status_record |
| `metric_class_note` | string | 0 | 0.0% |  | Status terakhir yang tercatat per proyek (state recorded), bukan stok aktual; ni |
| `metric_basis` | string | 0 | 0.0% | metadata semantik | latest_recorded_state_not_stock |
| `is_stock_snapshot` | boolean | 0 | 0.0% | metadata semantik | ['False'] |
| `note` | string | 0 | 0.0% |  | Status terakhir yang tercatat per proyek; bukan stok historis dan bukan snapshot |
| `source_table` | string | 0 | 0.0% | provenance | bp_tapera/fact_supply_project_latest |
| `source_file` | string | 0 | 0.0% | provenance | sup-001_data-supply-perumahan.csv |
| `source_dataset` | string | 0 | 0.0% | provenance | BP Tapera SUP-001 |
| `retrieved_at_utc` | string | 0 | 0.0% | provenance | 2026-11-30T05:05:02+00:00 |
| `decision_status` | string | 0 | 0.0% | metadata semantik | approved_contract_D3_D3g |
