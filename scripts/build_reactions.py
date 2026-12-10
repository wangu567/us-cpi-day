"""CPI-day price reactions from hourly prices (Dukascopy, UTC, bars by start time) -> data/cpi_reactions.csv
Usage: python scripts/build_reactions.py <folder with SYM_1h_*.csv.gz> <us_data_releases.csv>
Release = 08:30 New York time. Release bar = the UTC hour bar that contains it (starts 30 min before).
  release_hour = close of that bar vs its open; to_close = 21:00 UTC close (last bar of the UTC day) vs release-bar open;
  next_24h = close 24 bars after the release bar vs release-bar close."""
import sys, glob, numpy as np, pandas as pd
from pathlib import Path
src, rel = Path(sys.argv[1]), sys.argv[2]
OUT = Path(__file__).resolve().parents[1] / "data" / "cpi_reactions.csv"
dates = pd.read_csv(rel).query("release == 'CPI'")["date"]
out = []
for sym in ["USDJPY", "XAUUSD"]:
    px = pd.concat([pd.read_csv(f, parse_dates=["time"]) for f in sorted(glob.glob(str(src / f"{sym}_1h_*.csv.gz")))])
    px = px.drop_duplicates("time").set_index("time").sort_index()
    for d in dates:
        t = pd.Timestamp(f"{d} 08:30", tz="America/New_York").tz_convert("UTC").tz_localize(None).floor("h")
        if t not in px.index: continue
        i = px.index.get_loc(t)
        o, c = px.open.iloc[i], px.close.iloc[i]
        day = px.loc[t: t.normalize() + pd.Timedelta(hours=20)]
        nxt = px.close.iloc[i + 24] if i + 24 < len(px) else np.nan
        prior = px.iloc[max(0, i - 24 * 20): i]
        typical = (prior.high - prior.low)[prior.index.hour == t.hour].median()   # same clock hour, ~20 prior days
        out.append({"pair": sym, "date": d, "release_utc": t.strftime("%Y-%m-%d %H:%M"),
                    "release_hour_pct": (c / o - 1) * 100, "release_range_pct": (px.high.iloc[i] - px.low.iloc[i]) / o * 100,
                    "to_close_pct": (day.close.iloc[-1] / o - 1) * 100, "next_24h_pct": (nxt / c - 1) * 100,
                    "range_vs_normal": (px.high.iloc[i] - px.low.iloc[i]) / typical if typical else np.nan,
                    "price": o})
df = pd.DataFrame(out).round(4); df.to_csv(OUT, index=False)
print(OUT, df.groupby("pair").size().to_dict(), df.date.min(), df.date.max())
print(df.groupby("pair")[["release_hour_pct", "to_close_pct"]].apply(lambda g: g.abs().quantile([.5, .9])).round(2))
