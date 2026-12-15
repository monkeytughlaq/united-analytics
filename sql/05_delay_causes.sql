-- ============================================================================
-- 05_delay_causes.sql  —  Delay root-cause analysis
-- Demonstrates: UNPIVOT-style aggregation, window SUM() OVER () for percentage
-- contribution, cause mix by carrier and by month.
-- Cause columns are populated only when ARR_DEL15 = 1 (BTS methodology).
-- ============================================================================

-- name: delay_cause_totals
-- Total minutes and percentage contribution by delay cause (all carriers).
WITH totals AS (
    SELECT 'Carrier'       AS cause, SUM(CARRIER_DELAY)       AS minutes FROM flights
    UNION ALL
    SELECT 'Late aircraft',          SUM(LATE_AIRCRAFT_DELAY)         FROM flights
    UNION ALL
    SELECT 'NAS',                     SUM(NAS_DELAY)                  FROM flights
    UNION ALL
    SELECT 'Weather',                 SUM(WEATHER_DELAY)              FROM flights
    UNION ALL
    SELECT 'Security',                SUM(SECURITY_DELAY)             FROM flights
)
SELECT
    cause,
    minutes,
    ROUND(100.0 * minutes / SUM(minutes) OVER (), 2)                AS pct_of_total
FROM totals
ORDER BY minutes DESC;


-- name: delay_cause_by_airline
-- Share of each carrier's delay minutes by cause (row-normalised).
WITH c AS (
    SELECT
        OP_UNIQUE_CARRIER                                           AS carrier,
        SUM(CARRIER_DELAY)                                          AS carrier_min,
        SUM(LATE_AIRCRAFT_DELAY)                                    AS late_aircraft_min,
        SUM(NAS_DELAY)                                              AS nas_min,
        SUM(WEATHER_DELAY)                                          AS weather_min,
        SUM(SECURITY_DELAY)                                         AS security_min
    FROM flights
    GROUP BY OP_UNIQUE_CARRIER
)
SELECT
    carrier,
    ROUND(100.0 * carrier_min       / NULLIF(carrier_min+late_aircraft_min+nas_min+weather_min+security_min,0), 1) AS pct_carrier,
    ROUND(100.0 * late_aircraft_min / NULLIF(carrier_min+late_aircraft_min+nas_min+weather_min+security_min,0), 1) AS pct_late_aircraft,
    ROUND(100.0 * nas_min           / NULLIF(carrier_min+late_aircraft_min+nas_min+weather_min+security_min,0), 1) AS pct_nas,
    ROUND(100.0 * weather_min       / NULLIF(carrier_min+late_aircraft_min+nas_min+weather_min+security_min,0), 1) AS pct_weather,
    ROUND(100.0 * security_min      / NULLIF(carrier_min+late_aircraft_min+nas_min+weather_min+security_min,0), 1) AS pct_security
FROM c
ORDER BY carrier;


-- name: united_delay_cause_distribution
-- United's delay-minute distribution by cause.
WITH u AS (
    SELECT
        SUM(CARRIER_DELAY)        AS carrier_min,
        SUM(LATE_AIRCRAFT_DELAY)  AS late_aircraft_min,
        SUM(NAS_DELAY)            AS nas_min,
        SUM(WEATHER_DELAY)        AS weather_min,
        SUM(SECURITY_DELAY)       AS security_min
    FROM flights WHERE OP_UNIQUE_CARRIER = 'UA'
)
SELECT cause, minutes,
       ROUND(100.0 * minutes / SUM(minutes) OVER (), 2) AS pct
FROM (
    SELECT 'Carrier' AS cause, carrier_min AS minutes FROM u
    UNION ALL SELECT 'Late aircraft', late_aircraft_min FROM u
    UNION ALL SELECT 'NAS',           nas_min           FROM u
    UNION ALL SELECT 'Weather',       weather_min       FROM u
    UNION ALL SELECT 'Security',      security_min      FROM u
)
ORDER BY minutes DESC;


-- name: delay_cause_by_month
-- Monthly cause mix — watch weather's share move with winter.
SELECT
    MONTH_NAME                                                     AS month_name,
    MONTH                                                          AS month_no,
    SUM(CARRIER_DELAY)                                             AS carrier_min,
    SUM(LATE_AIRCRAFT_DELAY)                                       AS late_aircraft_min,
    SUM(NAS_DELAY)                                                 AS nas_min,
    SUM(WEATHER_DELAY)                                             AS weather_min,
    ROUND(100.0 * SUM(WEATHER_DELAY)
          / NULLIF(SUM(CARRIER_DELAY)+SUM(LATE_AIRCRAFT_DELAY)+SUM(NAS_DELAY)
                   +SUM(WEATHER_DELAY)+SUM(SECURITY_DELAY),0), 2)  AS weather_pct_of_total
FROM flights
GROUP BY month_name, month_no
ORDER BY month_no;
