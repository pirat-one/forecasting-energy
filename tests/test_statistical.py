"""Tests for src/models/statistical: cut-off steps and the k-step forecast. No network."""

import numpy as np
import pytest
from statsmodels.tsa.statespace.sarimax import SARIMAX

from src.models import statistical


def test_hours_known_at_the_cutoff_are_forecast_one_day_ahead() -> None:
    assert [statistical.steps_ahead(h) for h in (0, 8, 9, 23)] == [1, 1, 2, 2]


@pytest.mark.parametrize("steps", [1, 2])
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
