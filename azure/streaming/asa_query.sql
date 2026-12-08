-- ============================================================================
-- Azure Stream Analytics Query (asa-ihmi-stream)
-- Semantik: Event-Time (TIMESTAMP BY event_time) + TumblingWindow(1 menit)
-- Input : eh-housing-events (Azure Event Hubs)
-- Output: adls-bronze-stream (ADLS Gen2 stgprojectcloud/bronze/stream_agg/)
-- ============================================================================

-- 1. Agregasi near real-time berbasis EVENT-TIME (bukan processing-time)
--    Late-arrival events ditangani oleh watermark / Out-of-order policy ASA.
SELECT
    System.Timestamp() AS window_end_event_time,
    province_code,
    province_name,
    building_type,
    COUNT(*) AS event_count,
    AVG(CAST(price_index_est AS float)) AS avg_price_index,
    SUM(CAST(units_sold AS bigint)) AS total_units_sold,
    MIN(CAST(event_time AS nvarchar(max))) AS earliest_event_time,
    MAX(CAST(event_time AS nvarchar(max))) AS latest_event_time
INTO
    [adls-bronze-stream]
FROM
    [eh-housing-events] TIMESTAMP BY event_time
GROUP BY
    province_code,
    province_name,
    building_type,
    TumblingWindow(minute, 1);
