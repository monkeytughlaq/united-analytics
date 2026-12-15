-- ============================================================================
-- 03_route_performance.sql  —  Origin→destination route performance
-- Demonstrates: derived ROUTE key, volume thresholds, NTILE/ranking windows,
-- UA-specific worst-route analysis.
-- ============================================================================

-- name: worst_routes_overall
-- Routes with the highest average arrival delay (>= 150 flights for stability).
SELECT
    ROUTE,
    COUNT(*)                                                        AS flights,
    ROUND(AVG(ARR_DELAY), 2)                                        AS avg_arr_delay,
    ROUND(100.0 * COUNT(*) FILTER (WHERE ARR_DEL15 = 1)
          / NULLIF(COUNT(*) FILTER (WHERE ARR_DEL15 IS NOT NULL), 0), 2) AS delay_rate,
    ROUND(100.0 * COUNT(*) FILTER (WHERE CANCELLED = 1) / COUNT(*), 2)   AS cancel_rate
FROM flights
GROUP BY ROUTE
HAVING COUNT(*) >= 150
ORDER BY avg_arr_delay DESC
LIMIT 20;


-- name: high_volume_poor_routes
-- Busiest routes split into delay quartiles — which heavy routes run worst.
WITH r AS (
    SELECT
        ROUTE,
        COUNT(*)                                                    AS flights,
        ROUND(AVG(ARR_DELAY), 2)                                    AS avg_arr_delay,
        ROUND(100.0 * COUNT(*) FILTER (WHERE ARR_DEL15 = 1)
              / NULLIF(COUNT(*) FILTER (WHERE ARR_DEL15 IS NOT NULL), 0), 2) AS delay_rate
    FROM flights
    GROUP BY ROUTE
    HAVING COUNT(*) >= 300
)
SELECT
    ROUTE, flights, avg_arr_delay, delay_rate,
    NTILE(4) OVER (ORDER BY delay_rate) AS delay_quartile   -- 4 = worst quartile
FROM r
ORDER BY flights DESC
LIMIT 20;


-- name: united_worst_routes
-- United's own worst-performing routes by average arrival delay (>= 80 UA flights).
SELECT
    ROUTE,
    COUNT(*)                                                        AS ua_flights,
    ROUND(AVG(ARR_DELAY), 2)                                        AS avg_arr_delay,
    ROUND(100.0 * COUNT(*) FILTER (WHERE ARR_DEL15 = 1)
          / NULLIF(COUNT(*) FILTER (WHERE ARR_DEL15 IS NOT NULL), 0), 2) AS delay_rate,
    SUM(ARR_DELAY_NEW)                                              AS total_delay_min
FROM flights
WHERE OP_UNIQUE_CARRIER = 'UA'
GROUP BY ROUTE
HAVING COUNT(*) >= 80
ORDER BY avg_arr_delay DESC
LIMIT 15;
