"""
kpis.py
=======
Canonical KPI definitions implemented in pandas (brief section 3).

This module is the Python half of the dual-validation requirement: the same
KPI logic is implemented in SQL under sql/, and tests/compare these outputs
to confirm the two engines agree.

Every KPI documents its denominator and its treatment of missing values:

  * "Eligible" arrival flights  = rows with a non-null ARR_DEL15
    (i.e. completed, non-diverted flights that actually arrived).
  * Rate denominators for OTP / delay rate use that eligible population.
  * Cancellation & diversion rates use ALL scheduled rows as the denominator.
  * Average arrival delay keeps the SIGNED value (negatives = early arrivals).
  * Missing delay values are never coerced to zero.

Run:  python src/kpis.py
Out:  outputs/kpi_airline_summary.csv
      outputs/kpi_overall.csv
"""

from __future__ import annotations
import os
import pandas as pd

PROC = os.path.join(os.path.dirname(__file__), "..", "data", "processed",
                    "flights_clean.parquet")
OUT = os.path.join(os.path.dirname(__file__), "..", "outputs")


def load() -> pd.DataFrame:
    return pd.read_parquet(PROC)


def kpi_block(g: pd.DataFrame) -> pd.Series:
    """Compute the full airline-performance KPI set for one group of rows."""
    total = len(g)
    completed = g[(g.CANCELLED == 0) & (g.DIVERTED == 0)]
    n_completed = len(completed)

    # eligible = arrived & has a valid ARR_DEL15
    eligible = g[g.ARR_DEL15.notna()]
    n_elig = len(eligible)
    on_time = (eligible.ARR_DEL15 == 0).sum()
    delayed = (eligible.ARR_DEL15 == 1).sum()

    valid_delay = g.ARR_DELAY.dropna()
    delayed_flights = g[g.ARR_DEL15 == 1]

    severe = (valid_delay >= 60).sum()

    return pd.Series({
        "total_scheduled_flights": total,
        "completed_flights": n_completed,
        "cancelled_flights": int((g.CANCELLED == 1).sum()),
        "diverted_flights": int((g.DIVERTED == 1).sum()),
        "eligible_arrivals": n_elig,
        "on_time_arrival_rate": round(on_time / n_elig * 100, 2) if n_elig else None,
        "arrival_delay_rate": round(delayed / n_elig * 100, 2) if n_elig else None,
        "avg_arrival_delay": round(valid_delay.mean(), 2) if len(valid_delay) else None,
        "avg_delay_among_delayed": round(delayed_flights.ARR_DELAY.mean(), 2)
            if len(delayed_flights) else None,
        "cancellation_rate": round((g.CANCELLED == 1).sum() / total * 100, 2) if total else None,
        "diversion_rate": round((g.DIVERTED == 1).sum() / total * 100, 2) if total else None,
        "severe_delay_rate": round(severe / len(valid_delay) * 100, 2)
            if len(valid_delay) else None,
        "total_arrival_delay_minutes": int(g.ARR_DELAY_NEW.fillna(0).sum()),
    })


def airline_summary(df: pd.DataFrame) -> pd.DataFrame:
    out = df.groupby("OP_UNIQUE_CARRIER").apply(kpi_block, include_groups=False)
    out = out.sort_values("total_scheduled_flights", ascending=False)
    return out.reset_index()


def overall(df: pd.DataFrame) -> pd.DataFrame:
    industry = kpi_block(df)
    united = kpi_block(df[df.OP_UNIQUE_CARRIER == "UA"])
    comp = pd.DataFrame({"industry_all_carriers": industry, "united_UA": united})
    comp["united_vs_industry"] = (comp["united_UA"] - comp["industry_all_carriers"]).round(2)
    return comp


def main():
    os.makedirs(OUT, exist_ok=True)
    df = load()

    summ = airline_summary(df)
    summ.to_csv(os.path.join(OUT, "kpi_airline_summary.csv"), index=False)

    comp = overall(df)
    comp.to_csv(os.path.join(OUT, "kpi_overall.csv"))

    pd.set_option("display.width", 160, "display.max_columns", 20)
    print("=" * 70)
    print("AIRLINE PERFORMANCE KPI SUMMARY  (Python / pandas)")
    print("=" * 70)
    show = summ[["OP_UNIQUE_CARRIER", "total_scheduled_flights", "completed_flights",
                 "on_time_arrival_rate", "avg_arrival_delay", "cancellation_rate",
                 "diversion_rate", "severe_delay_rate"]]
    print(show.to_string(index=False))

    print("\n" + "=" * 70)
    print("UNITED (UA) vs INDUSTRY BENCHMARK")
    print("=" * 70)
    print(comp.to_string())
    print(f"\nSaved -> outputs/kpi_airline_summary.csv, outputs/kpi_overall.csv")


if __name__ == "__main__":
    main()
