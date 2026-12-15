# KPI Definitions

The single source of truth for every metric in this project. The same
definitions are implemented in Python (`src/kpis.py`), SQL
(`sql/01_airline_benchmarking.sql`) and DAX (`powerbi/DAX_MEASURES.md`), and
`src/validate_kpis.py` asserts the Python and SQL results match.

### Population definitions

| Term | Meaning |
|---|---|
| **Scheduled flights** | every flight record (`COUNT(*)`) |
| **Completed flights** | `CANCELLED = 0 AND DIVERTED = 0` |
| **Eligible arrivals** | rows with a non-null `ARR_DEL15` (arrived & measurable) |
| **Valid arrivals** | rows with a non-null `ARR_DELAY` (for signed-delay stats) |

Missing values are **never** treated as zero. Cancelled flights have null
departure/arrival performance; diverted flights have null arrival; the five
delay-cause columns are populated only when `ARR_DEL15 = 1` (BTS methodology).

---

| # | KPI | Business meaning | Formula | Denominator | Missing-value handling |
|---|-----|------------------|---------|-------------|------------------------|
| 1 | **Total Scheduled Flights** | Operational volume | `COUNT(*)` | — | counts all rows |
| 2 | **Completed Flights** | Flights actually operated | `COUNT WHERE CANCELLED=0 AND DIVERTED=0` | — | excludes cancel/divert |
| 3 | **On-Time Arrival Rate** | Punctuality (<15 min late) | `100 × on-time / eligible` | eligible arrivals | eligible excludes null `ARR_DEL15` |
| 4 | **Arrival Delay Rate** | Share delayed ≥15 min | `100 × delayed / eligible` | eligible arrivals | as above |
| 5 | **Average Arrival Delay** | Typical delay (signed) | `AVG(ARR_DELAY)` | valid arrivals | negatives kept (early arrivals); nulls ignored |
| 6 | **Avg Delay When Delayed** | Severity of actual delays | `AVG(ARR_DELAY) WHERE ARR_DEL15=1` | delayed flights | nulls ignored |
| 7 | **Cancellation Rate** | Reliability | `100 × cancelled / scheduled` | all scheduled | — |
| 8 | **Diversion Rate** | Reliability | `100 × diverted / scheduled` | all scheduled | — |
| 9 | **Severe Delay Rate** | Share ≥60 min late | `100 × (ARR_DELAY≥60) / valid` | valid arrivals | nulls excluded from denom |
| 10 | **Total Arrival Delay Minutes** | Aggregate delay burden | `SUM(ARR_DELAY_NEW)` | — | `ARR_DELAY_NEW` is non-negative |

### Delay-cause KPIs

For each of `CARRIER_DELAY`, `WEATHER_DELAY`, `NAS_DELAY`, `SECURITY_DELAY`,
`LATE_AIRCRAFT_DELAY`:

- **Total minutes** = `SUM(col)` (nulls = not delayed, contribute 0 to the sum).
- **% contribution** = `100 × SUM(col) / SUM(all five causes)`.
- **Avg minutes by cause** = `AVG(col)` over delayed flights.

The five causes sum to the flight's total delay on delayed flights, so the
percentage contributions sum to 100%.

### Airport / route KPIs

Total flights, avg departure/arrival delay, departure/arrival delay rate,
cancellation rate, diversion rate, total delay minutes — same formulas, grouped
by `ORIGIN` / `DEST` / `ROUTE`. **Minimum-volume thresholds** are applied before
ranking (≥1,000 flights for airports, ≥150–300 for routes) so small samples
don't produce misleading "worst performer" rankings.

### Consistency rules (brief section 3)

- Consistent denominators across all airline comparisons.
- Scheduled vs completed flights kept distinct.
- Missing delay values never silently zero-filled.
- Signed `ARR_DELAY` kept separate from non-negative `ARR_DELAY_NEW`.
- KPIs validated in Python **and** SQL; DAX mirrors the same definitions.
