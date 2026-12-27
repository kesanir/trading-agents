"""Causal RTH and Globex VWAP features for one-minute futures bars."""
from __future__ import annotations
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd

ET = ZoneInfo("America/New_York")
REQUIRED = {"high", "low", "close", "volume"}

def _timestamp_series(frame: pd.DataFrame, timestamp_col: str) -> pd.Series:
    if timestamp_col in frame.columns:
        values = pd.to_datetime(frame[timestamp_col], errors="raise", utc=True)
    elif isinstance(frame.index, pd.DatetimeIndex):
        values = pd.to_datetime(frame.index, utc=True)
    else:
        raise ValueError(f"Provide a timezone-aware DatetimeIndex or '{timestamp_col}' column")
    return pd.Series(values.to_numpy(), index=frame.index)

def _session_labels(ts_utc: pd.Series) -> tuple[pd.Series, pd.Series]:
    local = ts_utc.dt.tz_convert(ET)
    dates = local.dt.strftime("%Y-%m-%d")
    minutes = local.dt.hour * 60 + local.dt.minute
    weekdays = local.dt.weekday
    rth_valid = weekdays.lt(5) & minutes.ge(570) & minutes.lt(960)
    rth_id = dates.where(rth_valid)

    after_open = minutes.ge(1080)
    before_break = minutes.lt(1020)
    globex_date = local.dt.date.copy()
    next_date = (local + pd.Timedelta(days=1)).dt.date
    globex_date = globex_date.where(~after_open, next_date)
    globex_weekday = pd.Series(pd.to_datetime(globex_date).dt.weekday.to_numpy(), index=ts_utc.index)
    globex_valid = ((after_open & ((weekdays < 4) | (weekdays == 6)))
                    | (before_break & weekdays.lt(5)))
    globex_valid &= globex_weekday.lt(5)
    globex_id = pd.Series(globex_date, index=ts_utc.index).astype("string").where(globex_valid)
    return rth_id, globex_id

def _group_vwap(typical: pd.Series, volume: pd.Series, session_id: pd.Series,
                instrument: pd.Series | None = None):
    valid = session_id.notna() & volume.gt(0)
    pv = (typical * volume).where(valid)
    vol = volume.where(valid)
    keys = [instrument, session_id] if instrument is not None else session_id
    cumulative_pv = pv.groupby(keys, sort=False).cumsum()
    cumulative_vol = vol.groupby(keys, sort=False).cumsum()
    vwap = cumulative_pv / cumulative_vol
    # E[x^2] - E[x]^2 is the causal weighted population variance.
    # Using (x - current_vwap)^2 per historical bar would be incorrect because
    # each prior observation's center changes as new bars arrive.
    px2 = (typical.pow(2) * volume).where(valid)
    cumulative_px2 = px2.groupby(session_id, sort=False).cumsum()
    variance = cumulative_px2 / cumulative_vol - vwap.pow(2)
    sigma = np.sqrt(variance.clip(lower=0))
    return vwap, sigma

def calculate_vwap_features(bars: pd.DataFrame, *, timestamp_col: str = "timestamp") -> pd.DataFrame:
    """Add causal RTH/Globex VWAP and volume-weighted 1σ/2σ bands."""
    if bars.empty:
        raise ValueError("Input bars are empty")
    out = bars.copy()
    out = out.rename(columns={c: str(c).lower() for c in out.columns})
    missing = REQUIRED - set(out.columns)
    if missing:
        raise ValueError(f"Missing required OHLCV columns: {sorted(missing)}")
    ts = _timestamp_series(out, timestamp_col)
    if ts.isna().any():
        raise ValueError("Timestamps contain null values")
    for col in ("high", "low", "close", "volume"):
        out[col] = pd.to_numeric(out[col], errors="raise")
    if (out["volume"] < 0).any():
        raise ValueError("Volume cannot be negative")
    if not np.isfinite(out[["high", "low", "close", "volume"]].to_numpy()).all():
        raise ValueError("OHLCV contains non-finite values")
    typical = (out["high"] + out["low"] + out["close"]) / 3.0
    rth_id, globex_id = _session_labels(ts)
    out["rth_session_id"], out["globex_session_id"] = rth_id, globex_id
    instrument_col = next((c for c in ("ticker", "symbol", "instrument_id") if c in out.columns), None)
    instrument = out[instrument_col].astype("string") if instrument_col else None
    # Never blend separate futures contracts when a file contains multiple tickers.
    out["rth_vwap"], out["rth_sigma"] = _group_vwap(typical, out["volume"], rth_id, instrument)
    out["globex_vwap"], out["globex_sigma"] = _group_vwap(typical, out["volume"], globex_id, instrument)
    for anchor in ("rth", "globex"):
        vwap, sigma = out[f"{anchor}_vwap"], out[f"{anchor}_sigma"]
        out[f"{anchor}_upper_1sigma"] = vwap + sigma
        out[f"{anchor}_lower_1sigma"] = vwap - sigma
        out[f"{anchor}_upper_2sigma"] = vwap + 2.0 * sigma
        out[f"{anchor}_lower_2sigma"] = vwap - 2.0 * sigma
    return out
