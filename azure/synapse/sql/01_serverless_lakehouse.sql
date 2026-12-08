-- ============================================================================
-- ProjectCloud (IHMI) - Synapse Serverless SQL Pool (Schema-on-Read)
-- Target: ws-projectcloud-ondemand.sql.azuresynapse.net (Built-in pool)
-- Storage: stgprojectcloud (ADLS Gen2, containers: gold & silver)
-- ============================================================================

IF NOT EXISTS (SELECT 1 FROM sys.databases WHERE name = N'ihmi_gold_db')
BEGIN
    CREATE DATABASE ihmi_gold_db;
END;
GO

USE ihmi_gold_db;
GO

-- 1. Credential & External Data Sources (Managed Identity / AAD Passthrough)
IF NOT EXISTS (SELECT 1 FROM sys.symmetric_keys WHERE name = N'##MS_DatabaseMasterKey##')
BEGIN
    CREATE MASTER KEY ENCRYPTION BY PASSWORD = N'IhmiLakehouse!2026#Key';
END;
GO

IF NOT EXISTS (SELECT 1 FROM sys.database_scoped_credentials WHERE name = N'SynapseManagedIdentity')
BEGIN
    CREATE DATABASE SCOPED CREDENTIAL SynapseManagedIdentity
    WITH IDENTITY = 'Managed Identity';
END;
GO

IF NOT EXISTS (SELECT 1 FROM sys.external_data_sources WHERE name = N'ds_gold_adls')
BEGIN
    CREATE EXTERNAL DATA SOURCE ds_gold_adls
    WITH (
        LOCATION = 'abfss://gold@stgprojectcloud.dfs.core.windows.net',
        CREDENTIAL = SynapseManagedIdentity
    );
END;
GO

IF NOT EXISTS (SELECT 1 FROM sys.external_data_sources WHERE name = N'ds_silver_adls')
BEGIN
    CREATE EXTERNAL DATA SOURCE ds_silver_adls
    WITH (
        LOCATION = 'abfss://silver@stgprojectcloud.dfs.core.windows.net',
        CREDENTIAL = SynapseManagedIdentity
    );
END;
GO

-- 2. External File Formats
IF NOT EXISTS (SELECT 1 FROM sys.external_file_formats WHERE name = N'fmt_parquet')
BEGIN
    CREATE EXTERNAL FILE FORMAT fmt_parquet
    WITH (
        FORMAT_TYPE = PARQUET
    );
END;
GO

IF NOT EXISTS (SELECT 1 FROM sys.external_file_formats WHERE name = N'fmt_delta')
BEGIN
    CREATE EXTERNAL FILE FORMAT fmt_delta
    WITH (
        FORMAT_TYPE = DELTA
    );
END;
GO

-- ============================================================================
-- 3. External Tables (10 Tabel Gold Parquet - Schema-on-Read)
-- ============================================================================

IF OBJECT_ID(N'dbo.ext_dim_geo', N'U') IS NOT NULL DROP EXTERNAL TABLE dbo.ext_dim_geo;
CREATE EXTERNAL TABLE dbo.ext_dim_geo (
    geo_key VARCHAR(256),
    geography_level VARCHAR(128),
    geography_code VARCHAR(64),
    geography_name VARCHAR(512),
    geography_name_norm VARCHAR(512),
    geography_name_key VARCHAR(512),
    parent_geography_code VARCHAR(64),
    parent_geography_name VARCHAR(512),
    province_code VARCHAR(64),
    province_name VARCHAR(512),
    valid_from VARCHAR(64),
    valid_to VARCHAR(64),
    master_vintage VARCHAR(64),
    source VARCHAR(256),
    reference_year BIGINT,
    validation_status VARCHAR(128),
    is_official_code BIT,
    join_eligible BIT,
    is_unmapped_renamed BIT,
    key_basis VARCHAR(256),
    decision_status VARCHAR(128)
)
WITH (
    LOCATION = 'parquet/dim_geo.parquet',
    DATA_SOURCE = ds_gold_adls,
    FILE_FORMAT = fmt_parquet
);
GO

IF OBJECT_ID(N'dbo.ext_dim_period', N'U') IS NOT NULL DROP EXTERNAL TABLE dbo.ext_dim_period;
CREATE EXTERNAL TABLE dbo.ext_dim_period (
    period_key_id VARCHAR(256),
    period_type VARCHAR(64),
    period_key VARCHAR(64),
    [year] BIGINT,
    [quarter] BIGINT,
    quarter_label VARCHAR(64),
    [month] BIGINT,
    period_label VARCHAR(128),
    period_index BIGINT,
    is_period_end BIT,
    source_institution VARCHAR(256),
    decision_status VARCHAR(128)
)
WITH (
    LOCATION = 'parquet/dim_period.parquet',
    DATA_SOURCE = ds_gold_adls,
    FILE_FORMAT = fmt_parquet
);
GO

IF OBJECT_ID(N'dbo.ext_dim_wilayah_successor', N'U') IS NOT NULL DROP EXTERNAL TABLE dbo.ext_dim_wilayah_successor;
CREATE EXTERNAL TABLE dbo.ext_dim_wilayah_successor (
    successor_key VARCHAR(256),
    nama_baru VARCHAR(512),
    nama_lama VARCHAR(512),
    kode_lama VARCHAR(64),
    nama_lama_canonical VARCHAR(512),
    provinsi_kode_lama VARCHAR(64),
    bukti_sumber VARCHAR(1024),
    cakupan_tidak_terdefinisi BIT,
    status_terpetakan VARCHAR(128),
    master_vintage VARCHAR(64),
    jenis_perubahan VARCHAR(128),
    confidence VARCHAR(64),
    join_eligible BIT,
    dampak_join VARCHAR(512),
    source VARCHAR(256),
    decision_status VARCHAR(128)
)
WITH (
    LOCATION = 'parquet/dim_wilayah_successor.parquet',
    DATA_SOURCE = ds_gold_adls,
    FILE_FORMAT = fmt_parquet
);
GO

IF OBJECT_ID(N'dbo.ext_gold_geography_exceptions', N'U') IS NOT NULL DROP EXTERNAL TABLE dbo.ext_gold_geography_exceptions;
CREATE EXTERNAL TABLE dbo.ext_gold_geography_exceptions (
    source_table VARCHAR(256),
    source_row_key VARCHAR(512),
    source_file VARCHAR(512),
    exception_type VARCHAR(256),
    exception_reason VARCHAR(1024),
    raw_region_name VARCHAR(512),
    raw_geography_code VARCHAR(64),
    source_vintage VARCHAR(64),
    affected_row_count BIGINT,
    exception_detected_at_utc VARCHAR(64)
)
WITH (
    LOCATION = 'parquet/gold_geography_exceptions.parquet',
    DATA_SOURCE = ds_gold_adls,
    FILE_FORMAT = fmt_parquet
);
GO

IF OBJECT_ID(N'dbo.ext_gold_housing_backlog', N'U') IS NOT NULL DROP EXTERNAL TABLE dbo.ext_gold_housing_backlog;
CREATE EXTERNAL TABLE dbo.ext_gold_housing_backlog (
    backlog_key VARCHAR(256),
    source_row_key VARCHAR(512),
    geography_level VARCHAR(128),
    geography_code VARCHAR(64),
    geography_name VARCHAR(512),
    geography_name_source VARCHAR(512),
    geography_name_occurrence BIGINT,
    geography_name_canonical VARCHAR(512),
    geography_match_status VARCHAR(128),
    geography_status VARCHAR(128),
    candidate_codes VARCHAR(512),
    name_match_method VARCHAR(128),
    is_official_code BIT,
    join_eligible BIT,
    backlog_type VARCHAR(128),
    backlog_type_label VARCHAR(256),
    observation_year BIGINT,
    observation_period_type VARCHAR(64),
    frequency VARCHAR(64),
    backlog_pct FLOAT,
    backlog_households_thousand FLOAT,
    value_pct_status VARCHAR(128),
    households_thousand_status VARCHAR(128),
    is_source_value_missing BIT,
    unit_pct VARCHAR(64),
    unit_households VARCHAR(64),
    indicator_definition VARCHAR(1024),
    coverage_denominator BIGINT,
    coverage_note VARCHAR(1024),
    is_national_aggregate BIT,
    qc_flag VARCHAR(128),
    extraction_status VARCHAR(128),
    source_page BIGINT,
    source_line BIGINT,
    source_text VARCHAR(2048),
    source_table VARCHAR(256),
    source_file VARCHAR(512),
    source_institution VARCHAR(256),
    source_publication VARCHAR(512),
    retrieved_at_utc VARCHAR(64),
    metric_class VARCHAR(128),
    metric_basis VARCHAR(128),
    is_stock_snapshot BIT,
    decision_status VARCHAR(128)
)
WITH (
    LOCATION = 'parquet/gold_housing_backlog.parquet',
    DATA_SOURCE = ds_gold_adls,
    FILE_FORMAT = fmt_parquet
);
GO

IF OBJECT_ID(N'dbo.ext_gold_housing_condition', N'U') IS NOT NULL DROP EXTERNAL TABLE dbo.ext_gold_housing_condition;
CREATE EXTERNAL TABLE dbo.ext_gold_housing_condition (
    condition_key VARCHAR(256),
    source_row_key VARCHAR(512),
    geography_level VARCHAR(128),
    geography_code VARCHAR(64),
    geography_name VARCHAR(512),
    geography_name_canonical VARCHAR(512),
    geography_match_status VARCHAR(128),
    is_official_code BIT,
    join_eligible BIT,
    name_match_method VARCHAR(128),
    indicator_code VARCHAR(128),
    indicator_subcategory VARCHAR(256),
    indicator_definition VARCHAR(1024),
    settlement_type VARCHAR(128),
    observation_year BIGINT,
    observation_period_type VARCHAR(64),
    is_outlier_year BIT,
    frequency VARCHAR(64),
    [value] FLOAT,
    unit VARCHAR(64),
    is_national_aggregate BIT,
    source_table VARCHAR(256),
    source_file VARCHAR(512),
    source_publication VARCHAR(512),
    source_institution VARCHAR(256),
    retrieved_at_utc VARCHAR(64),
    metric_class VARCHAR(128),
    metric_basis VARCHAR(128),
    is_stock_snapshot BIT,
    decision_status VARCHAR(128)
)
WITH (
    LOCATION = 'parquet/gold_housing_condition.parquet',
    DATA_SOURCE = ds_gold_adls,
    FILE_FORMAT = fmt_parquet
);
GO

IF OBJECT_ID(N'dbo.ext_gold_price_growth', N'U') IS NOT NULL DROP EXTERNAL TABLE dbo.ext_gold_price_growth;
CREATE EXTERNAL TABLE dbo.ext_gold_price_growth (
    price_growth_key VARCHAR(256),
    source_row_key VARCHAR(512),
    area VARCHAR(256),
    area_label_variant VARCHAR(256),
    area_label_source VARCHAR(256),
    series_type VARCHAR(128),
    geography_level VARCHAR(128),
    geography_code VARCHAR(64),
    geography_name VARCHAR(512),
    geography_match_status VARCHAR(128),
    is_official_code BIT,
    join_eligible BIT,
    building_type VARCHAR(128),
    building_type_label VARCHAR(256),
    period VARCHAR(64),
    [year] BIGINT,
    [quarter] BIGINT,
    vintage VARCHAR(64),
    growth_type VARCHAR(64),
    growth_value_pct FLOAT,
    base_year BIGINT,
    index_constructor VARCHAR(256),
    anomaly_flag VARCHAR(128),
    anomaly_detail VARCHAR(1024),
    anomaly_severity VARCHAR(64),
    is_forecasting_eligible BIT,
    is_excluded_aggregate_fragment BIT,
    qoq_available BIT,
    growth_recomputed_pct FLOAT,
    delta_pp FLOAT,
    qc_flag VARCHAR(128),
    qc_note VARCHAR(1024),
    source_table VARCHAR(256),
    source_file VARCHAR(512),
    source_institution VARCHAR(256),
    source_dataset VARCHAR(256),
    retrieved_at_utc VARCHAR(64),
    retrieved_at_utc_source VARCHAR(64),
    metric_class VARCHAR(128),
    metric_basis VARCHAR(128),
    is_stock_snapshot BIT,
    decision_status VARCHAR(128)
)
WITH (
    LOCATION = 'parquet/gold_price_growth.parquet',
    DATA_SOURCE = ds_gold_adls,
    FILE_FORMAT = fmt_parquet
);
GO

IF OBJECT_ID(N'dbo.ext_gold_price_index', N'U') IS NOT NULL DROP EXTERNAL TABLE dbo.ext_gold_price_index;
CREATE EXTERNAL TABLE dbo.ext_gold_price_index (
    price_index_key VARCHAR(256),
    source_row_key VARCHAR(512),
    area VARCHAR(256),
    area_label_variant VARCHAR(256),
    area_label_source VARCHAR(256),
    series_type VARCHAR(128),
    geography_level VARCHAR(128),
    geography_code VARCHAR(64),
    geography_name VARCHAR(512),
    geography_match_status VARCHAR(128),
    is_official_code BIT,
    join_eligible BIT,
    building_type VARCHAR(128),
    building_type_label VARCHAR(256),
    period VARCHAR(64),
    [year] BIGINT,
    [quarter] BIGINT,
    vintage VARCHAR(64),
    index_value FLOAT,
    base_year BIGINT,
    index_type VARCHAR(128),
    market_segment VARCHAR(128),
    index_constructor VARCHAR(256),
    qc_flag VARCHAR(128),
    qc_note VARCHAR(1024),
    source_table VARCHAR(256),
    source_file VARCHAR(512),
    source_institution VARCHAR(256),
    source_dataset VARCHAR(256),
    retrieved_at_utc VARCHAR(64),
    metric_class VARCHAR(128),
    metric_basis VARCHAR(128),
    is_stock_snapshot BIT,
    decision_status VARCHAR(128)
)
WITH (
    LOCATION = 'parquet/gold_price_index.parquet',
    DATA_SOURCE = ds_gold_adls,
    FILE_FORMAT = fmt_parquet
);
GO

IF OBJECT_ID(N'dbo.ext_gold_socioeconomic', N'U') IS NOT NULL DROP EXTERNAL TABLE dbo.ext_gold_socioeconomic;
CREATE EXTERNAL TABLE dbo.ext_gold_socioeconomic (
    socioeconomic_key VARCHAR(256),
    source_row_key VARCHAR(512),
    geography_level VARCHAR(128),
    geography_code VARCHAR(64),
    geography_name VARCHAR(512),
    geography_name_canonical VARCHAR(512),
    geography_match_status VARCHAR(128),
    is_official_code BIT,
    join_eligible BIT,
    name_match_method VARCHAR(128),
    entity_type VARCHAR(128),
    entity_type_source VARCHAR(128),
    indicator_code VARCHAR(128),
    indicator_subcategory VARCHAR(256),
    subcategory_source VARCHAR(256),
    indicator_definition VARCHAR(1024),
    panel_id VARCHAR(128),
    observation_year BIGINT,
    observation_period_type VARCHAR(64),
    frequency VARCHAR(64),
    [value] FLOAT,
    unit VARCHAR(64),
    is_national_aggregate BIT,
    source_geography_key VARCHAR(256),
    source_table VARCHAR(256),
    source_file VARCHAR(512),
    source_publication VARCHAR(512),
    source_institution VARCHAR(256),
    retrieved_at_utc VARCHAR(64),
    metric_class VARCHAR(128),
    metric_basis VARCHAR(128),
    is_stock_snapshot BIT,
    decision_status VARCHAR(128)
)
WITH (
    LOCATION = 'parquet/gold_socioeconomic.parquet',
    DATA_SOURCE = ds_gold_adls,
    FILE_FORMAT = fmt_parquet
);
GO

IF OBJECT_ID(N'dbo.ext_gold_supply_project_latest', N'U') IS NOT NULL DROP EXTERNAL TABLE dbo.ext_gold_supply_project_latest;
CREATE EXTERNAL TABLE dbo.ext_gold_supply_project_latest (
    supply_project_latest_key VARCHAR(256),
    source_row_key VARCHAR(512),
    state_source_row_id VARCHAR(256),
    perumahan VARCHAR(512),
    pengembang VARCHAR(512),
    asosiasi VARCHAR(256),
    provinsi VARCHAR(256),
    province_code VARCHAR(64),
    kabupaten VARCHAR(256),
    regency_code VARCHAR(64),
    regency_code_source VARCHAR(128),
    kecamatan VARCHAR(256),
    geography_mapping_status VARCHAR(128),
    is_official_code BIT,
    join_eligible BIT,
    tipe_rumah VARCHAR(128),
    state_as_of VARCHAR(64),
    state_as_of_month VARCHAR(64),
    state_year BIGINT,
    age_months BIGINT,
    is_stale BIT,
    subsidi_kavling FLOAT,
    subsidi_pembangunan FLOAT,
    subsidi_dibooking FLOAT,
    subsidi_ready FLOAT,
    subsidi_terjual FLOAT,
    komersil FLOAT,
    komersil_pembangunan FLOAT,
    komersil_dibooking FLOAT,
    komersil_tersedia FLOAT,
    komersil_terjual FLOAT,
    total_units_recorded FLOAT,
    is_duplicate_grain BIT,
    duplicate_group_size BIGINT,
    data_nature VARCHAR(128),
    metric_class VARCHAR(128),
    metric_class_note VARCHAR(512),
    metric_basis VARCHAR(128),
    is_stock_snapshot BIT,
    note VARCHAR(1024),
    source_table VARCHAR(256),
    source_file VARCHAR(512),
    source_dataset VARCHAR(256),
    retrieved_at_utc VARCHAR(64),
    decision_status VARCHAR(128)
)
WITH (
    LOCATION = 'parquet/gold_supply_project_latest.parquet',
    DATA_SOURCE = ds_gold_adls,
    FILE_FORMAT = fmt_parquet
);
GO

-- ============================================================================
-- 4. Schema-on-Read Views (OPENROWSET untuk Delta Lake di container silver)
-- ============================================================================

CREATE OR ALTER VIEW dbo.vw_silver_bi_shpr_index_delta
AS
SELECT *
FROM OPENROWSET(
    BULK 'bank_indonesia/fact_price_index',
    DATA_SOURCE = 'ds_silver_adls',
    FORMAT = 'DELTA'
) AS rows;
GO

CREATE OR ALTER VIEW dbo.vw_silver_bi_shpr_growth_delta
AS
SELECT *
FROM OPENROWSET(
    BULK 'bank_indonesia/fact_price_growth',
    DATA_SOURCE = 'ds_silver_adls',
    FORMAT = 'DELTA'
) AS rows;
GO

CREATE OR ALTER VIEW dbo.vw_silver_bps_backlog_delta
AS
SELECT *
FROM OPENROWSET(
    BULK 'bps/fact_housing_backlog',
    DATA_SOURCE = 'ds_silver_adls',
    FORMAT = 'DELTA'
) AS rows;
GO

CREATE OR ALTER VIEW dbo.vw_silver_tapera_supply_delta
AS
SELECT *
FROM OPENROWSET(
    BULK 'bp_tapera/fact_supply_project_latest',
    DATA_SOURCE = 'ds_silver_adls',
    FORMAT = 'DELTA'
) AS rows;
GO

-- ============================================================================
-- 5. Query Verifikasi & Analitik (untuk Power BI / Synapse Studio)
-- ============================================================================

-- Verifikasi jumlah baris 10 External Tables Gold
SELECT 'dim_geo' AS table_name, COUNT(*) AS row_count FROM dbo.ext_dim_geo
UNION ALL SELECT 'dim_period', COUNT(*) FROM dbo.ext_dim_period
UNION ALL SELECT 'dim_wilayah_successor', COUNT(*) FROM dbo.ext_dim_wilayah_successor
UNION ALL SELECT 'gold_geography_exceptions', COUNT(*) FROM dbo.ext_gold_geography_exceptions
UNION ALL SELECT 'gold_housing_backlog', COUNT(*) FROM dbo.ext_gold_housing_backlog
UNION ALL SELECT 'gold_housing_condition', COUNT(*) FROM dbo.ext_gold_housing_condition
UNION ALL SELECT 'gold_price_growth', COUNT(*) FROM dbo.ext_gold_price_growth
UNION ALL SELECT 'gold_price_index', COUNT(*) FROM dbo.ext_gold_price_index
UNION ALL SELECT 'gold_socioeconomic', COUNT(*) FROM dbo.ext_gold_socioeconomic
UNION ALL SELECT 'gold_supply_project_latest', COUNT(*) FROM dbo.ext_gold_supply_project_latest;
GO

-- Contoh join analitik (Schema-on-Read): IHPR per Kota & Tipe Bangunan
SELECT TOP 20
    g.geography_name,
    g.province_name,
    p.period_label,
    pi.building_type_label,
    pi.index_value,
    pi.vintage
FROM dbo.ext_gold_price_index AS pi
INNER JOIN dbo.ext_dim_geo AS g
    ON pi.geography_code = g.geography_code
INNER JOIN dbo.ext_dim_period AS p
    ON pi.period = p.period_key
WHERE pi.join_eligible = 1
  AND g.join_eligible = 1
ORDER BY p.period_index DESC, pi.index_value DESC;
GO
