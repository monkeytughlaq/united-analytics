"""
run_sql.py
==========
Executes the DuckDB analytical suite in sql/ against the cleaned Parquet.

* Loads data/processed/flights_clean.parquet into a DuckDB table `flights`
  plus the dimension lookups, in a persistent DB at outputs/flights.duckdb.
* Runs sql/00_setup_views.sql (DDL).
* Runs every sql/0[1-6]_*.sql file. Each file is split into named query blocks
  by a `-- name: <slug>` header; every block's result is written to
  outputs/sql/<slug>.csv and previewed.

Run:  python src/run_sql.py
"""

from __future__ import annotations
import glob
import os
import re
import duckdb
import pandas as pd

# Real BTS reporting-carrier code -> display name. The BTS on-time table carries
# only the carrier CODE, so we map to names here (codes not listed fall back to
# the code itself). Extend as needed.
CARRIER_NAMES = {
    "9E": "Endeavor Air", "AA": "American Airlines", "AS": "Alaska Airlines",
    "B6": "JetBlue Airways", "C5": "CommutAir", "DL": "Delta Air Lines",
    "EV": "ExpressJet Airlines", "F9": "Frontier Airlines", "G4": "Allegiant Air",
    "G7": "GoJet Airlines", "HA": "Hawaiian Airlines", "MQ": "Envoy Air",
    "NK": "Spirit Airlines", "OH": "PSA Airlines", "OO": "SkyWest Airlines",
    "PT": "Piedmont Airlines", "QX": "Horizon Air", "UA": "United Air Lines",
    "VX": "Virgin America", "WN": "Southwest Airlines", "YV": "Mesa Airlines",
    "YX": "Republic Airways", "ZW": "Air Wisconsin", "9K": "Cape Air",
    "MH": "USA3000", "OO1": "SkyWest",
}

# United's hub airports (for the IS_UA_HUB flag in dim_airport).
UA_HUBS = ("EWR", "ORD", "DEN", "IAH", "SFO", "IAD", "LAX")

ROOT = os.path.join(os.path.dirname(__file__), "..")
PARQUET = os.path.join(ROOT, "data", "processed", "flights_clean.parquet")
DATA = os.path.join(ROOT, "data")
SQL_DIR = os.path.join(ROOT, "sql")
OUT = os.path.join(ROOT, "outputs")
SQL_OUT = os.path.join(OUT, "sql")

BLOCK_RE = re.compile(r"^--\s*name:\s*(\S+)", re.IGNORECASE)


def build_db() -> duckdb.DuckDBPyConnection:
    os.makedirs(OUT, exist_ok=True)
    db_path = os.path.join(OUT, "flights.duckdb")
    if os.path.exists(db_path):
        os.remove(db_path)
    con = duckdb.connect(db_path)
    con.execute(f"CREATE TABLE flights AS SELECT * FROM read_parquet('{PARQUET}')")

    # Build the dimension tables directly from the fact table, so the suite is
    # self-contained and works on any BTS reporting-carrier dataset without
    # depending on external lookup CSVs that can go missing or fall out of date.
    names_df = pd.DataFrame(list(CARRIER_NAMES.items()),
                            columns=["OP_UNIQUE_CARRIER", "CARRIER_NAME"])
    con.register("carrier_names", names_df)
    con.execute("""
        CREATE TABLE dim_carrier AS
        SELECT f.OP_UNIQUE_CARRIER,
               any_value(f.OP_CARRIER_AIRLINE_ID)              AS OP_CARRIER_AIRLINE_ID,
               COALESCE(n.CARRIER_NAME, f.OP_UNIQUE_CARRIER)   AS CARRIER_NAME,
               (f.OP_UNIQUE_CARRIER = 'UA')                    AS IS_UNITED
        FROM flights f
        LEFT JOIN carrier_names n USING (OP_UNIQUE_CARRIER)
        GROUP BY f.OP_UNIQUE_CARRIER, n.CARRIER_NAME
    """)
    con.unregister("carrier_names")

    hubs_sql = "(" + ",".join(f"'{h}'" for h in UA_HUBS) + ")"
    con.execute(f"""
        CREATE TABLE dim_airport AS
        SELECT AIRPORT,
               any_value(CITY_NAME)   AS CITY_NAME,
               any_value(STATE_ABR)   AS STATE_ABR,
               (AIRPORT IN {hubs_sql}) AS IS_UA_HUB
        FROM (
            SELECT ORIGIN AS AIRPORT, ORIGIN_CITY_NAME AS CITY_NAME,
                   ORIGIN_STATE_ABR AS STATE_ABR FROM flights
            UNION ALL
            SELECT DEST, DEST_CITY_NAME, DEST_STATE_ABR FROM flights
        )
        GROUP BY AIRPORT
    """)

    n = con.execute("SELECT COUNT(*) FROM flights").fetchone()[0]
    nc = con.execute("SELECT COUNT(*) FROM dim_carrier").fetchone()[0]
    na = con.execute("SELECT COUNT(*) FROM dim_airport").fetchone()[0]
    print(f"Loaded flights table: {n:,} rows -> outputs/flights.duckdb")
    print(f"Built dim_carrier ({nc} carriers), dim_airport ({na} airports) from the data")
    return con


def parse_blocks(path: str):
    """Yield (name, sql_text) blocks split on '-- name:' headers."""
    blocks, name, buf = [], None, []
    for line in open(path):
        m = BLOCK_RE.match(line.strip())
        if m:
            if name:
                blocks.append((name, "".join(buf)))
            name, buf = m.group(1), [line]
        else:
            buf.append(line)
    if name:
        blocks.append((name, "".join(buf)))
    return blocks


def run_setup(con):
    f = os.path.join(SQL_DIR, "00_setup_views.sql")
    if not os.path.exists(f):
        return
    script = open(f).read()
    for stmt in [s.strip() for s in script.split(";") if s.strip()]:
        con.execute(stmt)
    print("Ran 00_setup_views.sql (views created)\n")


def run_analyses(con):
    os.makedirs(SQL_OUT, exist_ok=True)
    files = sorted(glob.glob(os.path.join(SQL_DIR, "0[1-6]_*.sql")))
    for f in files:
        print("=" * 70)
        print(os.path.basename(f))
        print("=" * 70)
        for name, sql in parse_blocks(f):
            try:
                df = con.execute(sql).fetchdf()
            except Exception as e:
                print(f"  [{name}] ERROR: {e}")
                continue
            df.to_csv(os.path.join(SQL_OUT, f"{name}.csv"), index=False)
            print(f"\n-- {name}  ({len(df)} rows) -> outputs/sql/{name}.csv")
            with pd.option_context("display.width", 170, "display.max_columns", 20):
                print(df.head(8).to_string(index=False))
        print()


def main():
    con = build_db()
    run_setup(con)
    run_analyses(con)
    con.close()
    print("SQL suite complete. Results in outputs/sql/")


if __name__ == "__main__":
    main()
