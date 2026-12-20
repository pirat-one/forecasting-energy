"""Tests for src/models/statistical: cut-off steps and the k-step forecast. No network."""

import numpy as np
import pandas as pd
import pytest
from statsmodels.tsa.statespace.sarimax import SARIMAX

from src.features.availability import LOCAL_TZ
from src.models import statistical
from src.models.linear import TARGET, train_mask


def test_hours_known_at_the_cutoff_are_forecast_one_day_ahead() -> None:
    assert [statistical.steps_ahead(h) for h in (0, 8, 9, 23)] == [1, 1, 2, 2]


@pytest.mark.parametrize("steps", [1, 2, 16])
def test_k_step_forecast_uses_only_data_before_the_cutoff(steps: int) -> None:
    rng = np.random.default_rng(0)
    n, n_train = 160, 120
    x = rng.normal(size=(n, 2))
    y = np.cumsum(rng.normal(size=n)) + x @ np.array([3.0, -2.0]) + 100.0
    model = SARIMAX(y[:n_train], exog=x[:n_train], order=(1, 1, 1), seasonal_order=(1, 0, 0, 7))
    fitted = model.fit(disp=False)
    positions = np.arange(n_train, n)

    fast = statistical.k_step_forecast(fitted, y, x, positions, steps)

    # Slow path: for each day, re-filter only the known data, then forecast `steps` days ahead.
    slow = []
    for p in positions:
        known = p - steps + 1  # rows 0 .. p - steps are known
        result = fitted.apply(y[:known], exog=x[:known])
        slow.append(result.forecast(steps, exog=x[known : p + 1])[-1])
    np.testing.assert_allclose(fast, slow, rtol=1e-8)


@pytest.mark.parametrize(
    ("day", "expected"),
    [("2024-06-10", (16, 39, 24)), ("2024-03-31", (16, 38, 23)), ("2024-10-27", (16, 40, 25))],
)
def test_hours_ahead_counts_from_the_newest_known_load(day: str, expected: tuple) -> None:
    start = pd.Timestamp(day, tz=LOCAL_TZ)
    index = pd.date_range(start, start + pd.Timedelta(days=2), freq="h")
    index = index[index.tz_convert(LOCAL_TZ).normalize() == start].tz_convert("UTC")
    steps = statistical.hours_ahead(index)
    assert (steps.min(), steps.max(), len(steps)) == expected
    assert (np.diff(steps) == 1).all()


def test_mstl_arima_forecast_ignores_load_after_the_cutoff() -> None:
    rng = np.random.default_rng(0)
    index = pd.date_range("2023-01-02", periods=70 * 24, freq="h", tz="UTC")
    t = np.arange(len(index))
    load = 50_000 + 5_000 * np.sin(2 * np.pi * t / 24) + 2_000 * np.sin(2 * np.pi * t / 168)
    features = pd.DataFrame(
        rng.normal(size=(len(index), len(statistical.EXOG))) * 0.1,
        index=index,
        columns=statistical.EXOG,
    )
    features[TARGET] = load + np.cumsum(rng.normal(scale=100, size=len(index)))
    start = pd.Timestamp("2023-03-01", tz=LOCAL_TZ).tz_convert("UTC")
    train = train_mask(index, start)
    scored = pd.Series((index >= start) & (index < start + pd.Timedelta(days=3)), index=index)
    first_day = index[scored][:24]

    base = statistical.mstl_arima_fit_predict(features, train, scored, order=(1, 1, 0))
    changed = features.copy()
    changed.loc[~train, TARGET] += 5_000  # load not yet known at the first cut-off
    after = statistical.mstl_arima_fit_predict(changed, train, scored, order=(1, 1, 0))

    np.testing.assert_allclose(base[first_day], after[first_day], rtol=1e-8)
    assert not np.allclose(base.drop(first_day), after.drop(first_day))  # later days do see it
