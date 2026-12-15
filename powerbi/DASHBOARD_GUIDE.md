# Power BI Dashboard — Build Guide

A step-by-step guide to building the three-page dashboard (brief section 7) from
the cleaned data. Pair this with `DAX_MEASURES.md` (all measures) and
`docs/KPI_DEFINITIONS.md` (the KPI contract every measure honours).

> **Platform note.** Power BI Desktop is Windows-only. On macOS use a Windows VM
> (Parallels / UTM / Azure) or [Power BI Service](https://app.powerbi.com) in the
> browser. **Tableau Public** is a documented fallback — the data model and KPI
> logic below translate directly (DAX measures → Tableau calculated fields).
> A live HTML version of all three pages ships in `dashboard/index.html` so you
> can preview the intended result without Power BI.

---

## 1. Import the data

Load these from the repo (Get Data → Parquet / Text-CSV):

| Table | Source | Role |
|---|---|---|
| `fact_flights` | `data/processed/flights_clean.parquet` | fact (one row per flight) |
| `dim_carrier` | `data/dim_carrier.csv` | carrier lookup (+ `CARRIER_NAME`, `IS_UNITED`) |
| `dim_origin_airport` | `data/dim_airport.csv` | origin lookup |
| `dim_dest_airport` | `data/dim_airport.csv` (second import) | destination lookup |

Import `dim_airport` **twice** (rename on import) so origin and destination are
independent role-playing dimensions. *(Alternative: import once and use an
inactive relationship on `DEST` with `USERELATIONSHIP` inside dest measures.)*

## 2. Create the date dimension

New Table:

```DAX
dim_date =
VAR d = CALENDAR ( DATE ( 2025, 1, 1 ), DATE ( 2025, 3, 31 ) )
RETURN
ADDCOLUMNS ( d,
    "Year",      YEAR ( [Date] ),
    "Month No",  MONTH ( [Date] ),
    "Month",     FORMAT ( [Date], "MMMM" ),
    "Day Of Week", WEEKDAY ( [Date], 2 ),          -- 1 = Mon … 7 = Sun
    "Day Name",  FORMAT ( [Date], "dddd" ),
    "Is Weekend", IF ( WEEKDAY ( [Date], 2 ) >= 6, "Weekend", "Weekday" )
)
```

Sort **Month** by **Month No** and **Day Name** by **Day Of Week** (Column tools
→ Sort by column) so axes order correctly.

## 3. Build the model (relationships)

Single-direction, one-to-many from each dimension to the fact:

```
dim_date[Date]                 1 ──► *  fact_flights[FL_DATE]
dim_carrier[OP_UNIQUE_CARRIER] 1 ──► *  fact_flights[OP_UNIQUE_CARRIER]
dim_origin_airport[AIRPORT]    1 ──► *  fact_flights[ORIGIN]
dim_dest_airport[AIRPORT]      1 ──► *  fact_flights[DEST]
```

Mark `dim_date` as the official date table. Keep cross-filter **single**;
hide the raw key columns on the fact table from report view.

## 4. Add the measures

Create an empty `_Measures` table and paste in everything from
`DAX_MEASURES.md`. Nothing on the pages below should use an implicit
(drag-a-column) aggregation — always a named measure.

---

## Page 1 — Executive Overview

*Purpose: high-level operational health, United vs the field.*

**KPI card row (top):**
`Total Scheduled Flights` · `Completed Flights` · `On-Time Arrival Rate %` ·
`Avg Arrival Delay` · `Cancellation Rate %` · `Diversion Rate %`.
Add `OTP vs Industry (pts)` as a 7th card with green/red conditional format.

**Visuals:**
- **Monthly delay trend** — Line chart. Axis `dim_date[Month]`; values
  `On-Time Arrival Rate %` and `Industry On-Time Rate %` (benchmark line).
- **Airline performance comparison** — Clustered bar. Axis
  `dim_carrier[CARRIER_NAME]`; value `On-Time Arrival Rate %`, sorted
  descending; conditional-format the UA bar a distinct colour (rule:
  `IS_UNITED = TRUE`).
- **United vs industry** — Two cards or a small bar: `United On-Time Rate %`
  vs `Industry On-Time Rate %`.

**Slicers:** `dim_date[Month]`, `dim_carrier[CARRIER_NAME]`.

---

## Page 2 — Airport & Route Performance

*Purpose: locate the operational bottlenecks.*

**Visuals:**
- **Top 10 origin airports by departure-delay rate** — Bar, axis
  `dim_origin_airport[AIRPORT]`, value `Departure Delay Rate %`, Top-N = 10
  filter, with a visual-level filter `Eligible Departures ≥ 1000`.
- **Top 10 destination airports by arrival-delay rate** — Bar, axis
  `dim_dest_airport[AIRPORT]`, value `Arrival Delay Rate %`.
- **Worst United routes** — Table. Rows `fact_flights[ROUTE]` filtered to
  `IS_UNITED = TRUE`; columns `Total Scheduled Flights`, `Avg Arrival Delay`,
  `Arrival Delay Rate %`; filter `flights ≥ 80`; sort by `Avg Arrival Delay`.
- **Flight volume vs delay rate** — Scatter. X `Total Scheduled Flights`,
  Y `Arrival Delay Rate %`, detail `ROUTE` — the top-right quadrant is the
  high-volume / high-delay priority zone.
- **Airport cancellation rates** — Bar, `Cancellation Rate %` by origin.

**Slicers:** `dim_date[Month]`, `dim_carrier`, origin-airport search.

---

## Page 3 — Delay Root-Cause Analysis

*Purpose: explain what drives the delay minutes.*

**Visuals:**
- **Total delay minutes by cause** — Bar, the five `… Delay Min` measures
  (use a "Cause" helper table or a measure switch), sorted descending.
- **Delay-cause % contribution** — 100% stacked bar or donut from the
  `% … Delay` measures.
- **Delay causes by airline** — 100% stacked bar, axis `CARRIER_NAME`, the
  five `% … Delay` measures; United reads against the field.
- **United delay breakdown** — donut of the five causes filtered to UA.
- **Monthly delay-cause trend** — stacked column by `dim_date[Month]`, watch
  `% Weather Delay` grow in January.
- **Delay by departure time block** — column, axis `fact_flights[DEP_TIME_BLK]`,
  value `Avg Arrival Delay` — the intraday cascade.

**Slicers:** `dim_date[Month]`, `dim_carrier`.

---

## Interaction & polish

- Enable **drill-through** from an airline bar (Page 1) to a carrier-filtered
  copy of Page 3.
- Turn on **cross-filtering** so clicking a carrier updates every visual.
- Keep one accent colour for United across all pages; grey for other carriers.
- Titles state the metric and population ("On-time arrival rate — all carriers,
  Q1 2025"); add a footer citing the BTS data source.
- Prioritise readability over decoration (brief section 7): no 3-D, no gratuitous
  gradients, consistent number formats.
