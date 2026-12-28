# VWAP Reclaim + First Pullback — Research Specification

Research-only hypothesis. No broker integration, order routing, or live/paper execution.

## Signal definition

- Build completed 5-minute bars from the supplied 1-minute contract-specific ES/NQ bars.
- RTH VWAP is causal cumulative typical-price `(H+L+C)/3` weighted by 1-minute volume.
- Reclaim: prior completed 5-minute close is at/below VWAP; current close is above VWAP.
- First pullback: after reclaim, the first 5-minute bar whose low comes within 0.15 ATR(14) of VWAP or EMA20 and closes back above the touched support.
- Turn: a subsequent 5-minute close above the prior 5-minute high and above VWAP.
- MACD: 12/26/9 histogram rising on the turn bar.
- Volume: turn-bar volume at least 80% of the mean of the prior three 5-minute bars.
- ADX veto: skip if ADX(14) is rising and -DI > +DI.
- Entry: next available 1-minute open after the completed turn bar, one tick adverse. Only enter when the raw open is above VWAP and no more than 0.75 ATR(14) above VWAP.
- Stop: one tick below the pullback low.
- Target: nearest of prior session high or 2σ upper VWAP band that is at least 2R from entry. Skip if neither qualifies.
- Exit: stop, target, 30-minute time stop, or RTH session end. Stop-first on ambiguous bars.
- Costs: $2.50 commission per side and one tick adverse slippage per market side. Target-limit exits receive no favorable slippage.
- One full-size contract; no concurrent position per contract/session.

## Preliminary results

| Instrument | Period | Trades | Net P&L | Win rate | Profit factor |
|---|---|---:|---:|---:|---:|
| ES | Development | 25 | $1,275 | 56.0% | 1.31 |
| ES | Validation | 9 | $330 | 55.6% | 1.21 |
| ES | Holdout | 11 | $232.50 | 54.5% | 1.10 |
| NQ | Development | 16 | $3,690 | 75.0% | 2.80 |
| NQ | Validation | 11 | -$6,260 | 27.3% | 0.21 |
| NQ | Holdout | 12 | $4,350 | 58.3% | 2.58 |

The period split is development Nov 2024–Dec 2025, validation Jan–Jun 2026, and holdout Jul–Oct 2026.

## Interpretation / limitations

- 537 turn signals were generated; only 84 became trades after entry-proximity and 2R-target feasibility filters.
- 56 trades exited by time stop, 27 by stop, and one at session end. There were no target exits.
- ES holdout is fragile: its best day contributed $1,057.50 against total holdout P&L of $232.50.
- NQ holdout is positive but follows a very poor validation period. Its 12 holdout trades are insufficient to establish an edge.
- These are small samples and the assumptions (0.15 ATR touch tolerance, 0.75 ATR entry cap, 80% volume threshold, 30-minute time stop) are not optimized.
- Minute OHLC bars cannot prove resting limit fill or queue priority. VWAP is bar-volume approximated.
- The first implementation uses weekday/RTH time filtering; CME holidays and early closes require calendar-aware handling.
- Treat results as exploratory only, not deployable trading performance.
