"""Tests for src/features: availability rules, lags, calendar and holidays. No network."""

from pathlib import Path

import pandas as pd
import pytest

from src.features import availability, calendar, lags


def hourly(start: str, end: str) -> pd.DatetimeIndex:
    """UTC hours from local start (inclusive) to local end (exclusive)."""
    return pd.date_range(
        pd.Timestamp(start, tz="Europe/Berlin").tz_convert("UTC"),
        pd.Timestamp(end, tz="Europe/Berlin").tz_convert("UTC"),
        freq="h",
        inclusive="left",
    )


def local(text: str) -> pd.Timestamp:
    return pd.Timestamp(text, tz="Europe/Berlin").tz_convert("UTC")


ALL_TARGETS = hourly("2019-01-08", "2026-01-01")


def test_cutoff_is_noon_local_on_the_day_before_also_across_dst() -> None:
    targets = pd.DatetimeIndex([local("2024-03-31 05:00"), local("2024-04-01 00:00")])
    expected = [local("2024-03-30 12:00"), local("2024-03-31 12:00")]
    assert list(availability.cutoff(targets)) == expected


def test_price_of_day_d_is_known_at_13_on_d_minus_1() -> None:
    source = pd.DatetimeIndex([local("2024-06-10 15:00")])
    assert availability.known_at("price_eur_mwh", source)[0] == local("2024-06-09 13:00")


def test_load_lags_from_40_hours_are_known_for_every_target_hour() -> None:
    # Newest known load at 12:00 on D-1 is 08:00; the last hour of a 25-hour day needs 40 h.
    assert availability.lag_is_known("load_mw", 40, ALL_TARGETS)
    assert not availability.lag_is_known("load_mw", 39, ALL_TARGETS)
    for lag in lags.LOAD_LAGS_HOURS:
        assert availability.lag_is_known("load_mw", lag, ALL_TARGETS)


def test_price_of_the_day_before_is_known_but_forecasts_of_day_d_are_not() -> None:
    # 24 UTC hours before the last hour of a 25-hour day is 00:00 of day D itself: not known.
    autumn_dst_day = (
        ALL_TARGETS.tz_convert("Europe/Berlin")
        .normalize()
        .map(lambda day: day.month == 10 and day.dayofweek == 6 and day.day > 24)
    )
    assert availability.lag_is_known("price_eur_mwh", 24, ALL_TARGETS[~autumn_dst_day])
    assert not availability.lag_is_known("price_eur_mwh", 24, ALL_TARGETS)
    assert availability.lag_is_known("price_eur_mwh", 25, ALL_TARGETS)
    assert not availability.lag_is_known("price_eur_mwh", 12, ALL_TARGETS)
    # Published at 18:00 on D-1, after the cut-off: the open issue of Part 2 (ADR 0003).
    assert not availability.lag_is_known("wind_onshore_forecast_mw", 0, ALL_TARGETS)


def test_unknown_column_has_no_rule() -> None:
    with pytest.raises(KeyError):
        availability.known_at("temperature_c", ALL_TARGETS[:1])


def test_lag_features_shift_by_hours_and_reject_unsafe_lags() -> None:
    index = hourly("2024-01-01", "2024-01-15")
    load = pd.Series(range(len(index)), index=index, dtype="float64", name="load_mw")
    features = lags.lag_features(load, (48,))
    assert features["load_mw_lag_48h"].iloc[100] == 52.0
    with pytest.raises(ValueError):
        lags.lag_features(load, (24,))


def test_level_feature_uses_only_load_known_at_the_cutoff() -> None:
    # The newest source hour is published exactly at the cut-off, also on DST days.
    newest = lags.level_source(ALL_TARGETS)
    assert (availability.known_at("load_mw", newest) <= availability.cutoff(ALL_TARGETS)).all()


def test_level_feature_is_the_mean_of_the_168_hours_up_to_08_00_of_d_minus_1() -> None:
    index = hourly("2024-01-01", "2024-01-20")
    load = pd.Series(range(len(index)), index=index, dtype="float64", name="load_mw")
    level = lags.level_feature(load)
    target = local("2024-01-15 17:00")
    newest = load.index.get_loc(local("2024-01-14 08:00"))
    assert level[target] == load.iloc[newest - 167 : newest + 1].mean()
    day = level[(level.index >= local("2024-01-15")) & (level.index < local("2024-01-16"))]
    assert day.nunique() == 1
    assert level.name == "load_mw_mean_168h"


def test_calendar_features_follow_the_local_clock_on_dst_day() -> None:
    features = calendar.calendar_features(hourly("2024-03-31", "2024-04-01"))
    assert len(features) == 23
    assert 2 not in set(features["hour"])
    assert set(features["is_weekend"]) == {1}


def test_holiday_features_national_regional_bridge_and_christmas() -> None:
    days = pd.DatetimeIndex(["2024-05-09", "2024-05-10", "2024-05-30", "2024-12-23", "2024-07-03"])
    features = calendar.daily_holiday_features(days)
    ascension, bridge, corpus_christi, christmas, ordinary = features.to_dict("records")
    assert ascension["is_national_holiday"] == 1 and ascension["holiday_pop_share"] == 1.0
    assert bridge["bridge_day_pop_share"] == 1.0 and bridge["holiday_pop_share"] == 0.0
    assert corpus_christi["is_national_holiday"] == 0
    assert 0.5 < corpus_christi["holiday_pop_share"] < 0.8
    assert christmas["is_christmas_period"] == 1
    assert sum(ordinary.values()) == 0


def test_sample_week_contains_the_23_hour_day() -> None:
    sample = pd.read_csv(Path("data/sample/features_load_sample.csv"), index_col=0)
    index = pd.DatetimeIndex(pd.to_datetime(sample.index, utc=True))
    assert len(sample) == 167
    assert sample["load_mw"].notna().all()
    assert list(index.tz_convert("Europe/Berlin").day.value_counts().sort_index()) == [
        24,
        24,
        24,
        24,
        24,
        24,
        23,
    ]
