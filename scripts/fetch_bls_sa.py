"""Fetch BLS CPI-U seasonally adjusted, all items + core, 2005-now (public API v1, no key). -> data/cpi_sa.csv"""
import json, sys, time, requests, pandas as pd
from pathlib import Path
OUT = Path(__file__).resolve().parents[1] / "data" / "cpi_sa.csv"
SER = {"CUSR0000SA0": "headline", "CUSR0000SA0L1E": "core"}
rows = []
for a, b in [(2005, 2014), (2015, 2024), (2025, 2026)]:
    r = requests.post("https://api.bls.gov/publicAPI/v1/timeseries/data/",
                      json={"seriesid": list(SER), "startyear": str(a), "endyear": str(b)}, timeout=60).json()
    if r.get("status") != "REQUEST_SUCCEEDED": sys.exit(f"BLS error: {r.get('message')}")
    for s in r["Results"]["series"]:
        for d in s["data"]:
            if d["period"].startswith("M") and d["period"] != "M13" and d["value"] not in ("-", ""):
                rows.append({"month": f"{d['year']}-{d['period'][1:]}", "series": SER[s["seriesID"]], "index": float(d["value"])})
    time.sleep(1)
df = pd.DataFrame(rows).pivot_table(index="month", columns="series", values="index").sort_index()
df.to_csv(OUT); print(OUT, len(df), df.tail(3))
