"""
eda.py
======
Exploratory data analysis -> publication-quality PNG charts in outputs/.

Charts use a validated, colour-blind-safe categorical palette. United (UA),
the focus carrier, is drawn in the slot-1 blue and every other carrier in a
recessive grey, so the eye goes to the subject (colour follows the entity, not
its rank). All figures carry a footnote citing the BTS data source.

Run:  python src/eda.py
"""

from __future__ import annotations
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib as mpl

PROC = os.path.join(os.path.dirname(__file__), "..", "data", "processed",
                    "flights_clean.parquet")
OUT = os.path.join(os.path.dirname(__file__), "..", "outputs")

# ---- validated palette (light surface) ----
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
YELLOW, MAGENTA, GREEN = "#f2a600", "#ee7fac", "#008a17"
RED, VIOLET = "#ec4647", "#6a4ce2"
INK, SUB, GRID, BASE = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
MUTE = "#c7ced6"      # recessive grey for non-focus marks
FOOTNOTE = "Source: U.S. DOT Bureau of Transportation Statistics — Reporting Carrier On-Time Performance, Jan–Mar 2025."

mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans"],
    "figure.facecolor": "white", "axes.facecolor": "white",
    "axes.edgecolor": BASE, "axes.labelcolor": INK, "text.color": INK,
    "xtick.color": SUB, "ytick.color": SUB, "axes.titlecolor": INK,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False,
    "figure.dpi": 130,
})


def _footer(fig):
    fig.text(0.01, 0.01, FOOTNOTE, fontsize=6.5, color=SUB, ha="left")


def _save(fig, name):
    fig.tight_layout(rect=[0, 0.03, 1, 1])
    _footer(fig)
    path = os.path.join(OUT, name)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print(f"  saved {name}")


def load():
    return pd.read_parquet(PROC)


# --------------------------------------------------------------------------
def chart_airline_otp(df):
    elig = df[df.ARR_DEL15.notna()]
    otp = (elig.assign(ot=(elig.ARR_DEL15 == 0))
           .groupby("OP_UNIQUE_CARRIER").ot.mean().mul(100).sort_values())
    colors = [BLUE if c == "UA" else MUTE for c in otp.index]
    fig, ax = plt.subplots(figsize=(8, 5.2))
    ax.barh(otp.index, otp.values, color=colors)
    ind = (elig.ARR_DEL15 == 0).mean() * 100
    ax.axvline(ind, color=INK, lw=1, ls="--")
    ax.text(ind, -0.8, f"Industry {ind:.1f}%", color=INK, fontsize=8, ha="center")
    for y, v in enumerate(otp.values):
        ax.text(v - 1, y, f"{v:.1f}", va="center", ha="right",
                color="white", fontsize=8, fontweight="bold")
    ax.set_xlabel("On-time arrival rate (%)  ·  arrived < 15 min late")
    ax.set_title("On-Time Arrival Rate by Carrier — United highlighted", fontweight="bold")
    ax.grid(axis="y", visible=False)
    _save(fig, "01_airline_otp.png")


def chart_monthly_trend(df):
    elig = df[df.ARR_DEL15.notna()].copy()
    elig["ot"] = (elig.ARR_DEL15 == 0)
    ind = elig.groupby("MONTH").ot.mean().mul(100)
    ua = elig[elig.OP_UNIQUE_CARRIER == "UA"].groupby("MONTH").ot.mean().mul(100)
    months = ["Jan", "Feb", "Mar"]
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    ax.plot(months, ind.values, color=MUTE, lw=2.5, marker="o", ms=7, label="Industry (all carriers)")
    ax.plot(months, ua.values, color=BLUE, lw=2.5, marker="o", ms=7, label="United (UA)")
    for x, v in zip(months, ua.values):
        ax.text(x, v + 0.5, f"{v:.1f}", color=BLUE, fontsize=8, ha="center", fontweight="bold")
    ax.set_ylabel("On-time arrival rate (%)")
    ax.set_title("On-Time Arrival Rate Trend — Q1 2025", fontweight="bold")
    ax.legend(frameon=False, loc="lower right")
    _save(fig, "02_monthly_trend.png")


def chart_delay_causes(df):
    causes = {"CARRIER_DELAY": ("Carrier", BLUE),
              "LATE_AIRCRAFT_DELAY": ("Late aircraft", ORANGE),
              "NAS_DELAY": ("NAS", AQUA),
              "WEATHER_DELAY": ("Weather", YELLOW),
              "SECURITY_DELAY": ("Security", MAGENTA)}
    totals = {lbl: df[col].sum() for col, (lbl, _) in causes.items()}
    s = pd.Series(totals).sort_values(ascending=False)
    cmap = {lbl: c for _, (lbl, c) in causes.items()}
    tot = s.sum()
    fig, ax = plt.subplots(figsize=(7.8, 4.6))
    bars = ax.bar(s.index, s.values / 1e3, color=[cmap[l] for l in s.index])
    for b, v in zip(bars, s.values):
        ax.text(b.get_x() + b.get_width() / 2, v / 1e3, f"{v/tot*100:.0f}%",
                ha="center", va="bottom", color=INK, fontsize=9, fontweight="bold")
    ax.set_ylabel("Total delay minutes (thousands)")
    ax.set_title("Delay Minutes by Cause — all carriers, Q1 2025", fontweight="bold")
    ax.grid(axis="x", visible=False)
    _save(fig, "03_delay_causes.png")


def chart_dow(df):
    elig = df[df.ARR_DELAY.notna()]
    order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    avg = elig.groupby("DAY_NAME").ARR_DELAY.mean().reindex(order)
    colors = [BLUE if d in ("Thursday", "Friday", "Sunday") else MUTE for d in order]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar([d[:3] for d in order], avg.values, color=colors)
    ax.set_ylabel("Average arrival delay (min)")
    ax.set_title("Average Arrival Delay by Day of Week — peak-travel days highlighted",
                 fontweight="bold")
    ax.grid(axis="x", visible=False)
    _save(fig, "04_day_of_week.png")


def chart_dep_hour(df):
    elig = df[df.ARR_DELAY.notna() & df.DEP_HOUR.notna()]
    avg = elig.groupby("DEP_HOUR").ARR_DELAY.mean()
    avg = avg[(avg.index >= 5) & (avg.index <= 23)]
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    ax.plot(avg.index, avg.values, color=BLUE, lw=2.5, marker="o", ms=5)
    ax.fill_between(avg.index, avg.values, color=BLUE, alpha=0.08)
    ax.set_xlabel("Scheduled departure hour (local)")
    ax.set_ylabel("Average arrival delay (min)")
    ax.set_title("Delays Build Through the Day — late-aircraft cascade", fontweight="bold")
    ax.set_xticks(range(5, 24, 2))
    _save(fig, "05_departure_hour.png")


def chart_top_airports(df):
    elig = df[df.DEP_DELAY.notna()]
    vol = elig.groupby("ORIGIN").size()
    big = vol[vol >= 1000].index            # minimum-volume threshold
    rate = (elig[elig.ORIGIN.isin(big)]
            .assign(d15=(elig.DEP_DEL15 == 1))
            .groupby("ORIGIN").d15.mean().mul(100).sort_values(ascending=False).head(12))
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    ax.bar(rate.index, rate.values, color=BLUE)
    ax.set_ylabel("Departure delay rate (%)  ·  delayed ≥ 15 min")
    ax.set_title("Highest Departure-Delay Airports (≥1,000 departures)", fontweight="bold")
    ax.grid(axis="x", visible=False)
    plt.setp(ax.get_xticklabels(), rotation=0)
    _save(fig, "06_top_airports.png")


def chart_delay_distribution(df):
    d = df.ARR_DELAY.dropna()
    d = d[(d >= -40) & (d <= 180)]
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    ax.hist(d, bins=60, color=BLUE, alpha=0.85)
    ax.axvline(15, color=RED, lw=1.5, ls="--")
    ax.text(16, ax.get_ylim()[1] * 0.9, "15-min\nthreshold", color=RED, fontsize=8)
    ax.set_xlabel("Arrival delay (min)   ·   negative = early")
    ax.set_ylabel("Flights")
    ax.set_title("Distribution of Arrival Delays — all carriers", fontweight="bold")
    ax.grid(axis="x", visible=False)
    _save(fig, "07_delay_distribution.png")


def chart_ua_causes(df):
    ua = df[df.OP_UNIQUE_CARRIER == "UA"]
    causes = {"CARRIER_DELAY": ("Carrier", BLUE),
              "LATE_AIRCRAFT_DELAY": ("Late aircraft", ORANGE),
              "NAS_DELAY": ("NAS", AQUA),
              "WEATHER_DELAY": ("Weather", YELLOW),
              "SECURITY_DELAY": ("Security", MAGENTA)}
    ua_tot = {lbl: ua[col].sum() for col, (lbl, _) in causes.items()}
    ind_tot = {lbl: df[col].sum() for col, (lbl, _) in causes.items()}
    labels = list(ua_tot.keys())
    uapct = np.array([ua_tot[l] for l in labels]); uapct = uapct / uapct.sum() * 100
    inpct = np.array([ind_tot[l] for l in labels]); inpct = inpct / inpct.sum() * 100
    x = np.arange(len(labels)); w = 0.38
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    ax.bar(x - w/2, uapct, w, color=BLUE, label="United (UA)")
    ax.bar(x + w/2, inpct, w, color=MUTE, label="Industry")
    ax.set_xticks(x); ax.set_xticklabels(labels, rotation=0, fontsize=8)
    ax.set_ylabel("Share of delay minutes (%)")
    ax.set_title("Delay-Cause Mix: United vs Industry", fontweight="bold")
    ax.legend(frameon=False)
    ax.grid(axis="x", visible=False)
    _save(fig, "08_ua_vs_industry_causes.png")


def main():
    os.makedirs(OUT, exist_ok=True)
    df = load()
    print("Generating EDA charts:")
    chart_airline_otp(df)
    chart_monthly_trend(df)
    chart_delay_causes(df)
    chart_dow(df)
    chart_dep_hour(df)
    chart_top_airports(df)
    chart_delay_distribution(df)
    chart_ua_causes(df)
    print(f"\n8 charts -> {os.path.abspath(OUT)}")


if __name__ == "__main__":
    main()
