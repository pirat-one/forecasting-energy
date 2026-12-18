"""Tests for src/models/linear: training cut, design matrix, per-hour fit. No network."""

import numpy as np
import pandas as pd

from src.features import availability
from src.models import linear


def local(text: str) -> pd.Timestamp:
    return pd.Timestamp(text, tz="Europe/Berlin").tz_convert("UTC")


INDEX = pd.date_range(local("2022-12-01"), local("2023-01-10"), freq="h", inclusive="left")


def test_training_rows_are_known_at_the_cutoff_of_the_first_scored_day() -> None:
    start = local("2023-01-01")
    train = linear.train_mask(INDEX, start)
    first_cutoff = availability.cutoff(pd.DatetimeIndex([start]))[0]
    assert (availability.known_at("load_mw", INDEX[train]) <= first_cutoff).all()
    # The newest training hour is 08:00 on 31 Dec: later hours of 31 Dec are not known yet.
    assert INDEX[train].max() == local("2022-12-31 08:00")


def test_design_matrix_has_six_weekday_dummies_with_monday_as_base() -> None:
    features = pd.DataFrame(
        {"day_of_week": INDEX.tz_convert("Europe/Berlin").dayofweek, "a": 1.0}, index=INDEX
    )
    x = linear.design_matrix(features, ["a"])
    assert list(x.columns) == ["a", "dow_1", "dow_2", "dow_3", "dow_4", "dow_5", "dow_6"]
    monday = INDEX.tz_convert("Europe/Berlin").dayofweek == 0
    assert (x.loc[monday, "dow_1":"dow_6"] == 0).all().all()


def test_fit_predict_learns_a_separate_model_per_hour() -> None:
    rng = np.random.default_rng(0)
    hours = pd.Series(INDEX.tz_convert("Europe/Berlin").hour, index=INDEX)
    x = pd.DataFrame({"a": rng.normal(size=len(INDEX))}, index=INDEX)
    y = x["a"] * (hours + 1) + 10.0  # slope differs by hour
    scored = pd.Series(INDEX >= local("2023-01-01"), index=INDEX)
    forecast, coefficients = linear.fit_predict(x, y, hours, ~scored, scored)
    assert forecast.index.equals(INDEX[scored])
    np.testing.assert_allclose(forecast, y[scored], atol=1e-6)
    np.testing.assert_allclose(coefficients["a"], np.arange(1, 25), atol=1e-6)


def test_diff_variant_adds_the_level_back() -> None:
    rng = np.random.default_rng(1)
    local_index = INDEX.tz_convert("Europe/Berlin")
    features = pd.DataFrame(index=INDEX)
    features["hour"], features["day_of_week"] = local_index.hour, local_index.dayofweek
    for column in linear.CONTROL_FEATURES:
        features[column] = 0.0
    features["load_mw_mean_168h"] = rng.normal(50_000, 3_000, len(INDEX))
    features["load_mw_lag_168h"] = features["load_mw_mean_168h"] + rng.normal(0, 500, len(INDEX))
    # Load = level + 0.8 * (lag 168 h - level): exact in the diff form.
    lag_gap = features["load_mw_lag_168h"] - features["load_mw_mean_168h"]
    features["load_mw"] = features["load_mw_mean_168h"] + 0.8 * lag_gap
    scored = pd.Series(INDEX >= local("2023-01-01"), index=INDEX)
    forecast = linear.predict(features, ~scored, scored, "diff")
    np.testing.assert_allclose(forecast, features.loc[scored, "load_mw"], rtol=1e-6)
