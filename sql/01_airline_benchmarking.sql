-- ============================================================================
-- 01_airline_benchmarking.sql  —  Airline performance vs the industry
-- Demonstrates: CTEs, FILTER aggregates, window functions (RANK, AVG OVER),
-- cross join to a benchmark view, consistent KPI denominators.
-- ============================================================================

-- name: airline_kpi_summary
-- Full KPI scorecard per carrier, ranked by on-time rate, with gap-to-industry.
WITH base AS (
    SELECT
        OP_UNIQUE_CARRIER                                              AS carrier,
        COUNT(*)                                                       AS total_scheduled,
        COUNT(*) FILTER (WHERE CANCELLED = 0 AND DIVERTED = 0)         AS completed_flights,
        COUNT(*) FILTER (WHERE ARR_DEL15 IS NOT NULL)                  AS eligible_arrivals,
        ROUND(100.0 * COUNT(*) FILTER (WHERE ARR_DEL15 = 0)
              / NULLIF(COUNT(*) FILTER (WHERE ARR_DEL15 IS NOT NULL), 0), 2) AS on_time_rate,
        ROUND(100.0 * COUNT(*) FILTER (WHERE ARR_DEL15 = 1)
              / NULLIF(COUNT(*) FILTER (WHERE ARR_DEL15 IS NOT NULL), 0), 2) AS arr_delay_rate,
        ROUND(AVG(ARR_DELAY), 2)                                       AS avg_arr_delay,
        ROUND(AVG(ARR_DELAY) FILTER (WHERE ARR_DEL15 = 1), 2)          AS avg_delay_when_delayed,
        ROUND(100.0 * COUNT(*) FILTER (WHERE CANCELLED = 1) / COUNT(*), 2)   AS cancel_rate,
        ROUND(100.0 * COUNT(*) FILTER (WHERE DIVERTED = 1) / COUNT(*), 2)    AS divert_rate,
        ROUND(100.0 * COUNT(*) FILTER (WHERE ARR_DELAY >= 60)
              / NULLIF(COUNT(ARR_DELAY), 0), 2)                        AS severe_delay_rate,
        SUM(ARR_DELAY_NEW)                                             AS total_delay_minutes
    FROM flights
    GROUP BY OP_UNIQUE_CARRIER
)
SELECT
    b.carrier,
    c.CARRIER_NAME,
    b.total_scheduled,
    b.completed_flights,
    b.on_time_rate,
    b.avg_arr_delay,
    b.cancel_rate,
    b.divert_rate,
    b.severe_delay_rate,
    b.total_delay_minutes,
    RANK() OVER (ORDER BY b.on_time_rate DESC)                         AS on_time_rank,
    ROUND(b.on_time_rate - ind.ind_on_time_rate, 2)                    AS otp_vs_industry
FROM base b
LEFT JOIN dim_carrier c ON c.OP_UNIQUE_CARRIER = b.carrier
CROSS JOIN industry_benchmark ind
ORDER BY b.on_time_rate DESC;


-- name: monthly_airline_otp
-- On-time rate by carrier and month (long form, ready to pivot in Power BI).
SELECT
    OP_UNIQUE_CARRIER                                                  AS carrier,
    MONTH_NAME                                                         AS month_name,
    MONTH                                                              AS month_no,
    COUNT(*) FILTER (WHERE ARR_DEL15 IS NOT NULL)                      AS eligible,
    ROUND(100.0 * COUNT(*) FILTER (WHERE ARR_DEL15 = 0)
          / NULLIF(COUNT(*) FILTER (WHERE ARR_DEL15 IS NOT NULL), 0), 2) AS on_time_rate,
    ROUND(AVG(ARR_DELAY), 2)                                           AS avg_arr_delay
FROM flights
GROUP BY carrier, month_name, month_no
ORDER BY carrier, month_no;


-- name: united_vs_industry
-- Side-by-side benchmark: United against the all-carrier industry average.
WITH ua AS (
    SELECT
        ROUND(100.0 * COUNT(*) FILTER (WHERE ARR_DEL15 = 0)
              / NULLIF(COUNT(*) FILTER (WHERE ARR_DEL15 IS NOT NULL), 0), 2) AS on_time_rate,
        ROUND(AVG(ARR_DELAY), 2)                                       AS avg_arr_delay,
        ROUND(100.0 * COUNT(*) FILTER (WHERE CANCELLED = 1) / COUNT(*), 2)   AS cancel_rate,
        ROUND(100.0 * COUNT(*) FILTER (WHERE ARR_DELAY >= 60)
              / NULLIF(COUNT(ARR_DELAY), 0), 2)                        AS severe_rate
    FROM flights WHERE OP_UNIQUE_CARRIER = 'UA'
)
SELECT 'United (UA)'  AS entity, on_time_rate, avg_arr_delay, cancel_rate, severe_rate FROM ua
UNION ALL
SELECT 'Industry avg', ROUND(ind_on_time_rate,2), ROUND(ind_avg_arr_delay,2),
       ROUND(ind_cancel_rate,2), ROUND(ind_severe_rate,2)
FROM industry_benchmark;
