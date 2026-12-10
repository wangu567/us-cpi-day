# US CPI day: soft, in line or hot

Streamlit app for US CPI release days. Pick a core month-on-month reading and see:
- what it does to core and headline inflation (past year, 3- and 6-month annualised) and where core heads if every month repeats it;
- what it says to the Fed (plain-language judgment per bucket);
- how hard USDJPY and gold move on CPI days (own hourly history), in price at today's spot, with your scenario chances.

History and illustration, not forecasts. Education, not investment advice.

## Run
```
pip install -r requirements.txt
streamlit run app.py
```

## Data and how to rebuild it (after each CPI release)
- `python scripts/fetch_bls_sa.py` -> `data/cpi_sa.csv` (BLS CPI-U seasonally adjusted, CUSR0000SA0 + CUSR0000SA0L1E, public API v1, no key).
- `python scripts/build_reactions.py <folder with SYM_1h_*.csv.gz> <us_data_releases.csv>` -> `data/cpi_reactions.csv`
  (hourly Dukascopy prices; CPI dates from ALFRED). Release hour = the UTC hour bar containing 08:30 New York.

The October 2025 CPI was never published (shutdown); it is filled as the geometric midpoint.
