"""Tests for src/models/baselines: cut-off compliance and the source-hour rules. No network."""

import pandas as pd
import pytest

from src.features import availability
from src.models import baselines


def local(text: str) -> pd.Timestamp:
    return pd.Timestamp(text, tz="Europe/Berlin").tz_convert("UTC")


# All hours 2019-2025, including every DST day.
ALL_TARGETS = pd.date_range(local("2019-01-08"), local("2026-01-01"), freq="h", inclusive="left")


def is_known(rule, target: pd.DatetimeIndex) -> pd.Series:
    source = rule(target)
    return pd.Series(availability.known_at("load_mw", source) <= availability.cutoff(target))


@pytest.mark.parametrize(
    "name", [n for n, (_, deployable) in baselines.BASELINES.items() if deployable]
)
def test_deployable_baselines_use_only_load_known_at_the_cutoff(name: str) -> None:
    rule, _ = baselines.BASELINES[name]
    assert is_known(rule, ALL_TARGETS).all()


def test_lag_48h_diagnostic_is_known_at_the_cutoff() -> None:
    rule, _ = baselines.DIAGNOSTICS["lag_48h"]
    assert is_known(rule, ALL_TARGETS).all()


def test_oracle_lag_24h_is_flagged_and_really_breaks_the_cutoff() -> None:
    rule, deployable = baselines.BASELINES["oracle_lag_24h"]
    assert not deployable
    known = is_known(rule, ALL_TARGETS)
    # Load of 00:00-08:00 on D-1 is published by 12:00; later hours of D-1 are not.
    # (Hours counted in UTC, so the 25-hour day shifts the boundary by one hour.)
    hour = ALL_TARGETS.tz_convert("Europe/Berlin").hour
    assert known[hour <= 7].all()
    assert not known[hour >= 10].any()


def test_flat_naive_copies_08_00_of_the_day_before_also_on_dst_day() -> None:
    # 2024-03-31 is the 23-hour day; both of its hours copy 08:00 local on 2024-03-30.
    target = pd.DatetimeIndex([local("2024-03-31 00:00"), local("2024-03-31 23:00")])
    assert list(baselines.flat_naive_source(target)) == [local("2024-03-30 08:00")] * 2


def test_similar_day_uses_48h_midweek_and_168h_otherwise() -> None:
    # Monday 2024-06-10 to Sunday 2024-06-16, at 15:00 local.
    days = pd.date_range("2024-06-10 15:00", periods=7, freq="D", tz="Europe/Berlin")
    target = days.tz_convert("UTC")
    lag_hours = (target - baselines.similar_day_source(target)) / pd.Timedelta(hours=1)
    assert list(lag_hours) == [168, 168, 48, 48, 48, 168, 168]


def test_forecast_copies_the_source_value_to_the_target_hour() -> None:
    index = pd.date_range("2024-01-01", periods=200, freq="h", tz="UTC")
    load = pd.Series(range(200), index=index, dtype=float, name="load_mw")
    result = baselines.forecasts(load)
    assert result["seasonal_naive_168h"].iloc[199] == 199 - 168
    assert result["seasonal_naive_168h"].iloc[:168].isna().all()


def test_scales_split_at_the_given_window_start() -> None:
    # Piecewise-constant load: copies are exact except across the level step.
    index = pd.date_range("2024-11-01", "2025-03-01", freq="h", tz="UTC", inclusive="left")
    load = pd.Series(1.0, index=index)
    load[load.index >= pd.Timestamp("2025-01-01", tz="UTC")] = 2.0  # level step at the split
    rmae_scale, mase_scale = baselines.scales(load, pd.Timestamp("2025-01-15", tz="UTC"))
    assert rmae_scale == 0.0  # window starts > 168 h after the step: copies are exact
    assert mase_scale > 0.0  # the step falls before the window start
