"""
build_dashboard_data.py
=======================
Aggregates the cleaned Parquet into a compact JSON payload for the interactive
HTML dashboard (dashboard/index.html). Writes dashboard/data.js as
`window.DASH = {...}` so the dashboard works from a file:// path with no server.

Run:  python src/build_dashboard_data.py
"""

from __future__ import annotations
import json
import os
import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(__file__), "..")
PARQUET = os.path.join(ROOT, "data", "processed", "flights_clean.parquet")
OUT = os.path.join(ROOT, "dashboard", "data.js")

CAUSES = [("CARRIER_DELAY", "Carrier"), ("LATE_AIRCRAFT_DELAY", "Late aircraft"),
          ("NAS_DELAY", "NAS"), ("WEATHER_DELAY", "Weather"),
          ("SECURITY_DELAY", "Security")]
NAMES = {"UA": "United", "WN": "Southwest", "DL": "Delta", "AA": "American",
         "OO": "SkyWest", "B6": "JetBlue", "AS": "Alaska", "NK": "Spirit",
         "9E": "Endeavor", "YX": "Republic", "MQ": "Envoy", "F9": "Frontier",
         "G4": "Allegiant", "HA": "Hawaiian", "OH": "PSA", "QX": "Horizon",
         "YV": "Mesa", "ZW": "Air Wisconsin", "C5": "CommutAir", "G7": "GoJet",
         "PT": "Piedmont", "EV": "ExpressJet", "VX": "Virgin America",
         "9K": "Cape Air", "MH": "USA3000"}
UA_HUBS = {"EWR", "ORD", "DEN", "IAH", "SFO", "IAD", "LAX"}


def otp(g):
    e = g[g.ARR_DEL15.notna()]
    return round((e.ARR_DEL15 == 0).mean() * 100, 1) if len(e) else None


def main():
    df = pd.read_parquet(PARQUET)
    comp = df[(df.CANCELLED == 0) & (df.DIVERTED == 0)]
    elig = df[df.ARR_DEL15.notna()]
    valid = df[df.ARR_DELAY.notna()]

    D = {}

    # ---- headline KPIs ----
    ind_otp = round((elig.ARR_DEL15 == 0).mean() * 100, 1)
    ua = df[df.OP_UNIQUE_CARRIER == "UA"]
    ua_elig = ua[ua.ARR_DEL15.notna()]
    D["kpi"] = {
        "total": int(len(df)),
        "completed": int(len(comp)),
        "otp": ind_otp,
        "avgDelay": round(valid.ARR_DELAY.mean(), 1),
        "cancelRate": round((df.CANCELLED == 1).mean() * 100, 2),
        "divertRate": round((df.DIVERTED == 1).mean() * 100, 2),
        "uaOtp": round((ua_elig.ARR_DEL15 == 0).mean() * 100, 1),
        "uaVsInd": round((ua_elig.ARR_DEL15 == 0).mean() * 100 - ind_otp, 1),
    }

    # ---- airline OTP ----
    rows = []
    for c, g in elig.groupby("OP_UNIQUE_CARRIER"):
        rows.append({"carrier": c, "name": NAMES.get(c, c),
                     "otp": round((g.ARR_DEL15 == 0).mean() * 100, 1),
                     "isUA": c == "UA"})
    D["airlineOtp"] = sorted(rows, key=lambda r: -r["otp"])
    D["industryOtp"] = ind_otp

    # ---- monthly trend: UA vs industry ----
    months = ["January", "February", "March"]
    mt = {"months": ["Jan", "Feb", "Mar"], "industry": [], "united": []}
    for m in months:
        me = elig[elig.MONTH_NAME == m]
        mt["industry"].append(round((me.ARR_DEL15 == 0).mean() * 100, 1))
        mu = me[me.OP_UNIQUE_CARRIER == "UA"]
        mt["united"].append(round((mu.ARR_DEL15 == 0).mean() * 100, 1))
    D["monthlyTrend"] = mt

    # ---- origin departure-delay rate (>=1000) ----
    od = []
    for a, g in df[df.DEP_DEL15.notna()].groupby("ORIGIN"):
        if len(g) >= 1000:
            od.append({"airport": a, "rate": round((g.DEP_DEL15 == 1).mean() * 100, 1),
                       "isHub": a in UA_HUBS})
    D["originDelay"] = sorted(od, key=lambda r: -r["rate"])[:10]

    # ---- destination arrival-delay rate (>=1000) ----
    dd = []
    for a, g in elig.groupby("DEST"):
        if len(g) >= 1000:
            dd.append({"airport": a, "rate": round((g.ARR_DEL15 == 1).mean() * 100, 1)})
    D["destDelay"] = sorted(dd, key=lambda r: -r["rate"])[:10]

    # ---- United worst routes (>=80) ----
    ur = []
    for rte, g in ua.groupby("ROUTE"):
        if len(g) >= 80:
            ge = g[g.ARR_DELAY.notna()]
            ur.append({"route": rte, "flights": int(len(g)),
                       "avgDelay": round(ge.ARR_DELAY.mean(), 1),
                       "rate": round((g.ARR_DEL15 == 1).mean() * 100, 1)})
    D["uaRoutes"] = sorted(ur, key=lambda r: -r["avgDelay"])[:10]

    # ---- volume vs delay scatter (>=300) ----
    vd = []
    for rte, g in elig.groupby("ROUTE"):
        if len(g) >= 300:
            vd.append({"route": rte, "vol": int(len(g)),
                       "rate": round((g.ARR_DEL15 == 1).mean() * 100, 1)})
    D["volVsDelay"] = vd

    # ---- delay cause totals ----
    ct = [{"cause": lbl, "minutes": int(df[col].sum())} for col, lbl in CAUSES]
    tot = sum(c["minutes"] for c in ct)
    for c in ct:
        c["pct"] = round(c["minutes"] / tot * 100, 1)
    D["causeTotals"] = sorted(ct, key=lambda r: -r["minutes"])

    # ---- UA vs industry cause mix ----
    ua_cause = np.array([ua[col].sum() for col, _ in CAUSES], float)
    ind_cause = np.array([df[col].sum() for col, _ in CAUSES], float)
    D["uaVsIndCause"] = {
        "labels": [lbl for _, lbl in CAUSES],
        "ua": [round(x, 1) for x in (ua_cause / ua_cause.sum() * 100)],
        "ind": [round(x, 1) for x in (ind_cause / ind_cause.sum() * 100)],
    }

    # ---- monthly weather share ----
    ws = []
    for m in months:
        g = df[df.MONTH_NAME == m]
        causes_sum = sum(g[col].sum() for col, _ in CAUSES)
        ws.append({"month": m[:3],
                   "weatherPct": round(g["WEATHER_DELAY"].sum() / causes_sum * 100, 1)})
    D["weatherShare"] = ws

    # ---- departure time-block avg delay ----
    tb = []
    for blk, g in valid.groupby("DEP_TIME_BLK"):
        tb.append({"blk": blk, "avgDelay": round(g.ARR_DELAY.mean(), 1)})
    D["timeblock"] = sorted(tb, key=lambda r: r["blk"])

    # ---- day of week ----
    order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    dow = []
    for d in order:
        g = valid[valid.DAY_NAME == d]
        dow.append({"day": d[:3], "avgDelay": round(g.ARR_DELAY.mean(), 1)})
    D["dow"] = dow

    # ---- cancellation reasons ----
    rc = {"A": "Carrier", "B": "Weather", "C": "NAS", "D": "Security"}
    canc = df[df.CANCELLED == 1]
    cr = []
    vc = canc.CANCELLATION_CODE.value_counts()
    for code, n in vc.items():
        cr.append({"reason": rc.get(code, code), "count": int(n),
                   "pct": round(n / len(canc) * 100, 1)})
    D["cancelReasons"] = sorted(cr, key=lambda r: -r["count"])

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        f.write("window.DASH = " + json.dumps(D, indent=1) + ";\n")
    print(f"wrote {OUT}  ({os.path.getsize(OUT)/1024:.1f} KB)")


if __name__ == "__main__":
    main()
