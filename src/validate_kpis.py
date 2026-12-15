"""
validate_kpis.py
================
Dual-engine KPI validation (brief section 3: "Validate KPI calculations
independently using Python and SQL").

Compares the per-carrier KPI scorecard produced by:
  * pandas  -> outputs/kpi_airline_summary.csv   (src/kpis.py)
  * DuckDB  -> outputs/sql/airline_kpi_summary.csv (sql/01_airline_benchmarking.sql)

and asserts the two engines agree within a tight tolerance. Exits non-zero on
any mismatch, so it doubles as a CI check.

Run:  python src/validate_kpis.py   (after kpis.py and run_sql.py)
"""

from __future__ import annotations
import os
import sys
import pandas as pd

OUT = os.path.join(os.path.dirname(__file__), "..", "outputs")
TOL = 0.011   # KPIs are rounded to 2 dp in both engines

# (python_col, sql_col)
PAIRS = [
    ("total_scheduled_flights", "total_scheduled"),
    ("completed_flights",       "completed_flights"),
    ("on_time_arrival_rate",    "on_time_rate"),
    ("avg_arrival_delay",       "avg_arr_delay"),
    ("cancellation_rate",       "cancel_rate"),
    ("severe_delay_rate",       "severe_delay_rate"),
    ("total_arrival_delay_minutes", "total_delay_minutes"),
]


def main():
    py = pd.read_csv(os.path.join(OUT, "kpi_airline_summary.csv"))
    sq = pd.read_csv(os.path.join(OUT, "sql", "airline_kpi_summary.csv"))
    m = py.merge(sq, left_on="OP_UNIQUE_CARRIER", right_on="carrier",
                 suffixes=("_py", "_sql"))

    print("=" * 68)
    print("KPI DUAL-VALIDATION  —  pandas vs DuckDB")
    print("=" * 68)
    print(f"{'KPI':<28}{'max abs diff':>14}{'result':>12}")
    print("-" * 68)

    def col(frame, name, suffix):
        # merge adds _py/_sql suffixes only to names present in BOTH frames
        return name if name in frame.columns else f"{name}{suffix}"

    all_ok = True
    for pcol, scol in PAIRS:
        diff = (m[col(m, pcol, "_py")] - m[col(m, scol, "_sql")]).abs()
        mx = diff.max()
        ok = mx <= TOL
        all_ok &= ok
        print(f"{pcol:<28}{mx:>14.4f}{'PASS' if ok else 'FAIL':>12}")

    print("-" * 68)
    if all_ok:
        print(f"ALL KPIS MATCH across all {len(m)} carriers (tolerance ±{TOL}).")
        print("Python and SQL engines are consistent. ✓")
    else:
        print("MISMATCH DETECTED — investigate the failing KPI above.")
        sys.exit(1)


if __name__ == "__main__":
    main()
