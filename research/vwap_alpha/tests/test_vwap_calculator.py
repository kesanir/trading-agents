from __future__ import annotations
import pandas as pd
import pytest
from research.vwap_alpha.vwap_calculator import calculate_vwap_features

def bars(times, prices, volumes):
    idx = pd.to_datetime(times, utc=True)
    return pd.DataFrame({"high": [p + 1 for p in prices], "low": [p - 1 for p in prices],
                         "close": prices, "volume": volumes}, index=idx)

def test_rth_vwap_resets_each_session():
    frame = bars(["2026-12-21 14:30:00", "2026-12-21 14:31:00", "2026-12-22 14:30:00"], [100,102,200], [1,1,1])
    result = calculate_vwap_features(frame)
    assert result["rth_vwap"].iloc[0] == pytest.approx(100)
    assert result["rth_vwap"].iloc[1] == pytest.approx(101)
    assert result["rth_vwap"].iloc[2] == pytest.approx(200)

def test_globex_vwap_includes_evening_and_next_morning():
    frame = bars(["2026-12-20 23:00:00", "2026-12-21 14:30:00"], [100,102], [1,1])
    result = calculate_vwap_features(frame)
    assert result["globex_vwap"].iloc[0] == pytest.approx(100)
    assert result["globex_vwap"].iloc[1] == pytest.approx(101)

def test_maintenance_break_is_not_in_globex_session():
    frame = bars(["2026-12-21 22:00:00"], [100], [1])
    result = calculate_vwap_features(frame)
    assert pd.isna(result["globex_vwap"].iloc[0])

def test_negative_volume_rejected():
    frame = bars(["2026-12-21 14:30:00"], [100], [-1])
    with pytest.raises(ValueError, match="Volume cannot be negative"):
        calculate_vwap_features(frame)

def test_zero_volume_does_not_create_vwap():
    frame = bars(["2026-12-21 14:30:00"], [100], [0])
    result = calculate_vwap_features(frame)
    assert pd.isna(result["rth_vwap"].iloc[0])

def test_weighted_population_sigma_is_causal_and_correct():
    frame = bars(["2026-12-21 14:30:00", "2026-12-21 14:31:00"], [100, 102], [1, 1])
    result = calculate_vwap_features(frame)
    assert result["rth_vwap"].iloc[1] == pytest.approx(101)
    assert result["rth_sigma"].iloc[1] == pytest.approx(1.0)
    assert result["rth_upper_2sigma"].iloc[1] == pytest.approx(103.0)

def test_globex_vwap_resets_on_next_trade_date():
    frame = bars(["2026-12-21 14:30:00", "2026-12-21 23:00:00"], [100, 200], [1, 1])
    result = calculate_vwap_features(frame)
    assert result["globex_vwap"].iloc[0] == pytest.approx(100)
    assert result["globex_vwap"].iloc[1] == pytest.approx(200)


def test_multiple_contracts_are_never_blended():
    frame = bars(["2026-12-21 14:30:00", "2026-12-21 14:30:00"], [100, 200], [1, 1])
    frame["ticker"] = ["NQH7", "NQM7"]
    result = calculate_vwap_features(frame)
    assert result["rth_vwap"].tolist() == pytest.approx([100, 200])
    assert result["globex_vwap"].isna().all()
