-- ============================================================================
-- 02_airport_performance.sql  —  Origin & destination airport performance
-- Demonstrates: minimum-volume thresholds (HAVING), ranking windows, joins to
-- the airport dimension, UA-specific filtering.
-- ============================================================================

-- name: origin_departure_performance
-- Worst origin airports by departure-delay rate (>= 1,000 departures).
WITH o AS (
    SELECT
        ORIGIN                                                        AS airport,
        COUNT(*)                                                      AS departures,
        ROUND(AVG(DEP_DELAY), 2)                                      AS avg_dep_delay,
        ROUND(100.0 * COUNT(*) FILTER (WHERE DEP_DEL15 = 1)
              / NULLIF(COUNT(*) FILTER (WHERE DEP_DEL15 IS NOT NULL), 0), 2) AS dep_delay_rate,
        ROUND(100.0 * COUNT(*) FILTER (WHERE CANCELLED = 1) / COUNT(*), 2)   AS cancel_rate
    FROM flights
    GROUP BY ORIGIN
    HAVING COUNT(*) >= 1000
)
SELECT
    o.airport, a.CITY_NAME, a.IS_UA_HUB,
    o.departures, o.avg_dep_delay, o.dep_delay_rate, o.cancel_rate,
    RANK() OVER (ORDER BY o.dep_delay_rate DESC)                      AS worst_rank
FROM o LEFT JOIN dim_airport a ON a.AIRPORT = o.airport
ORDER BY o.dep_delay_rate DESC
LIMIT 15;


-- name: destination_arrival_performance
-- Worst destination airports by arrival-delay rate (>= 1,000 arrivals).
WITH d AS (
    SELECT
        DEST                                                         AS airport,
        COUNT(*)                                                     AS arrivals,
        ROUND(AVG(ARR_DELAY), 2)                                     AS avg_arr_delay,
        ROUND(100.0 * COUNT(*) FILTER (WHERE ARR_DEL15 = 1)
              / NULLIF(COUNT(*) FILTER (WHERE ARR_DEL15 IS NOT NULL), 0), 2) AS arr_delay_rate
    FROM flights
    GROUP BY DEST
    HAVING COUNT(*) >= 1000
)
SELECT
    d.airport, a.CITY_NAME, d.arrivals, d.avg_arr_delay, d.arr_delay_rate,
    RANK() OVER (ORDER BY d.arr_delay_rate DESC)                     AS worst_rank
FROM d LEFT JOIN dim_airport a ON a.AIRPORT = d.airport
ORDER BY d.arr_delay_rate DESC
LIMIT 15;


-- name: united_airport_bottlenecks
-- Origin airports contributing most to United's own delays (>= 200 UA departures).
SELECT
    ORIGIN                                                           AS airport,
    COUNT(*)                                                         AS ua_departures,
    ROUND(AVG(DEP_DELAY), 2)                                         AS avg_dep_delay,
    ROUND(100.0 * COUNT(*) FILTER (WHERE DEP_DEL15 = 1)
          / NULLIF(COUNT(*) FILTER (WHERE DEP_DEL15 IS NOT NULL), 0), 2) AS dep_delay_rate,
    SUM(DEP_DELAY_NEW)                                               AS total_dep_delay_min
FROM flights
WHERE OP_UNIQUE_CARRIER = 'UA'
GROUP BY ORIGIN
HAVING COUNT(*) >= 200
ORDER BY total_dep_delay_min DESC
LIMIT 12;


-- name: airport_month_variation
-- How the busiest airports' arrival-delay rate shifts month to month.
WITH ranked AS (
    SELECT ORIGIN, COUNT(*) AS vol
    FROM flights GROUP BY ORIGIN ORDER BY vol DESC LIMIT 10
)
SELECT
    f.ORIGIN                                                         AS airport,
    f.MONTH_NAME                                                     AS month_name,
    f.MONTH                                                          AS month_no,
    ROUND(100.0 * COUNT(*) FILTER (WHERE f.ARR_DEL15 = 1)
          / NULLIF(COUNT(*) FILTER (WHERE f.ARR_DEL15 IS NOT NULL), 0), 2) AS arr_delay_rate
FROM flights f
JOIN ranked r ON r.ORIGIN = f.ORIGIN
GROUP BY airport, month_name, month_no
ORDER BY airport, month_no;
