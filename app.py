"""US CPI day: what each core print would mean for inflation, the Fed, USDJPY and gold.
Data in ./data is made by ./scripts (see README). Illustrations and history, not forecasts."""
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

DATA = Path(__file__).parent / "data"
st.set_page_config(page_title="US CPI day: soft, in line or hot", page_icon=":material/receipt_long:", layout="wide")

# Core m/m buckets: label, what it means for the Fed (judgment, written before the print)
BUCKETS = {
    "0.1 or less": ("Soft", "Cooling clearly. The Fed's 2 extra hikes look too many; the market would price fewer."),
    "0.2": ("In line, low", "About 2.4% a year. Consistent with the Fed's path; no change to the hike count."),
    "0.3": ("In line, high", "About 3.7% a year. Keeps the 2 hikes in play; the 'sticky' story survives."),
    "0.4 or more": ("Hot", "Over 4.8% a year. Hikes locked in; a third gets talked about."),
}
BUCKET_MM = {"0.1 or less": 0.1, "0.2": 0.2, "0.3": 0.3, "0.4 or more": 0.4}
DEFAULT_P = {"0.1 or less": 15, "0.2": 40, "0.3": 30, "0.4 or more": 15}
PAIRS = {"USDJPY": {"name": "USDJPY", "soft": "down (yen stronger)", "hot": "up, into the 162-163 lid", "spot": 161.09, "dec": 2},
         "XAUUSD": {"name": "Gold", "soft": "up", "hot": "down", "spot": 3789.0, "dec": 0}}


@st.cache_data
def load():
    idx = pd.read_csv(DATA / "cpi_sa.csv")
    idx["date"] = pd.to_datetime(idx["month"])
    idx = idx.set_index("date")[["headline", "core"]].asfreq("MS")
    missing = idx[idx.isna().any(axis=1)].index
    filled = np.exp(np.log(idx).interpolate())          # Oct 2025 never published: geometric midpoint
    mm = idx.pct_change(fill_method=None) * 100           # stays empty around the gap
    yoy = (filled / filled.shift(12) - 1) * 100
    ann3 = ((filled / filled.shift(3)) ** 4 - 1) * 100
    rx = pd.read_csv(DATA / "cpi_reactions.csv", parse_dates=["date"])
    return filled, mm, yoy, ann3, missing, rx


filled, mm, yoy, ann3, missing, rx = load()
last = filled.index[-1]
nxt = last + pd.DateOffset(months=1)

# ---------------- header ----------------
st.title("US CPI day: what a soft, in-line or hot print would mean", anchor=False)
st.caption(f"Latest BLS month: {last:%B %Y}. The next print covers {nxt:%B %Y}. "
           "Pick a core reading to see what it does to inflation, the Fed story, USDJPY and gold. History and illustration, not forecasts.")

with st.container(horizontal=True):
    st.metric("Core, last month", f"{mm.core.iloc[-1]:.2f}%", border=True, help="Month on month, seasonally adjusted. Markets watch this number most.")
    st.metric("Core, past year", f"{yoy.core.iloc[-1]:.1f}%", border=True)
    st.metric("Core, last 3 months a year", f"{ann3.core.iloc[-1]:.1f}%", border=True, help="3-month change, annualised: the freshest trend.")
    st.metric("Headline, past year", f"{yoy.headline.iloc[-1]:.1f}%", border=True)

# ---------------- scenario ----------------
with st.container(border=True):
    st.subheader(f"Pick the {nxt:%B} print", anchor=False)
    with st.container(horizontal=True, vertical_alignment="bottom"):
        core_mm = st.segmented_control("Core, month on month (%)", [0.0, 0.1, 0.2, 0.3, 0.4, 0.5], default=0.3, key="core_mm",
                                       format_func=lambda v: f"{v:.1f}")
        head_mm = st.number_input("Headline, month on month (%)", -1.0, 1.5, -0.1, 0.1, format="%.1f", key="head_mm")
    core_mm = 0.3 if core_mm is None else core_mm
    bucket = "0.1 or less" if core_mm <= 0.1 else "0.4 or more" if core_mm >= 0.4 else f"{core_mm:.1f}"

    new = filled.iloc[-1] * pd.Series({"core": 1 + core_mm / 100, "headline": 1 + head_mm / 100})
    y_core = (new.core / filled.core.loc[nxt - pd.DateOffset(years=1)] - 1) * 100
    y_head = (new.headline / filled.headline.loc[nxt - pd.DateOffset(years=1)] - 1) * 100
    a3 = ((new.core / filled.core.loc[nxt - pd.DateOffset(months=3)]) ** 4 - 1) * 100
    a6 = ((new.core / filled.core.loc[nxt - pd.DateOffset(months=6)]) ** 2 - 1) * 100

    with st.container(horizontal=True):
        st.metric("Core, past year", f"{y_core:.1f}%", f"{y_core - yoy.core.iloc[-1]:+.1f} pts", delta_color="inverse", border=True)
        st.metric("Core, 3 months a year", f"{a3:.1f}%", f"{a3 - ann3.core.iloc[-1]:+.1f} pts", delta_color="inverse", border=True)
        st.metric("Core, 6 months a year", f"{a6:.1f}%", border=True)
        st.metric("Headline, past year", f"{y_head:.1f}%", f"{y_head - yoy.headline.iloc[-1]:+.1f} pts", delta_color="inverse", border=True)
    name, story = BUCKETS[bucket]
    st.info(story, title=f"{name}: what it says to the Fed", icon=":material/account_balance:")

    left, right = st.columns(2)
    with left:
        bars = mm.loc["2023-01-01":, ["core"]].rename(columns={"core": "Core m/m"})
        bars.loc[nxt, "Core m/m"] = np.nan
        bars["Your pick"] = np.nan
        bars.loc[nxt, "Your pick"] = core_mm
        bars.index = bars.index.strftime("%Y-%m")
        src = bars.reset_index(names="month")
        st.echarts_chart({
            "title": {"text": "Core, month by month", "textStyle": {"fontSize": 14}},
            "legend": {"top": 0, "right": 0},
            "tooltip": {"trigger": "axis", "valueFormatter": "%.2f%%"},
            "grid": {"top": 45, "left": 45, "right": 15, "bottom": 30},
            "dataset": {"source": src},
            "xAxis": {"type": "category"},
            "yAxis": {"type": "value", "axisLabel": {"formatter": "{value}%"}},
            "series": [
                {"type": "bar", "name": "Core m/m", "stack": "a", "encode": {"x": "month", "y": "Core m/m"},
                 "markLine": {"symbol": "none", "silent": True, "data": [
                     {"yAxis": 0.165, "label": {"formatter": "2% a year", "position": "insideEndTop"}}]}},
                {"type": "bar", "name": "Your pick", "stack": "a", "encode": {"x": "month", "y": "Your pick"}},
            ],
        }, height=340, key="mm_chart",
            alt=f"Core prices rose {mm.core.iloc[-1]:.2f}% last month; a {core_mm:.1f}% print compares with the 0.165% a month that equals 2% a year.")
    with right:
        k = np.arange(1, 13)
        path_idx = filled.core.iloc[-1] * (1 + core_mm / 100) ** k
        dates = [last + pd.DateOffset(months=int(i)) for i in k]
        base = filled.core.reindex([d - pd.DateOffset(years=1) for d in dates]).to_numpy()
        base = np.where(np.isnan(base), path_idx / (1 + core_mm / 100) ** 12, base)
        path = pd.DataFrame({"date": dates, f"If every month is {core_mm:.1f}%": (path_idx / base - 1) * 100})
        histy = yoy.loc["2023-01-01":, ["core"]].rename(columns={"core": "Core, past year"}).reset_index(names="date")
        line = pd.concat([histy, path]).groupby("date", as_index=False).first()
        line["date"] = line["date"].dt.strftime("%Y-%m-%d")
        lab = f"If every month is {core_mm:.1f}%"
        end = path[lab].iloc[-1]
        st.echarts_chart({
            "title": {"text": "Core over the past year, and where it heads", "textStyle": {"fontSize": 14}},
            "legend": {"top": 0, "right": 0},
            "tooltip": {"trigger": "axis", "valueFormatter": "%.1f%%"},
            "grid": {"top": 45, "left": 45, "right": 15, "bottom": 30},
            "dataset": {"source": line},
            "xAxis": {"type": "time"},
            "yAxis": {"type": "value", "scale": True, "axisLabel": {"formatter": "{value}%"}},
            "series": [
                {"type": "line", "name": "Core, past year", "showSymbol": False, "encode": {"x": "date", "y": "Core, past year"},
                 "markLine": {"symbol": "none", "silent": True, "data": [{"yAxis": 2, "label": {"formatter": "Fed target 2%"}}]}},
                {"type": "line", "name": lab, "showSymbol": False, "encode": {"x": "date", "y": lab}, "lineStyle": {"type": "dashed"}},
            ],
        }, height=340, key="path_chart",
            alt=f"Core inflation is {yoy.core.iloc[-1]:.1f}%; if every month printed {core_mm:.1f}% it would be {end:.1f}% in a year.")

# ---------------- market ----------------
with st.container(border=True):
    st.subheader("How hard USDJPY and gold move on CPI day", anchor=False)
    st.caption("Size, not direction: from our own CPI days (hourly prices, 08:30 New York release). "
               "The textbook direction is shown, but the first hour's direction carried into the next 24 hours only about half the time.")
    with st.container(horizontal=True, vertical_alignment="bottom"):
        era = st.segmented_control("Period", ["All", "Since 2015", "Since 2024"], default="Since 2015", key="era")
        spot_j = st.number_input("USDJPY now", value=PAIRS["USDJPY"]["spot"], step=0.05, format="%.2f", key="spot_j")
        spot_g = st.number_input("Gold now", value=PAIRS["XAUUSD"]["spot"], step=1.0, format="%.0f", key="spot_g")
    start = {"All": "2000-01-01", "Since 2015": "2015-01-01", "Since 2024": "2024-01-01"}[era or "Since 2015"]
    r = rx[rx.date >= start]
    spots = {"USDJPY": spot_j, "XAUUSD": spot_g}

    rows = []
    for p, g in r.groupby("pair"):
        s, dec = spots[p], PAIRS[p]["dec"]
        same = (np.sign(g.release_hour_pct) == np.sign(g.next_24h_pct)).mean() * 100
        for col, label in [("release_hour_pct", "Release hour"), ("to_close_pct", "Release to 21:00 UTC")]:
            a = g[col].abs()
            rows.append({"Market": PAIRS[p]["name"], "Window": label, "CPI days": len(g),
                         "Typical (median)": f"{a.median():.2f}% = {a.median() / 100 * s:.{dec}f}",
                         "Big (top 10%)": f"{a.quantile(.9):.2f}% = {a.quantile(.9) / 100 * s:.{dec}f}",
                         "Biggest": f"{a.max():.2f}% ({g.loc[a.idxmax(), 'date']:%b %Y})",
                         "Next 24h same way": f"{same:.0f}%" if label == "Release hour" else ""})
    st.dataframe(pd.DataFrame(rows), hide_index=True,
                 alt="A typical CPI release hour moves USDJPY about 0.15% and gold about 0.3%; the biggest 10% of days move two to three times that.")

    probs = st.data_editor(
        pd.DataFrame({"Core print": list(BUCKETS), "What it is": [BUCKETS[b][0] for b in BUCKETS],
                      "Your chance %": [DEFAULT_P[b] for b in BUCKETS]}),
        hide_index=True, disabled=["Core print", "What it is"], key="probs",
        column_config={"Your chance %": st.column_config.NumberColumn(min_value=0, max_value=100, step=5)},
        alt="Your chances for each core print; they should add up to 100.")
    tot = probs["Your chance %"].sum()
    if abs(tot - 100) > 0.5:
        st.warning(f"Your chances add up to {tot:.0f}%, not 100%.", icon=":material/warning:")
    p_soft = probs.loc[probs["Core print"] == "0.1 or less", "Your chance %"].sum()
    p_hot = probs.loc[probs["Core print"] == "0.4 or more", "Your chance %"].sum()

    big = {p: g.release_hour_pct.abs().quantile(.9) for p, g in r.groupby("pair")}
    med = {p: g.release_hour_pct.abs().median() for p, g in r.groupby("pair")}
    scen = []
    for b in BUCKETS:
        sign = {"0.1 or less": -1, "0.2": -0.4, "0.3": 0.4, "0.4 or more": 1}[b]
        size = lambda p: (big[p] if abs(sign) == 1 else med[p]) / 100 * spots[p]
        scen.append({"Core print": b, "Chance": f"{probs.set_index('Core print').loc[b, 'Your chance %']:.0f}%",
                     "USDJPY first hour (textbook)": f"{spot_j + sign / abs(sign) * size('USDJPY'):.2f}",
                     "Gold first hour (textbook)": f"{spot_g - sign / abs(sign) * size('XAUUSD'):.0f}",
                     "Fed reading": BUCKETS[b][0]})
    st.dataframe(pd.DataFrame(scen), hide_index=True,
                 alt="Soft core: USDJPY lower and gold higher in the first hour; hot core: the opposite, by a big-day move.")
    st.caption("Soft and hot rows use a big-day move (top 10%); in-line rows use a typical move. Textbook direction: soft core = weaker dollar = "
               f"USDJPY {PAIRS['USDJPY']['soft']}, gold {PAIRS['XAUUSD']['soft']}; hot = USDJPY {PAIRS['USDJPY']['hot']}, gold {PAIRS['XAUUSD']['hot']}. "
               f"Your tails: {p_soft:.0f}% soft, {p_hot:.0f}% hot. Real days often break the textbook (positioning, what was priced, the lid).")

    pick = st.segmented_control("Show every CPI day for", ["USDJPY", "XAUUSD"], default="USDJPY", key="hist_pair",
                                format_func=lambda p: PAIRS[p]["name"])
    g = r[r.pair == (pick or "USDJPY")].copy()
    g["date"] = g["date"].dt.strftime("%Y-%m-%d")
    st.echarts_chart({
        "tooltip": {"trigger": "axis", "valueFormatter": "%.2f%%"},
        "legend": {"top": 0},
        "grid": {"top": 35, "left": 45, "right": 15, "bottom": 60},
        "dataset": {"source": g[["date", "release_hour_pct", "to_close_pct"]].rename(
            columns={"release_hour_pct": "Release hour", "to_close_pct": "Release to close"})},
        "xAxis": {"type": "category"},
        "yAxis": {"type": "value", "axisLabel": {"formatter": "{value}%"}},
        "dataZoom": [{"type": "inside"}, {"type": "slider"}],
        "series": [{"type": "bar", "name": "Release hour", "encode": {"x": "date", "y": "Release hour"}},
                   {"type": "bar", "name": "Release to close", "encode": {"x": "date", "y": "Release to close"}}],
    }, height=320, key="rx_chart",
        alt=f"{PAIRS[pick or 'USDJPY']['name']} on every CPI day: moves go both ways with no lasting tilt; a few days are much bigger than the rest.")

with st.expander("How this is built, and what it can't tell you", icon=":material/info:"):
    st.markdown(f"""
- **Inflation:** BLS CPI-U, seasonally adjusted (all items CUSR0000SA0, core CUSR0000SA0L1E). The October 2025 index was never published
  (shutdown); it is filled as the midpoint, so changes that span it are estimates. Your pick is applied to the {last:%B %Y} index.
- **'If every month is…':** repeats your pick for 12 months; the past-year line moves with what drops out from a year earlier (base effects).
- **Fed reading:** a plain-language judgment of each core bucket written before the print, not a model.
- **Market moves:** hourly Dukascopy prices on {rx.date.nunique()} CPI release days ({rx.date.min():%Y}-{rx.date.max():%Y}; gold from 2015).
  Release hour = the UTC hour bar containing 08:30 New York (it starts 30 minutes earlier). Prices are percentages turned into price at your spot.
- **No edge claimed:** Macro Lens tests found the first reaction does not forecast the next 1-5 days, and fading it fails too. Use this to size
  the risk and to wait for the first hour to clear, not as a signal. Education, not investment advice.
""")
