-- ============================================================================
-- 00_setup_views.sql  —  reusable views over the flights table
-- Run first by src/run_sql.py. These views keep the analytical queries concise
-- and guarantee consistent populations/denominators across the whole suite.
-- ============================================================================

-- Flights that actually operated (not cancelled, not diverted)
CREATE OR REPLACE VIEW completed AS
SELECT * FROM flights
WHERE CANCELLED = 0 AND DIVERTED = 0;

-- Flights eligible for arrival-punctuality KPIs (have a valid ARR_DEL15)
CREATE OR REPLACE VIEW arrived AS
SELECT * FROM flights
WHERE ARR_DEL15 IS NOT NULL;

-- Industry-wide benchmark row (single row), reused by several queries
CREATE OR REPLACE VIEW industry_benchmark AS
SELECT
    100.0 * COUNT(*) FILTER (WHERE ARR_DEL15 = 0)
          / NULLIF(COUNT(*) FILTER (WHERE ARR_DEL15 IS NOT NULL), 0) AS ind_on_time_rate,
    AVG(ARR_DELAY)                                                    AS ind_avg_arr_delay,
    100.0 * COUNT(*) FILTER (WHERE CANCELLED = 1) / COUNT(*)          AS ind_cancel_rate,
    100.0 * COUNT(*) FILTER (WHERE ARR_DELAY >= 60)
          / NULLIF(COUNT(ARR_DELAY), 0)                              AS ind_severe_rate
FROM flights;
