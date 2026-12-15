"""
clean_and_engineer.py
=====================
Stage 1 of the analytics pipeline.

Ingests every monthly CSV in data/raw/, combines them, runs cleaning and
validation, engineers the analytical features described in the project brief
(section 5), and writes a single tidy Parquet file to data/processed/ for the
SQL (DuckDB) and dashboard layers to consume.

It auto-discovers data/raw/*.csv, so it works on any set of monthly BTS
Reporting-Carrier files dropped into data/raw/.

Run:  python src/clean_and_engineer.py
Out:  data/processed/flights_clean.parquet
      data/processed/cleaning_report.txt
"""

from __future__ import annotations
import glob
import os
import sys
import numpy as np
import pandas as pd

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
PROC_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")

# Columns we expect from the BTS "Reporting Carrier On-Time Performance" table
EXPECTED = [
    "YEAR", "QUARTER", "MONTH", "DAY_OF_WEEK", "FL_DATE",
    "OP_UNIQUE_CARRIER", "OP_CARRIER_AIRLINE_ID", "OP_CARRIER_FL_NUM",
    "ORIGIN", "ORIGIN_CITY_NAME", "ORIGIN_STATE_ABR",
    "DEST", "DEST_CITY_NAME", "DEST_STATE_ABR",
    "CRS_DEP_TIME", "DEP_TIME", "DEP_DELAY", "DEP_DELAY_NEW", "DEP_DEL15",
    "DEP_DELAY_GROUP", "DEP_TIME_BLK",
    "CRS_ARR_TIME", "ARR_TIME", "ARR_DELAY", "ARR_DELAY_NEW", "ARR_DEL15",
    "ARR_DELAY_GROUP", "ARR_TIME_BLK",
    "CANCELLED", "CANCELLATION_CODE", "DIVERTED",
    "CRS_ELAPSED_TIME", "ACTUAL_ELAPSED_TIME", "AIR_TIME",
    "CARRIER_DELAY", "WEATHER_DELAY", "NAS_DELAY", "SECURITY_DELAY",
    "LATE_AIRCRAFT_DELAY",
]

DELAY_CAUSES = ["CARRIER_DELAY", "WEATHER_DELAY", "NAS_DELAY",
                "SECURITY_DELAY", "LATE_AIRCRAFT_DELAY"]

DAY_NAMES = {1: "Monday", 2: "Tuesday", 3: "Wednesday", 4: "Thursday",
             5: "Friday", 6: "Saturday", 7: "Sunday"}
MONTH_NAMES = {1: "January", 2: "February", 3: "March", 4: "April",
               5: "May", 6: "June", 7: "July", 8: "August",
               9: "September", 10: "October", 11: "November", 12: "December"}

report_lines: list[str] = []


def log(msg: str = ""):
    print(msg)
    report_lines.append(msg)


# --------------------------------------------------------------------------
# 1. Ingest
# --------------------------------------------------------------------------
def load_raw() -> pd.DataFrame:
    files = sorted(glob.glob(os.path.join(RAW_DIR, "*.csv")))
    # exclude dimension lookups if someone dropped them in raw/
    files = [f for f in files if not os.path.basename(f).startswith("dim_")]
    if not files:
        log(f"ERROR: no CSV files found in {os.path.abspath(RAW_DIR)}")
        log("Add the monthly BTS Reporting-Carrier CSVs to data/raw/ and re-run.")
        sys.exit(1)

    log("=" * 70)
    log("STAGE 1: DATA CLEANING & FEATURE ENGINEERING")
    log("=" * 70)
    log(f"\nIngesting {len(files)} monthly file(s):")
    frames = []
    for f in files:
        d = pd.read_csv(f)
        log(f"  {os.path.basename(f):<24} {len(d):>9,} rows  {d.shape[1]} cols")
        frames.append(d)
    df = pd.concat(frames, ignore_index=True)
    log(f"  {'COMBINED':<24} {len(df):>9,} rows")

    # BTS exports often carry a trailing unnamed column — drop anything extra
    extra = [c for c in df.columns if c not in EXPECTED]
    if extra:
        df = df.drop(columns=extra)
        log(f"\nDropped {len(extra)} unexpected column(s): {extra}")
    missing = [c for c in EXPECTED if c not in df.columns]
    if missing:
        log(f"WARNING: expected columns absent from source: {missing}")
    df = df[[c for c in EXPECTED if c in df.columns]]
    return df


# --------------------------------------------------------------------------
# 2. Clean
# --------------------------------------------------------------------------
def clean(df: pd.DataFrame) -> pd.DataFrame:
    log("\n" + "-" * 70)
    log("CLEANING")
    log("-" * 70)

    # Trim whitespace on string/code columns
    str_cols = ["OP_UNIQUE_CARRIER", "ORIGIN", "DEST", "ORIGIN_CITY_NAME",
                "DEST_CITY_NAME", "ORIGIN_STATE_ABR", "DEST_STATE_ABR",
                "DEP_TIME_BLK", "ARR_TIME_BLK", "CANCELLATION_CODE"]
    for c in str_cols:
        if c in df.columns and df[c].dtype == object:
            df[c] = df[c].str.strip()

    # Duplicate detection
    dup = df.duplicated().sum()
    log(f"\nExact duplicate rows found : {dup:,}")
    if dup:
        df = df.drop_duplicates().reset_index(drop=True)
        log(f"After de-duplication       : {len(df):,} rows")

    # Types
    df["FL_DATE"] = pd.to_datetime(df["FL_DATE"], errors="coerce")
    flag_cols = ["CANCELLED", "DIVERTED", "DEP_DEL15", "ARR_DEL15"]
    for c in flag_cols:
        df[c] = df[c].astype("Int8")
    for c in ["DEP_DELAY_GROUP", "ARR_DELAY_GROUP", "DAY_OF_WEEK",
              "MONTH", "QUARTER"]:
        df[c] = df[c].astype("Int16")

    # Validation checks (report only — do not silently mutate)
    log("\nValidation checks:")
    bad_date = df["FL_DATE"].isna().sum()
    log(f"  unparseable FL_DATE values            : {bad_date:,}")

    # ARR_DEL15 should agree with ARR_DELAY >= 15 where both present
    both = df["ARR_DELAY"].notna() & df["ARR_DEL15"].notna()
    mismatch = ((df.loc[both, "ARR_DELAY"] >= 15).astype(int)
                != df.loc[both, "ARR_DEL15"]).sum()
    log(f"  ARR_DEL15 vs ARR_DELAY>=15 mismatches : {mismatch:,}")

    # cancelled flights should have no arrival delay
    canc_with_delay = ((df["CANCELLED"] == 1) & df["ARR_DELAY"].notna()).sum()
    log(f"  cancelled flights with ARR_DELAY set  : {canc_with_delay:,}")

    # delay causes should reconcile with ARR_DELAY_NEW on delayed flights
    elig = (df["ARR_DEL15"] == 1)
    cause_sum = df.loc[elig, DELAY_CAUSES].sum(axis=1)
    recon = (cause_sum != df.loc[elig, "ARR_DELAY_NEW"]).sum()
    log(f"  delay-cause reconciliation failures   : {recon:,}")

    return df


def missing_value_report(df: pd.DataFrame):
    log("\n" + "-" * 70)
    log("MISSING-VALUE ANALYSIS")
    log("-" * 70)
    miss = df.isna().sum()
    miss = miss[miss > 0].sort_values(ascending=False)
    if miss.empty:
        log("  (no missing values)")
        return
    log(f"  {'column':<22}{'missing':>12}{'pct':>8}")
    for col, n in miss.items():
        log(f"  {col:<22}{n:>12,}{n/len(df)*100:>7.1f}%")
    log("\n  NOTE: missingness is expected and meaningful —")
    log("  cancelled flights have null departure/arrival performance fields,")
    log("  diverted flights have null arrival fields, and the five delay-cause")
    log("  columns are populated only when ARR_DEL15 = 1 (BTS methodology).")
    log("  These are NOT treated as zero.")


# --------------------------------------------------------------------------
# 3. Feature engineering (brief section 5)
# --------------------------------------------------------------------------
def dep_hour(hhmm):
    return (hhmm // 100) % 24


def time_category(hour: pd.Series) -> pd.Series:
    bins = [-1, 4, 7, 11, 16, 20, 23]
    labels = ["Red-eye (0-5)", "Early Morning (5-8)", "Morning (8-12)",
              "Afternoon (12-17)", "Evening (17-21)", "Night (21-24)"]
    return pd.cut(hour, bins=bins, labels=labels)


def delay_class(delay: pd.Series) -> pd.Series:
    # consistent with KPI definitions: on-time <15, severe >=60
    conditions = [
        delay < 0,
        (delay >= 0) & (delay < 15),
        (delay >= 15) & (delay < 60),
        delay >= 60,
    ]
    choices = ["Early", "On Time (0-15)", "Delayed (15-60)", "Severe (60+)"]
    out = np.select(conditions, choices, default=None)
    return pd.Series(out, index=delay.index, dtype="object")


def engineer(df: pd.DataFrame) -> pd.DataFrame:
    log("\n" + "-" * 70)
    log("FEATURE ENGINEERING")
    log("-" * 70)

    df["ROUTE"] = df["ORIGIN"] + "-" + df["DEST"]
    df["DAY_NAME"] = df["DAY_OF_WEEK"].map(DAY_NAMES)
    df["MONTH_NAME"] = df["MONTH"].map(MONTH_NAMES)
    df["IS_WEEKEND"] = df["DAY_OF_WEEK"].isin([6, 7]).astype("Int8")

    df["DEP_HOUR"] = dep_hour(df["CRS_DEP_TIME"]).astype("Int16")
    df["ARR_HOUR"] = dep_hour(df["CRS_ARR_TIME"]).astype("Int16")
    df["DEP_TIME_CATEGORY"] = time_category(df["DEP_HOUR"])
    df["ARR_TIME_CATEGORY"] = time_category(df["ARR_HOUR"])

    df["ARR_DELAY_CLASS"] = delay_class(df["ARR_DELAY"])
    df["DEP_DELAY_CLASS"] = delay_class(df["DEP_DELAY"])

    df["SEVERE_DELAY_IND"] = (df["ARR_DELAY"] >= 60).astype("Int8")
    df.loc[df["ARR_DELAY"].isna(), "SEVERE_DELAY_IND"] = pd.NA
    df["COMPLETED_IND"] = ((df["CANCELLED"] == 0) &
                           (df["DIVERTED"] == 0)).astype("Int8")
    df["IS_UNITED"] = (df["OP_UNIQUE_CARRIER"] == "UA").astype("Int8")

    new_cols = ["ROUTE", "DAY_NAME", "MONTH_NAME", "IS_WEEKEND", "DEP_HOUR",
                "ARR_HOUR", "DEP_TIME_CATEGORY", "ARR_TIME_CATEGORY",
                "ARR_DELAY_CLASS", "DEP_DELAY_CLASS", "SEVERE_DELAY_IND",
                "COMPLETED_IND", "IS_UNITED"]
    log(f"  Added {len(new_cols)} engineered columns:")
    for c in new_cols:
        log(f"    {c}")
    return df


# --------------------------------------------------------------------------
# 4. Export
# --------------------------------------------------------------------------
def export(df: pd.DataFrame):
    os.makedirs(PROC_DIR, exist_ok=True)
    out = os.path.join(PROC_DIR, "flights_clean.parquet")
    df.to_parquet(out, index=False, compression="snappy")
    size_mb = os.path.getsize(out) / 1e6
    log("\n" + "-" * 70)
    log("EXPORT")
    log("-" * 70)
    log(f"  {out}")
    log(f"  {len(df):,} rows x {df.shape[1]} cols   ({size_mb:.1f} MB, snappy parquet)")

    with open(os.path.join(PROC_DIR, "cleaning_report.txt"), "w") as fh:
        fh.write("\n".join(report_lines))
    log(f"  cleaning report -> data/processed/cleaning_report.txt")


def main():
    df = load_raw()
    df = clean(df)
    missing_value_report(df)
    df = engineer(df)
    export(df)
    log("\nStage 1 complete.")


if __name__ == "__main__":
    main()
