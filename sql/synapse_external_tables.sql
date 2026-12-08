-- External table Synapse SQL (serverless) di atas tabel Gold Parquet.
-- Dibuat oleh scripts/build_synapse_sql.py - jangan diedit manual.
-- Dijalankan lewat scripts/synapse_sql_query.py.
USE ihmi_sql;
-- Data source dan file format memakai managed identity workspace.
-- DROP di depan CREATE tidak memakai `IF EXISTS` - serverless SQL
-- tidak mendukung syntax itu (SQL Server 2022+ saja).
DROP EXTERNAL FILE FORMAT ff_parquet;
CREATE EXTERNAL FILE FORMAT ff_parquet WITH (FORMAT_TYPE = PARQUET);
DROP EXTERNAL DATA SOURCE ds_projectcloud;
CREATE EXTERNAL DATA SOURCE ds_projectcloud WITH (LOCATION = 'abfss://gold@stgprojectcloud.dfs.core.windows.net/');

-- external table untuk gold_price_index
DROP EXTERNAL TABLE dbo.gold_price_index;
CREATE EXTERNAL TABLE dbo.gold_price_index (
    [price_index_key] VARCHAR(8000) NULL,
    [source_row_key] VARCHAR(8000) NULL,
    [area] VARCHAR(8000) NULL,
    [area_label_variant] VARCHAR(8000) NULL,
    [area_label_source] VARCHAR(8000) NULL,
    [series_type] VARCHAR(8000) NULL,
    [geography_level] VARCHAR(8000) NULL,
    [geography_code] VARCHAR(8000) NULL,
    [geography_name] VARCHAR(8000) NULL,
    [geography_match_status] VARCHAR(8000) NULL,
    [is_official_code] BIT NULL,
    [join_eligible] BIT NULL,
    [building_type] VARCHAR(8000) NULL,
    [building_type_label] VARCHAR(8000) NULL,
    [period] VARCHAR(8000) NULL,
    [year] BIGINT NULL,
    [quarter] BIGINT NULL,
    [vintage] VARCHAR(8000) NULL,
    [index_value] FLOAT NULL,
    [base_year] BIGINT NULL,
    [index_type] VARCHAR(8000) NULL,
    [market_segment] VARCHAR(8000) NULL,
    [index_constructor] VARCHAR(8000) NULL,
    [qc_flag] VARCHAR(8000) NULL,
    [qc_note] VARCHAR(8000) NULL,
    [source_table] VARCHAR(8000) NULL,
    [source_file] VARCHAR(8000) NULL,
    [source_institution] VARCHAR(8000) NULL,
    [source_dataset] VARCHAR(8000) NULL,
    [retrieved_at_utc] VARCHAR(8000) NULL,
    [metric_class] VARCHAR(8000) NULL,
    [metric_basis] VARCHAR(8000) NULL,
    [is_stock_snapshot] BIT NULL,
    [decision_status] VARCHAR(8000) NULL
)
WITH (
    LOCATION = 'parquet/gold_price_index.parquet',
    DATA_SOURCE = ds_projectcloud,
    FILE_FORMAT = ff_parquet
);

-- external table untuk gold_price_growth
DROP EXTERNAL TABLE dbo.gold_price_growth;
CREATE EXTERNAL TABLE dbo.gold_price_growth (
    [price_growth_key] VARCHAR(8000) NULL,
    [source_row_key] VARCHAR(8000) NULL,
    [area] VARCHAR(8000) NULL,
    [area_label_variant] VARCHAR(8000) NULL,
    [area_label_source] VARCHAR(8000) NULL,
    [series_type] VARCHAR(8000) NULL,
    [geography_level] VARCHAR(8000) NULL,
    [geography_code] VARCHAR(8000) NULL,
    [geography_name] VARCHAR(8000) NULL,
    [geography_match_status] VARCHAR(8000) NULL,
    [is_official_code] BIT NULL,
    [join_eligible] BIT NULL,
    [building_type] VARCHAR(8000) NULL,
    [building_type_label] VARCHAR(8000) NULL,
    [period] VARCHAR(8000) NULL,
    [year] BIGINT NULL,
    [quarter] BIGINT NULL,
    [vintage] VARCHAR(8000) NULL,
    [growth_type] VARCHAR(8000) NULL,
    [growth_value_pct] FLOAT NULL,
    [base_year] BIGINT NULL,
    [index_constructor] VARCHAR(8000) NULL,
    [anomaly_flag] VARCHAR(8000) NULL,
    [anomaly_detail] VARCHAR(8000) NULL,
    [anomaly_severity] VARCHAR(8000) NULL,
    [is_forecasting_eligible] BIT NULL,
    [is_excluded_aggregate_fragment] BIT NULL,
    [qoq_available] BIT NULL,
    [growth_recomputed_pct] FLOAT NULL,
    [delta_pp] FLOAT NULL,
    [qc_flag] VARCHAR(8000) NULL,
    [qc_note] VARCHAR(8000) NULL,
    [source_table] VARCHAR(8000) NULL,
    [source_file] VARCHAR(8000) NULL,
    [source_institution] VARCHAR(8000) NULL,
    [source_dataset] VARCHAR(8000) NULL,
    [retrieved_at_utc] VARCHAR(8000) NULL,
    [retrieved_at_utc_source] VARCHAR(8000) NULL,
    [metric_class] VARCHAR(8000) NULL,
    [metric_basis] VARCHAR(8000) NULL,
    [is_stock_snapshot] BIT NULL,
    [decision_status] VARCHAR(8000) NULL
)
WITH (
    LOCATION = 'parquet/gold_price_growth.parquet',
    DATA_SOURCE = ds_projectcloud,
    FILE_FORMAT = ff_parquet
);

-- external table untuk dim_period
DROP EXTERNAL TABLE dbo.dim_period;
CREATE EXTERNAL TABLE dbo.dim_period (
    [period_key_id] VARCHAR(8000) NULL,
    [period_type] VARCHAR(8000) NULL,
    [period_key] VARCHAR(8000) NULL,
    [year] BIGINT NULL,
    [quarter] BIGINT NULL,
    [quarter_label] VARCHAR(8000) NULL,
    [month] BIGINT NULL,
    [period_label] VARCHAR(8000) NULL,
    [period_index] BIGINT NULL,
    [is_period_end] BIT NULL,
    [source_institution] VARCHAR(8000) NULL,
    [decision_status] VARCHAR(8000) NULL
)
WITH (
    LOCATION = 'parquet/dim_period.parquet',
    DATA_SOURCE = ds_projectcloud,
    FILE_FORMAT = ff_parquet
);

-- external table untuk dim_geo
DROP EXTERNAL TABLE dbo.dim_geo;
CREATE EXTERNAL TABLE dbo.dim_geo (
    [geo_key] VARCHAR(8000) NULL,
    [geography_level] VARCHAR(8000) NULL,
    [geography_code] VARCHAR(8000) NULL,
    [geography_name] VARCHAR(8000) NULL,
    [geography_name_norm] VARCHAR(8000) NULL,
    [geography_name_key] VARCHAR(8000) NULL,
    [parent_geography_code] VARCHAR(8000) NULL,
    [parent_geography_name] VARCHAR(8000) NULL,
    [province_code] VARCHAR(8000) NULL,
    [province_name] VARCHAR(8000) NULL,
    [valid_from] VARCHAR(8000) NULL,
    [valid_to] VARCHAR(8000) NULL,
    [master_vintage] VARCHAR(8000) NULL,
    [source] VARCHAR(8000) NULL,
    [reference_year] BIGINT NULL,
    [validation_status] VARCHAR(8000) NULL,
    [is_official_code] BIT NULL,
    [join_eligible] BIT NULL,
    [is_unmapped_renamed] BIT NULL,
    [key_basis] VARCHAR(8000) NULL,
    [decision_status] VARCHAR(8000) NULL
)
WITH (
    LOCATION = 'parquet/dim_geo.parquet',
    DATA_SOURCE = ds_projectcloud,
    FILE_FORMAT = ff_parquet
);

-- external table untuk gold_supply_project_latest
DROP EXTERNAL TABLE dbo.gold_supply_project_latest;
CREATE EXTERNAL TABLE dbo.gold_supply_project_latest (
    [supply_project_latest_key] VARCHAR(8000) NULL,
    [source_row_key] VARCHAR(8000) NULL,
    [state_source_row_id] VARCHAR(8000) NULL,
    [perumahan] VARCHAR(8000) NULL,
    [pengembang] VARCHAR(8000) NULL,
    [asosiasi] VARCHAR(8000) NULL,
    [provinsi] VARCHAR(8000) NULL,
    [province_code] VARCHAR(8000) NULL,
    [kabupaten] VARCHAR(8000) NULL,
    [regency_code] VARCHAR(8000) NULL,
    [regency_code_source] VARCHAR(8000) NULL,
    [kecamatan] VARCHAR(8000) NULL,
    [geography_mapping_status] VARCHAR(8000) NULL,
    [is_official_code] BIT NULL,
    [join_eligible] BIT NULL,
    [tipe_rumah] VARCHAR(8000) NULL,
    [state_as_of] VARCHAR(8000) NULL,
    [state_as_of_month] VARCHAR(8000) NULL,
    [state_year] BIGINT NULL,
    [age_months] BIGINT NULL,
    [is_stale] BIT NULL,
    [subsidi_kavling] FLOAT NULL,
    [subsidi_pembangunan] FLOAT NULL,
    [subsidi_dibooking] FLOAT NULL,
    [subsidi_ready] FLOAT NULL,
    [subsidi_terjual] FLOAT NULL,
    [komersil] FLOAT NULL,
    [komersil_pembangunan] FLOAT NULL,
    [komersil_dibooking] FLOAT NULL,
    [komersil_tersedia] FLOAT NULL,
    [komersil_terjual] FLOAT NULL,
    [total_units_recorded] FLOAT NULL,
    [is_duplicate_grain] BIT NULL,
    [duplicate_group_size] BIGINT NULL,
    [data_nature] VARCHAR(8000) NULL,
    [metric_class] VARCHAR(8000) NULL,
    [metric_class_note] VARCHAR(8000) NULL,
    [metric_basis] VARCHAR(8000) NULL,
    [is_stock_snapshot] BIT NULL,
    [note] VARCHAR(8000) NULL,
    [source_table] VARCHAR(8000) NULL,
    [source_file] VARCHAR(8000) NULL,
    [source_dataset] VARCHAR(8000) NULL,
    [retrieved_at_utc] VARCHAR(8000) NULL,
    [decision_status] VARCHAR(8000) NULL
)
WITH (
    LOCATION = 'parquet/gold_supply_project_latest.parquet',
    DATA_SOURCE = ds_projectcloud,
    FILE_FORMAT = ff_parquet
);

-- external table untuk gold_housing_backlog
DROP EXTERNAL TABLE dbo.gold_housing_backlog;
CREATE EXTERNAL TABLE dbo.gold_housing_backlog (
    [backlog_key] VARCHAR(8000) NULL,
    [source_row_key] VARCHAR(8000) NULL,
    [geography_level] VARCHAR(8000) NULL,
    [geography_code] VARCHAR(8000) NULL,
    [geography_name] VARCHAR(8000) NULL,
    [geography_name_source] VARCHAR(8000) NULL,
    [geography_name_occurrence] BIGINT NULL,
    [geography_name_canonical] VARCHAR(8000) NULL,
    [geography_match_status] VARCHAR(8000) NULL,
    [geography_status] VARCHAR(8000) NULL,
    [candidate_codes] VARCHAR(8000) NULL,
    [name_match_method] VARCHAR(8000) NULL,
    [is_official_code] BIT NULL,
    [join_eligible] BIT NULL,
    [backlog_type] VARCHAR(8000) NULL,
    [backlog_type_label] VARCHAR(8000) NULL,
    [observation_year] BIGINT NULL,
    [observation_period_type] VARCHAR(8000) NULL,
    [frequency] VARCHAR(8000) NULL,
    [backlog_pct] FLOAT NULL,
    [backlog_households_thousand] FLOAT NULL,
    [value_pct_status] VARCHAR(8000) NULL,
    [households_thousand_status] VARCHAR(8000) NULL,
    [is_source_value_missing] BIT NULL,
    [unit_pct] VARCHAR(8000) NULL,
    [unit_households] VARCHAR(8000) NULL,
    [indicator_definition] VARCHAR(8000) NULL,
    [coverage_denominator] BIGINT NULL,
    [coverage_note] VARCHAR(8000) NULL,
    [is_national_aggregate] BIT NULL,
    [qc_flag] VARCHAR(8000) NULL,
    [extraction_status] VARCHAR(8000) NULL,
    [source_page] BIGINT NULL,
    [source_line] BIGINT NULL,
    [source_text] VARCHAR(8000) NULL,
    [source_table] VARCHAR(8000) NULL,
    [source_file] VARCHAR(8000) NULL,
    [source_institution] VARCHAR(8000) NULL,
    [source_publication] VARCHAR(8000) NULL,
    [retrieved_at_utc] VARCHAR(8000) NULL,
    [metric_class] VARCHAR(8000) NULL,
    [metric_basis] VARCHAR(8000) NULL,
    [is_stock_snapshot] BIT NULL,
    [decision_status] VARCHAR(8000) NULL
)
WITH (
    LOCATION = 'parquet/gold_housing_backlog.parquet',
    DATA_SOURCE = ds_projectcloud,
    FILE_FORMAT = ff_parquet
);

-- external table untuk gold_housing_condition
DROP EXTERNAL TABLE dbo.gold_housing_condition;
CREATE EXTERNAL TABLE dbo.gold_housing_condition (
    [condition_key] VARCHAR(8000) NULL,
    [source_row_key] VARCHAR(8000) NULL,
    [geography_level] VARCHAR(8000) NULL,
    [geography_code] VARCHAR(8000) NULL,
    [geography_name] VARCHAR(8000) NULL,
    [geography_name_canonical] VARCHAR(8000) NULL,
    [geography_match_status] VARCHAR(8000) NULL,
    [is_official_code] BIT NULL,
    [join_eligible] BIT NULL,
    [name_match_method] VARCHAR(8000) NULL,
    [indicator_code] VARCHAR(8000) NULL,
    [indicator_subcategory] VARCHAR(8000) NULL,
    [indicator_definition] VARCHAR(8000) NULL,
    [settlement_type] VARCHAR(8000) NULL,
    [observation_year] BIGINT NULL,
    [observation_period_type] VARCHAR(8000) NULL,
    [is_outlier_year] BIT NULL,
    [frequency] VARCHAR(8000) NULL,
    [value] FLOAT NULL,
    [unit] VARCHAR(8000) NULL,
    [is_national_aggregate] BIT NULL,
    [source_table] VARCHAR(8000) NULL,
    [source_file] VARCHAR(8000) NULL,
    [source_publication] VARCHAR(8000) NULL,
    [source_institution] VARCHAR(8000) NULL,
    [retrieved_at_utc] VARCHAR(8000) NULL,
    [metric_class] VARCHAR(8000) NULL,
    [metric_basis] VARCHAR(8000) NULL,
    [is_stock_snapshot] BIT NULL,
    [decision_status] VARCHAR(8000) NULL
)
WITH (
    LOCATION = 'parquet/gold_housing_condition.parquet',
    DATA_SOURCE = ds_projectcloud,
    FILE_FORMAT = ff_parquet
);

-- external table untuk gold_socioeconomic
DROP EXTERNAL TABLE dbo.gold_socioeconomic;
CREATE EXTERNAL TABLE dbo.gold_socioeconomic (
    [socioeconomic_key] VARCHAR(8000) NULL,
    [source_row_key] VARCHAR(8000) NULL,
    [geography_level] VARCHAR(8000) NULL,
    [geography_code] VARCHAR(8000) NULL,
    [geography_name] VARCHAR(8000) NULL,
    [geography_name_canonical] VARCHAR(8000) NULL,
    [geography_match_status] VARCHAR(8000) NULL,
    [is_official_code] BIT NULL,
    [join_eligible] BIT NULL,
    [name_match_method] VARCHAR(8000) NULL,
    [entity_type] VARCHAR(8000) NULL,
    [entity_type_source] VARCHAR(8000) NULL,
    [indicator_code] VARCHAR(8000) NULL,
    [indicator_subcategory] VARCHAR(8000) NULL,
    [subcategory_source] VARCHAR(8000) NULL,
    [indicator_definition] VARCHAR(8000) NULL,
    [panel_id] VARCHAR(8000) NULL,
    [observation_year] BIGINT NULL,
    [observation_period_type] VARCHAR(8000) NULL,
    [frequency] VARCHAR(8000) NULL,
    [value] FLOAT NULL,
    [unit] VARCHAR(8000) NULL,
    [is_national_aggregate] BIT NULL,
    [source_geography_key] VARCHAR(8000) NULL,
    [source_table] VARCHAR(8000) NULL,
    [source_file] VARCHAR(8000) NULL,
    [source_publication] VARCHAR(8000) NULL,
    [source_institution] VARCHAR(8000) NULL,
    [retrieved_at_utc] VARCHAR(8000) NULL,
    [metric_class] VARCHAR(8000) NULL,
    [metric_basis] VARCHAR(8000) NULL,
    [is_stock_snapshot] BIT NULL,
    [decision_status] VARCHAR(8000) NULL
)
WITH (
    LOCATION = 'parquet/gold_socioeconomic.parquet',
    DATA_SOURCE = ds_projectcloud,
    FILE_FORMAT = ff_parquet
);
