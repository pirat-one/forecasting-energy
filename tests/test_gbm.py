"""Tests for src/models/gbm: diff target, parameter choice, no leakage of scored years."""

import numpy as np
import pandas as pd

from src.models import gbm


def local(text: str) -> pd.Timestamp:
    return pd.Timestamp(text, tz="Europe/Berlin").tz_convert("UTC")


def synthetic_features() -> pd.DataFrame:
    """Hourly frame with all model columns, 2021-07 to 2024 (scored years 2023, 2024)."""
    index = pd.date_range(local("2021-07-01"), local("2025-01-01"), freq="h", inclusive="left")
    local_index = index.tz_convert("Europe/Berlin")
    rng = np.random.default_rng(0)
    frame = pd.DataFrame(index=index)
    frame["hour"] = local_index.hour
    frame["day_of_week"] = local_index.dayofweek
    frame["day_of_year"] = local_index.dayofyear
    for column in ["is_national_holiday", "is_christmas_period"]:
        frame[column] = False
    for column in ["holiday_pop_share", "bridge_day_pop_share"]:
        frame[column] = 0.0
    frame["load_mw_mean_168h"] = 50_000.0
    frame["load_mw"] = 50_000 + 5_000 * np.sin(frame["hour"] / 24 * 2 * np.pi)
    frame["load_mw"] += rng.normal(0, 200, len(index))
    frame["load_mw_lag_48h"] = frame["load_mw"].shift(48)
    frame["load_mw_lag_168h"] = frame["load_mw"].shift(168)
    return frame.dropna()


def test_diff_target_removes_the_level_from_target_and_lags() -> None:
    features = synthetic_features().head(500)
    x_raw, y_raw = gbm.model_inputs(features, "raw")
    x_diff, y_diff = gbm.model_inputs(features, "diff")
    assert gbm.LEVEL in x_raw.columns and gbm.LEVEL not in x_diff.columns
    level = features[gbm.LEVEL]
    np.testing.assert_allclose(y_diff + level, y_raw)
    np.testing.assert_allclose(x_diff[gbm.LAGS].add(level, axis=0), x_raw[gbm.LAGS])


def test_default_setting_keeps_default_params_and_tuned_picks_from_the_grid() -> None:
    features = synthetic_features().head(3000)
    x, y = gbm.model_inputs(features, "raw")
    valid = pd.Series(np.arange(len(x)) >= 2500, index=x.index)
    default = gbm.select_params(x, y, valid, "default")
    assert {key: default[key] for key in gbm.DEFAULT_PARAMS} == gbm.DEFAULT_PARAMS
    tuned = gbm.select_params(x, y, valid, "tuned")
    assert all(tuned[key] in values for key, values in gbm.GRID.items())
    assert tuned["valid_mae_mw"] <= default["valid_mae_mw"]  # the grid contains the defaults


def test_scored_years_do_not_influence_their_own_forecast() -> None:
    features = synthetic_features()
    forecast, _, _ = gbm.run_variant(features, "diff", "default")
    scored = features.index >= local("2023-01-01")
    assert forecast.index.equals(features.index[scored])
    # Change the load of 31 Dec 2022 after 08:00 and of all of 2023 and 2024. The 2023
    # forecast must not change: those hours are not known at the cut-off of 1 Jan 2023.
    changed = features.copy()
    changed.loc[changed.index > local("2022-12-31 08:00"), "load_mw"] += 10_000
    forecast_changed, _, _ = gbm.run_variant(changed, "diff", "default")
    in_2023 = forecast.index < local("2024-01-01")
    np.testing.assert_allclose(forecast[in_2023], forecast_changed[in_2023])
