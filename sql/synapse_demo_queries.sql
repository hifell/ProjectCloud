-- Demo query Synapse SQL (serverless) di atas external table Gold.
-- Dijalankan lewat: python3 scripts/synapse_sql_query.py --db ihmi_gold_db --file sql/synapse_demo_queries.sql
-- Semua angka di sini harus cocok dengan hasil Spark lokal (lihat
-- data/audit/gold_validation_summary.json).

-- 1) jumlah baris per tabel Gold - smoke test semua external table
SELECT 'gold_price_index' AS tabel, COUNT(*) AS baris FROM dbo.ext_gold_price_index
UNION ALL SELECT 'gold_price_growth', COUNT(*) FROM dbo.ext_gold_price_growth
UNION ALL SELECT 'dim_period', COUNT(*) FROM dbo.ext_dim_period
UNION ALL SELECT 'dim_geo', COUNT(*) FROM dbo.ext_dim_geo
UNION ALL SELECT 'gold_supply_project_latest', COUNT(*) FROM dbo.ext_gold_supply_project_latest
UNION ALL SELECT 'gold_housing_backlog', COUNT(*) FROM dbo.ext_gold_housing_backlog
UNION ALL SELECT 'gold_housing_condition', COUNT(*) FROM dbo.ext_gold_housing_condition
UNION ALL SELECT 'gold_socioeconomic', COUNT(*) FROM dbo.ext_gold_socioeconomic;

-- 2) rentang periode indeks harga - cek dataset terisi
SELECT COUNT(*) AS n_baris,
       COUNT(DISTINCT area) AS n_area,
       MIN(period) AS periode_awal,
       MAX(period) AS periode_akhir
FROM dbo.ext_gold_price_index;

-- 3) join indeks harga dengan dimensi periode
SELECT pi.period,
       pi.quarter,
       COUNT(*) AS n_baris,
       ROUND(AVG(pi.index_value), 2) AS rata2_index
FROM dbo.ext_gold_price_index pi
JOIN dbo.ext_dim_period p ON pi.period = p.period_key
WHERE pi.building_type = 'TOTAL'
GROUP BY pi.period, pi.quarter
ORDER BY pi.quarter DESC, pi.period DESC;

-- 4) sebaran backlogHousing per tahun - cek tabel backlog
SELECT observation_year,
       COUNT(*) AS n_baris,
       ROUND(AVG(backlog_pct), 2) AS rata2_backlog_pct
FROM dbo.ext_gold_housing_backlog
WHERE backlog_pct IS NOT NULL
  AND geography_level = 'province'
GROUP BY observation_year
ORDER BY observation_year;

-- 5) join supply Tapera dengan dimensi wilayah
SELECT TOP 10 g.province_code,
       g.geography_name,
       COUNT(*) AS n_proyek,
       ROUND(SUM(s.total_units_recorded), 0) AS total_unit
FROM dbo.ext_gold_supply_project_latest s
JOIN dbo.ext_dim_geo g
  ON s.province_code = g.geography_code
 AND g.geography_level = 'province'
WHERE s.geography_mapping_status = 'matched'
GROUP BY g.province_code, g.geography_name
ORDER BY total_unit DESC;

-- 6) ringkasan kondisi properti
-- `gold_housing_condition` tidak punya kolom backlog_pct - kolom itu ada di
-- `gold_housing_backlog`. Di sini yang dipakai kolom `value` + `unit`.
SELECT TOP 10 indicator_code,
       settlement_type,
       COUNT(*) AS n_baris,
       ROUND(AVG(value), 2) AS rata2_nilai,
       MAX(unit) AS satuan
FROM dbo.ext_gold_housing_condition
WHERE value IS NOT NULL
GROUP BY indicator_code, settlement_type
ORDER BY n_baris DESC;
