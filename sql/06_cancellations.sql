-- ============================================================================
-- 06_cancellations.sql  —  Cancellation & diversion analysis
-- Demonstrates: cancellation-code decoding, rate calculations, monthly trends,
-- diversion analysis, reliability beyond arrival punctuality.
-- ============================================================================

-- name: cancellation_by_airline
-- Cancellation and diversion rates per carrier.
SELECT
    OP_UNIQUE_CARRIER                                              AS carrier,
    COUNT(*)                                                      AS total_scheduled,
    COUNT(*) FILTER (WHERE CANCELLED = 1)                         AS cancelled,
    COUNT(*) FILTER (WHERE DIVERTED = 1)                          AS diverted,
    ROUND(100.0 * COUNT(*) FILTER (WHERE CANCELLED = 1) / COUNT(*), 2)  AS cancel_rate,
    ROUND(100.0 * COUNT(*) FILTER (WHERE DIVERTED = 1) / COUNT(*), 3)   AS divert_rate
FROM flights
GROUP BY carrier
ORDER BY cancel_rate DESC;


-- name: cancellation_reasons
-- Cancellations by decoded reason code.
SELECT
    CASE CANCELLATION_CODE
        WHEN 'A' THEN 'A — Carrier'
        WHEN 'B' THEN 'B — Weather'
        WHEN 'C' THEN 'C — National Air System'
        WHEN 'D' THEN 'D — Security'
        ELSE 'Unknown'
    END                                                           AS cancellation_reason,
    COUNT(*)                                                      AS cancellations,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)            AS pct_of_cancellations
FROM flights
WHERE CANCELLED = 1
GROUP BY cancellation_reason
ORDER BY cancellations DESC;


-- name: cancellation_by_airport
-- Highest-cancellation airports (>= 1,000 departures).
SELECT
    ORIGIN                                                        AS airport,
    COUNT(*)                                                      AS departures,
    COUNT(*) FILTER (WHERE CANCELLED = 1)                         AS cancelled,
    ROUND(100.0 * COUNT(*) FILTER (WHERE CANCELLED = 1) / COUNT(*), 2) AS cancel_rate
FROM flights
GROUP BY airport
HAVING COUNT(*) >= 1000
ORDER BY cancel_rate DESC
LIMIT 15;


-- name: monthly_cancellation_trend
-- Cancellation rate and dominant reason by month.
SELECT
    MONTH_NAME                                                   AS month_name,
    MONTH                                                        AS month_no,
    COUNT(*)                                                     AS total_scheduled,
    COUNT(*) FILTER (WHERE CANCELLED = 1)                        AS cancelled,
    ROUND(100.0 * COUNT(*) FILTER (WHERE CANCELLED = 1) / COUNT(*), 2) AS cancel_rate,
    ROUND(100.0 * COUNT(*) FILTER (WHERE CANCELLED = 1 AND CANCELLATION_CODE = 'B')
          / NULLIF(COUNT(*) FILTER (WHERE CANCELLED = 1), 0), 2) AS pct_weather_cancels
FROM flights
GROUP BY month_name, month_no
ORDER BY month_no;


-- name: united_cancellation_diversion
-- United's cancellation & diversion profile by month.
SELECT
    MONTH_NAME                                                   AS month_name,
    MONTH                                                        AS month_no,
    COUNT(*)                                                     AS ua_scheduled,
    ROUND(100.0 * COUNT(*) FILTER (WHERE CANCELLED = 1) / COUNT(*), 2) AS ua_cancel_rate,
    ROUND(100.0 * COUNT(*) FILTER (WHERE DIVERTED = 1) / COUNT(*), 3)  AS ua_divert_rate
FROM flights
WHERE OP_UNIQUE_CARRIER = 'UA'
GROUP BY month_name, month_no
ORDER BY month_no;
