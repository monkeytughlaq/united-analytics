-- ============================================================================
-- 04_time_analysis.sql  —  Temporal delay patterns
-- Demonstrates: engineered time features, weekend/weekday split, time-block
-- analysis, UA-vs-other comparison with conditional aggregation.
-- ============================================================================

-- name: day_of_week_performance
-- Average delay and on-time rate by day of week.
SELECT
    DAY_OF_WEEK                                                     AS dow_no,
    DAY_NAME                                                        AS day_name,
    COUNT(*)                                                        AS flights,
    ROUND(AVG(ARR_DELAY), 2)                                        AS avg_arr_delay,
    ROUND(100.0 * COUNT(*) FILTER (WHERE ARR_DEL15 = 0)
          / NULLIF(COUNT(*) FILTER (WHERE ARR_DEL15 IS NOT NULL), 0), 2) AS on_time_rate
FROM flights
GROUP BY dow_no, day_name
ORDER BY dow_no;


-- name: weekend_vs_weekday
-- Weekend (Sat/Sun) versus weekday operational performance.
SELECT
    CASE WHEN IS_WEEKEND = 1 THEN 'Weekend' ELSE 'Weekday' END       AS period,
    COUNT(*)                                                        AS flights,
    ROUND(AVG(ARR_DELAY), 2)                                        AS avg_arr_delay,
    ROUND(100.0 * COUNT(*) FILTER (WHERE ARR_DEL15 = 0)
          / NULLIF(COUNT(*) FILTER (WHERE ARR_DEL15 IS NOT NULL), 0), 2) AS on_time_rate,
    ROUND(100.0 * COUNT(*) FILTER (WHERE CANCELLED = 1) / COUNT(*), 2)   AS cancel_rate
FROM flights
GROUP BY period
ORDER BY period;


-- name: departure_timeblock_performance
-- Performance by scheduled departure time block (BTS blocks).
SELECT
    DEP_TIME_BLK                                                    AS dep_time_block,
    COUNT(*)                                                        AS flights,
    ROUND(AVG(ARR_DELAY), 2)                                        AS avg_arr_delay,
    ROUND(100.0 * COUNT(*) FILTER (WHERE ARR_DEL15 = 1)
          / NULLIF(COUNT(*) FILTER (WHERE ARR_DEL15 IS NOT NULL), 0), 2) AS delay_rate
FROM flights
WHERE DEP_TIME_BLK IS NOT NULL
GROUP BY dep_time_block
ORDER BY dep_time_block;


-- name: departure_hour_cascade
-- Average arrival delay by scheduled departure hour (the intraday cascade).
SELECT
    DEP_HOUR                                                        AS dep_hour,
    COUNT(*)                                                        AS flights,
    ROUND(AVG(ARR_DELAY), 2)                                        AS avg_arr_delay,
    ROUND(100.0 * COUNT(*) FILTER (WHERE ARR_DEL15 = 1)
          / NULLIF(COUNT(*) FILTER (WHERE ARR_DEL15 IS NOT NULL), 0), 2) AS delay_rate
FROM flights
WHERE DEP_HOUR IS NOT NULL
GROUP BY dep_hour
ORDER BY dep_hour;


-- name: united_vs_other_temporal
-- United vs all other carriers, by day of week (conditional aggregation).
SELECT
    DAY_NAME                                                        AS day_name,
    DAY_OF_WEEK                                                     AS dow_no,
    ROUND(AVG(ARR_DELAY) FILTER (WHERE OP_UNIQUE_CARRIER = 'UA'), 2)     AS ua_avg_delay,
    ROUND(AVG(ARR_DELAY) FILTER (WHERE OP_UNIQUE_CARRIER <> 'UA'), 2)    AS other_avg_delay
FROM flights
GROUP BY day_name, dow_no
ORDER BY dow_no;
