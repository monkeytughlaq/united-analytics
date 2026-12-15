# Data Dictionary

## Source fields (BTS Reporting Carrier On-Time Performance schema)

### Time & date
| Field | Type | Description |
|---|---|---|
| `YEAR` | int | Calendar year (2025) |
| `QUARTER` | int | Quarter (1) |
| `MONTH` | int | Month (1–3) |
| `DAY_OF_WEEK` | int | 1 = Monday … 7 = Sunday |
| `FL_DATE` | date | Flight date |

### Airline & flight identification
| Field | Type | Description |
|---|---|---|
| `OP_UNIQUE_CARRIER` | str | Operating carrier code (e.g. `UA`) |
| `OP_CARRIER_AIRLINE_ID` | int | DOT airline ID |
| `OP_CARRIER_FL_NUM` | int | Flight number |

### Airport & route
| Field | Type | Description |
|---|---|---|
| `ORIGIN` / `DEST` | str | Origin / destination airport code |
| `ORIGIN_CITY_NAME` / `DEST_CITY_NAME` | str | City, state |
| `ORIGIN_STATE_ABR` / `DEST_STATE_ABR` | str | State abbreviation |

### Departure performance
| Field | Type | Description |
|---|---|---|
| `CRS_DEP_TIME` | int | Scheduled departure (HHMM) |
| `DEP_TIME` | float | Actual departure (HHMM); null if cancelled |
| `DEP_DELAY` | float | Departure delay, minutes (signed; negative = early) |
| `DEP_DELAY_NEW` | float | Departure delay, non-negative (`max(DEP_DELAY,0)`) |
| `DEP_DEL15` | int | 1 if departure delayed ≥15 min |
| `DEP_DELAY_GROUP` | int | 15-min delay bucket (−2 … 12) |
| `DEP_TIME_BLK` | str | Scheduled departure time block |

### Arrival performance
| Field | Type | Description |
|---|---|---|
| `CRS_ARR_TIME` | int | Scheduled arrival (HHMM) |
| `ARR_TIME` | float | Actual arrival (HHMM); null if cancelled/diverted |
| `ARR_DELAY` | float | Arrival delay, minutes (signed) |
| `ARR_DELAY_NEW` | float | Arrival delay, non-negative |
| `ARR_DEL15` | int | 1 if arrival delayed ≥15 min |
| `ARR_DELAY_GROUP` | int | 15-min delay bucket (−2 … 12) |
| `ARR_TIME_BLK` | str | Scheduled arrival time block |

### Flight operations
| Field | Type | Description |
|---|---|---|
| `CANCELLED` | int | 1 if cancelled |
| `CANCELLATION_CODE` | str | A=Carrier, B=Weather, C=NAS, D=Security |
| `DIVERTED` | int | 1 if diverted |
| `CRS_ELAPSED_TIME` | float | Scheduled gate-to-gate minutes |
| `ACTUAL_ELAPSED_TIME` | float | Actual gate-to-gate minutes |
| `AIR_TIME` | float | Airborne minutes |

### Delay causes (minutes; populated only when `ARR_DEL15 = 1`)
| Field | Description |
|---|---|
| `CARRIER_DELAY` | Within the airline's control (maintenance, crew, fuelling…) |
| `WEATHER_DELAY` | Extreme weather |
| `NAS_DELAY` | National Airspace System (traffic, ATC, non-extreme weather) |
| `SECURITY_DELAY` | Security |
| `LATE_AIRCRAFT_DELAY` | Previous flight's late arrival (cascade) |

---

## Engineered fields (added in `src/clean_and_engineer.py`)

| Field | Business purpose | Logic |
|---|---|---|
| `ROUTE` | Origin→destination analysis | `ORIGIN + '-' + DEST` |
| `DAY_NAME` | Readable day axis | map from `DAY_OF_WEEK` |
| `MONTH_NAME` | Readable month axis | map from `MONTH` |
| `IS_WEEKEND` | Weekend vs weekday | 1 if Sat/Sun |
| `DEP_HOUR` / `ARR_HOUR` | Hour-of-day analysis | `HHMM // 100` (mod 24) |
| `DEP_TIME_CATEGORY` / `ARR_TIME_CATEGORY` | Coarse time-of-day bucket | binned from hour |
| `ARR_DELAY_CLASS` / `DEP_DELAY_CLASS` | Delay severity band | Early / On Time / Delayed / Severe |
| `SEVERE_DELAY_IND` | Flag ≥60-min delays | 1 if `ARR_DELAY ≥ 60` |
| `COMPLETED_IND` | Completed-flight flag | 1 if not cancelled & not diverted |
| `IS_UNITED` | Focus-carrier flag | 1 if `OP_UNIQUE_CARRIER = 'UA'` |

## Dimension lookups

- `data/dim_carrier.csv` — `OP_UNIQUE_CARRIER`, `OP_CARRIER_AIRLINE_ID`, `CARRIER_NAME`, `IS_UNITED`
- `data/dim_airport.csv` — `AIRPORT`, `CITY_NAME`, `STATE_ABR`, `LAT`, `LON`, `IS_UA_HUB`
