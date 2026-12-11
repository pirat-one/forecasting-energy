"""Tests for src/data/quality.py. Synthetic data only."""

import numpy as np
import pandas as pd

from src.data import quality


def hourly(start: str, end: str) -> pd.DatetimeIndex:
    """UTC hours from local start (inclusive) to local end (exclusive)."""
    return pd.date_range(
        pd.Timestamp(start, tz="Europe/Berlin").tz_convert("UTC"),
        pd.Timestamp(end, tz="Europe/Berlin").tz_convert("UTC"),
        freq="h",
        inclusive="left",
    )


def test_missing_hours_finds_the_removed_hour() -> None:
    index = hourly("2024-01-01", "2024-01-02")
    end = pd.Timestamp("2024-01-02", tz="Europe/Berlin").tz_convert("UTC")
    missing = quality.missing_hours(index.drop(index[5]), index[0], end)
    assert list(missing) == [index[5]]


def test_local_hours_per_day_shows_dst_days() -> None:
    spring = quality.local_hours_per_day(hourly("2024-03-30", "2024-04-02"))
    autumn = quality.local_hours_per_day(hourly("2024-10-26", "2024-10-29"))
    assert list(spring) == [24, 23, 24]
    assert list(autumn) == [24, 25, 24]


def test_flat_run_hours_counts_only_long_runs() -> None:
    values = pd.Series([1.0, 2.0, 2.0, 2.0, 2.0, 3.0, 4.0, 4.0])
    assert quality.flat_run_hours(values, min_hours=4) == 4
    assert quality.flat_run_hours(values, min_hours=2) == 6


def test_seasonal_residual_is_zero_for_a_repeating_week() -> None:
    index = hourly("2024-01-01", "2024-01-29")  # 4 full weeks in one month
    weekly_pattern = np.tile(np.arange(168, dtype=float), 4)
    residual = quality.seasonal_residual(pd.Series(weekly_pattern, index=index))
    assert np.allclose(residual, 0.0)


def test_flag_outliers_iqr_flags_only_the_extreme_value() -> None:
    residual = pd.Series([0.0, 1.0, -1.0, 0.5, -0.5, 0.2, -0.2, -20.0])
    flags = quality.flag_outliers_iqr(residual, k=3.0)
    assert flags.tolist() == [False] * 7 + [True]
