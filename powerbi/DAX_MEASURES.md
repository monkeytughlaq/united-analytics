# DAX Measures — United Flight Performance

Copy-paste-ready measures for the Power BI model. **Every measure matches the
KPI definitions in `docs/KPI_DEFINITIONS.md` exactly**, and those same
definitions are validated in Python (`src/kpis.py`) and SQL
(`sql/01_airline_benchmarking.sql`), so the dashboard, notebook and SQL all
report identical numbers.

Create a measure table (empty table named `_Measures`) and add these to it.
`fact_flights` is the cleaned fact table (imported from
`data/processed/flights_clean.parquet`).

> **Blank handling mirrors the pipeline:** `ARR_DEL15` / `ARR_DELAY` are blank
> for cancelled & diverted flights, so rate denominators that use them
> automatically exclude those flights — exactly the "eligible arrivals"
> population. `AVERAGE` ignores blanks and keeps negative (early) values, which
> is what the signed average-delay KPI requires.

---

## 1. Flight counts

```DAX
Total Scheduled Flights = COUNTROWS ( fact_flights )

Completed Flights =
CALCULATE ( COUNTROWS ( fact_flights ),
    fact_flights[CANCELLED] = 0, fact_flights[DIVERTED] = 0 )

Cancelled Flights =
CALCULATE ( COUNTROWS ( fact_flights ), fact_flights[CANCELLED] = 1 )

Diverted Flights =
CALCULATE ( COUNTROWS ( fact_flights ), fact_flights[DIVERTED] = 1 )

Eligible Arrivals =
CALCULATE ( COUNTROWS ( fact_flights ),
    NOT ( ISBLANK ( fact_flights[ARR_DEL15] ) ) )

Valid Arrivals =                       -- rows with a signed ARR_DELAY
CALCULATE ( COUNTROWS ( fact_flights ),
    NOT ( ISBLANK ( fact_flights[ARR_DELAY] ) ) )
```

## 2. Punctuality KPIs

```DAX
On-Time Flights =
CALCULATE ( COUNTROWS ( fact_flights ), fact_flights[ARR_DEL15] = 0 )

Delayed Flights 15plus =
CALCULATE ( COUNTROWS ( fact_flights ), fact_flights[ARR_DEL15] = 1 )

On-Time Arrival Rate % =
DIVIDE ( [On-Time Flights], [Eligible Arrivals] ) * 100

Arrival Delay Rate % =
DIVIDE ( [Delayed Flights 15plus], [Eligible Arrivals] ) * 100

Avg Arrival Delay =                    -- signed; negatives = early
AVERAGE ( fact_flights[ARR_DELAY] )

Avg Delay When Delayed =
CALCULATE ( AVERAGE ( fact_flights[ARR_DELAY] ), fact_flights[ARR_DEL15] = 1 )

Severe Delay Flights =                 -- 60+ minutes late
CALCULATE ( COUNTROWS ( fact_flights ), fact_flights[ARR_DELAY] >= 60 )

Severe Delay Rate % =
DIVIDE ( [Severe Delay Flights], [Valid Arrivals] ) * 100

Total Arrival Delay Minutes =
SUM ( fact_flights[ARR_DELAY_NEW] )
```

## 3. Reliability KPIs

```DAX
Cancellation Rate % =
DIVIDE ( [Cancelled Flights], [Total Scheduled Flights] ) * 100

Diversion Rate % =
DIVIDE ( [Diverted Flights], [Total Scheduled Flights] ) * 100
```

## 4. Departure-side KPIs (for airport page)

```DAX
Dep Delayed 15plus =
CALCULATE ( COUNTROWS ( fact_flights ), fact_flights[DEP_DEL15] = 1 )

Eligible Departures =
CALCULATE ( COUNTROWS ( fact_flights ),
    NOT ( ISBLANK ( fact_flights[DEP_DEL15] ) ) )

Departure Delay Rate % =
DIVIDE ( [Dep Delayed 15plus], [Eligible Departures] ) * 100

Avg Departure Delay = AVERAGE ( fact_flights[DEP_DELAY] )
```

## 5. Delay-cause measures

```DAX
Carrier Delay Min       = SUM ( fact_flights[CARRIER_DELAY] )
Weather Delay Min       = SUM ( fact_flights[WEATHER_DELAY] )
NAS Delay Min           = SUM ( fact_flights[NAS_DELAY] )
Security Delay Min      = SUM ( fact_flights[SECURITY_DELAY] )
Late Aircraft Delay Min = SUM ( fact_flights[LATE_AIRCRAFT_DELAY] )

Total Cause Minutes =
[Carrier Delay Min] + [Weather Delay Min] + [NAS Delay Min]
    + [Security Delay Min] + [Late Aircraft Delay Min]

% Carrier Delay       = DIVIDE ( [Carrier Delay Min],       [Total Cause Minutes] ) * 100
% Weather Delay       = DIVIDE ( [Weather Delay Min],       [Total Cause Minutes] ) * 100
% NAS Delay           = DIVIDE ( [NAS Delay Min],           [Total Cause Minutes] ) * 100
% Security Delay      = DIVIDE ( [Security Delay Min],       [Total Cause Minutes] ) * 100
% Late Aircraft Delay = DIVIDE ( [Late Aircraft Delay Min], [Total Cause Minutes] ) * 100
```

## 6. Benchmark measures (United vs industry)

These remove the carrier filter with `ALL` so a benchmark line can sit behind a
carrier-sliced visual. Put `[OTP vs Industry (pts)]` on a KPI card to show
United's gap to the all-carrier average.

```DAX
Industry On-Time Rate % =
CALCULATE ( [On-Time Arrival Rate %], ALL ( dim_carrier ) )

Industry Avg Arrival Delay =
CALCULATE ( [Avg Arrival Delay], ALL ( dim_carrier ) )

United On-Time Rate % =
CALCULATE ( [On-Time Arrival Rate %],
    ALL ( dim_carrier ), dim_carrier[OP_UNIQUE_CARRIER] = "UA" )

OTP vs Industry (pts) =
[On-Time Arrival Rate %] - [Industry On-Time Rate %]
```

## 7. Formatting notes

- Rates: format as Decimal number, 1–2 dp, suffix handled by the measure (`* 100`).
- `Avg Arrival Delay`: Decimal, 1 dp, allow negatives (show as "min").
- `Total Arrival Delay Minutes`: Whole number, thousands separator.
- Conditional formatting on `OTP vs Industry (pts)`: green ≥ 0, red < 0.
