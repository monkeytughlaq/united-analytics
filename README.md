# United Airlines — Flight Delay & Operational Performance Analytics

An end-to-end analytics project that turns ~1.6 million US flight records into
operational business intelligence, benchmarking **United Airlines (UA)** against
every other major US carrier across punctuality, airports, routes, timing, delay
root-causes and cancellations — Q1 2025 (January–March).

**Python → Parquet → SQL (DuckDB) → Power BI / interactive dashboard**, with KPIs
validated independently in two engines.

> 🔗 **Live dashboard:** `https://<your-username>.github.io/united-flight-analytics/dashboard/`
> *(enable GitHub Pages — see [Deploy the dashboard](#deploy-the-live-dashboard))*

![Executive overview](assets/dashboard/01_overview.png)

---

## Headline findings

- **United is an above-average mainline performer.** 82.1% on-time arrivals vs an
  80.3% industry average — but behind the network leaders Delta (84.1%), Hawaiian
  (83.7%) and Alaska (82.6%). Solidly reliable, with a clear gap to best-in-class.
- **United's delay mix skews toward airspace congestion.** NAS (air-traffic/airport
  congestion) is 29% of United's delay minutes vs 21% industry-wide — consistent
  with its hub geography (Newark, Chicago, San Francisco sit in the most congested
  airspace in the country). Late-aircraft and carrier causes make up most of the rest.
- **Late-arriving aircraft is the #1 controllable driver** of delay minutes
  system-wide (37%), ahead of carrier-caused (34%) and NAS (21%).
- **Delays compound through the day** — early-morning banks run ahead of schedule;
  average delay climbs steadily into the evening (the late-aircraft cascade).
- **Winter drives disruption.** Cancellations fall from 3.0% in January to 1.2% in
  March, and 81% of all cancellations are weather-coded. United's own cancellation
  rate dropped sharply after January (1.9% → 0.3%).

---

## Business questions answered

1. How does United's on-time performance compare with other major US carriers?
2. Which airports and routes experience the worst delays?
3. Which days, months and departure times are worst?
4. What are the major contributors to delay minutes?
5. How do cancellations and diversions affect reliability?
6. Are there recurring patterns in United's performance?
7. What actionable insights can improve punctuality and efficiency?

## Interactive dashboard

Three linked pages — click through the live version, or see the stills below.

| Executive Overview | Airport & Route | Delay Root-Cause |
|---|---|---|
| ![](assets/dashboard/01_overview.png) | ![](assets/dashboard/02_airports.png) | ![](assets/dashboard/03_causes.png) |

A full **Power BI** build of the same three pages (data model, DAX, visuals) is
documented in [`powerbi/`](powerbi/).

## Analysis

### Airline benchmarking
United sits just above the industry on-time average but behind the premium-network
leaders. The benchmark line marks the all-carrier average.

![On-time rate by carrier](assets/charts/01_airline_otp.png)

Performance improves across the quarter as winter weather eases.

![Monthly trend](assets/charts/02_monthly_trend.png)

### Delay root-causes
Late-arriving aircraft and carrier-controlled issues dominate total delay minutes.

![Delay minutes by cause](assets/charts/03_delay_causes.png)

United's mix differs from the field — notably a larger share of NAS (airspace)
delay, reflecting its congested-hub network.

![United vs industry causes](assets/charts/08_ua_vs_industry_causes.png)

### Timing patterns
The intraday cascade is unmistakable: reliability is highest at the first bank and
decays through the day.

![Delay by departure hour](assets/charts/05_departure_hour.png)

Thursday, Friday and Sunday — the peak-travel days — run worst.

![Delay by day of week](assets/charts/04_day_of_week.png)

### Airports & routes
Delay and cancellation concentrate at constrained airports (e.g. Aspen/ASE, and
slot-controlled Reagan National/DCA).

![Worst departure-delay airports](assets/charts/06_top_airports.png)

![Distribution of arrival delays](assets/charts/07_delay_distribution.png)

## Methodology & engineering highlights

- **One KPI contract, two engines.** Every KPI (meaning, formula, denominator,
  null-handling) is defined once in [`docs/KPI_DEFINITIONS.md`](docs/KPI_DEFINITIONS.md)
  and implemented in both **pandas** and **SQL**. `src/validate_kpis.py` asserts the
  two agree to the decimal across every carrier — and doubles as a CI check.
- **Honest missing-value handling.** Cancelled/diverted flights carry null
  performance fields, and the five delay-cause columns are populated only when a
  flight is 15+ minutes late (BTS methodology). These are never zero-filled.
- **Self-contained SQL.** The DuckDB suite derives its dimension tables straight
  from the fact table at runtime, so it runs on any BTS dataset with no external
  lookups to maintain.
- **Minimum-volume thresholds** on all airport/route rankings, so small samples
  can't masquerade as "worst performers."
- **Consistent, colour-blind-safe visual system** across the EDA charts and
  dashboard, with United highlighted against a muted field.

## Tech stack

| Layer | Tools |
|---|---|
| Processing & cleaning | Python, pandas, NumPy |
| Storage | Apache Parquet (PyArrow) |
| Analytical SQL | DuckDB (CTEs, window functions, ranking) |
| Visualization | Matplotlib/Seaborn, a hand-built HTML/SVG dashboard, Power BI (DAX) |
| Tooling | Jupyter, Git |

## Repository structure

```
united-flight-analytics/
├── README.md
├── requirements.txt
├── data/
│   ├── raw/                  # monthly BTS CSVs (not committed — see Data source)
│   └── processed/            # flights_clean.parquet (generated)
├── src/
│   ├── clean_and_engineer.py # clean + engineer features → Parquet
│   ├── kpis.py               # KPI framework (pandas)
│   ├── eda.py                # exploratory charts
│   ├── run_sql.py            # runs the DuckDB suite (self-building dimensions)
│   ├── validate_kpis.py      # asserts Python == SQL
│   └── build_dashboard_data.py
├── sql/                      # 00 setup + 6 themed analytical files
├── notebooks/
│   └── 01_exploratory_analysis.ipynb
├── powerbi/                  # data model, DAX measures, page-by-page build guide
├── dashboard/                # interactive HTML dashboard (GitHub Pages ready)
├── docs/                     # KPI definitions + data dictionary
├── scripts/build_assets.py   # collects charts/screenshots into assets/ for the README
└── assets/                   # README images (committed)
```

## How to run

```bash
# 1. Environment
python -m venv .venv && source .venv/bin/activate   # or: conda create -n flights python=3.11
pip install -r requirements.txt

# 2. Add data: download the three monthly files (Jan/Feb/Mar 2025) from the BTS
#    "Reporting Carrier On-Time Performance" table and put the CSVs in data/raw/

# 3. Run the pipeline
python src/clean_and_engineer.py     # → data/processed/flights_clean.parquet
python src/kpis.py                   # KPI framework
python src/eda.py                    # charts → outputs/
python src/run_sql.py                # DuckDB analytical suite → outputs/sql/
python src/validate_kpis.py          # Python == SQL ✓
python src/build_dashboard_data.py   # dashboard data

# 4. Build README assets, then open the dashboard
python scripts/build_assets.py
open dashboard/index.html
```

## Deploy the live dashboard

The `dashboard/` folder is static, so **GitHub Pages** serves it for free:

1. Push the repo to GitHub.
2. Repo **Settings → Pages → Source: Deploy from a branch → `main` / root**.
3. The dashboard is live at
   `https://<your-username>.github.io/united-flight-analytics/dashboard/`.

Update the link at the top of this README.

## Data source

US DOT Bureau of Transportation Statistics — **Reporting Carrier On-Time
Performance**, January–March 2025 ([transtats.bts.gov](https://www.transtats.bts.gov)).
This is **public** data and does **not** represent confidential United Airlines
internal operational data. Raw CSVs are not committed (they're large and public);
download them as above to reproduce.

## Limitations

- One quarter of data (no full-season or annual view).
- No tail-number or crew data to confirm specific cascade mechanics.
- Delay-cause minutes are self-reported under BTS rules.
