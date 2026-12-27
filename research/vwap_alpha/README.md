# VWAP Alpha Research — Phase 1

Research-only package. No broker connection, order routing or trading side effects.

## Phase 1 scope
- Causal RTH and Globex VWAP calculations.
- New York timezone session labels.
- Volume-weighted 1σ and 2σ bands.
- Local CSV, Parquet and Feather data inventory utility.
- No strategy signals or optimization yet.

## Local Windows data inventory
Run from the repository root:

    python -m research.vwap_alpha.data_audit --paths data --recursive --output app/reports/vwap_alpha/data_audit.json

Or pass explicit file paths:

    python -m research.vwap_alpha.data_audit --paths "D:\market-data\NQ_1m.parquet" "D:\market-data\ES_1m.parquet"

The audit reports actual timestamp coverage, rows, symbols, OHLCV columns, duplicate/null timestamps and observed bar-gap statistics. Market data is not uploaded.

## Calculation conventions
- RTH: 09:30 inclusive to 16:00 exclusive, New York local time.
- Provisional Globex label: Sunday 18:00 through Friday 17:00, excluding 17:00–18:00 maintenance.
- Globex trade date is the date on which the session's RTH session occurs.
- VWAP uses typical price (H+L+C)/3 times bar volume.
- Bands use cumulative volume-weighted population standard deviation.
- Only information available through the current bar is used.

## Limitations before strategy research
1. Session labels are provisional. Validate holidays, early closes and special CME hours against the exchange calendar.
2. Bar-based VWAP approximates trade-level VWAP.
3. Preserve actual contract identifiers and audit roll transitions.
4. The audit utility sees local files only when run on the user's computer.
5. Confirm whether Databento data is ohlcv-1m, trades or another schema.

## Next phase gate
Do not implement or optimize signals until local audit establishes NQ/ES symbol and contract coverage, first/last usable timestamps, one-minute completeness, duplicate rates, volume validity and continuous-versus-individual-contract status.
