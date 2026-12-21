"""Tests for src/evaluation/dm: epftoolbox formula (lags 0), HAC variance, DST days, direction.
No network."""

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

from src.evaluation import dm


def epftoolbox_dm(real, pred_1, pred_2, norm, version):
    """The formula of epftoolbox `evaluation/_dm.py` on arrays of shape (days, 24)."""
    e1, e2 = real - pred_1, real - pred_2
    if version == "univariate":
        d = np.abs(e1) ** norm - np.abs(e2) ** norm
    else:
        d = np.mean(np.abs(e1) ** norm, axis=1) - np.mean(np.abs(e2) ** norm, axis=1)
    statistic = np.mean(d, axis=0) / np.sqrt(np.var(d, ddof=0, axis=0) / d.shape[0])
    return 1 - stats.norm.cdf(statistic)


def hourly_series(days: int, start: str, seed: int) -> tuple[pd.Series, pd.Series, pd.Series]:
    index = pd.date_range(pd.Timestamp(start, tz="Europe/Berlin"), periods=days * 24, freq="h")
    index = index.tz_convert("UTC")
    rng = np.random.default_rng(seed)
    actual = pd.Series(rng.normal(50_000, 5_000, len(index)), index=index)
    forecast_1 = actual + rng.normal(0, 1_000, len(index))
    forecast_2 = actual + rng.normal(50, 950, len(index))
    return actual, forecast_1, forecast_2


def test_p_values_match_epftoolbox_on_days_without_dst() -> None:
    actual, f1, f2 = hourly_series(days=60, start="2023-06-01", seed=0)
    arrays = [s.to_numpy().reshape(-1, 24) for s in (actual, f1, f2)]
    for norm in (1, 2):
        expected = epftoolbox_dm(*arrays, norm, "multivariate")
        assert np.isclose(dm.multivariate(actual, f1, f2, norm, lags=0), expected)
        expected_hourly = epftoolbox_dm(*arrays, norm, "univariate")
        np.testing.assert_allclose(dm.univariate(actual, f1, f2, norm, lags=0), expected_hourly)


def test_dst_days_give_one_value_per_day_and_24_hours() -> None:
    actual, f1, f2 = hourly_series(days=40, start="2023-03-10", seed=1)  # spans 26 March
    hourly = dm.univariate(actual, f1, f2)
    assert list(hourly.index) == list(range(24))
    assert hourly.notna().all()
    assert 0 <= dm.multivariate(actual, f1, f2) <= 1


def test_small_p_value_means_forecast_2_is_better() -> None:
    actual, f1, _ = hourly_series(days=60, start="2023-06-01", seed=2)
    better = actual + (f1 - actual) * 0.5
    assert dm.multivariate(actual, f1, better) < 0.01
    assert dm.multivariate(actual, better, f1) > 0.99


def ar1(n: int, phi: float, mean: float, seed: int) -> pd.Series:
    rng = np.random.default_rng(seed)
    x = np.zeros(n)
    for t in range(1, n):
        x[t] = phi * x[t - 1] + rng.normal()
    return pd.Series(mean + x)


def test_hac_statistic_matches_statsmodels() -> None:
    d = ar1(731, 0.5, 0.1, seed=3)
    lags = dm.newey_west_lags(len(d))
    assert lags == 6
    fit = sm.OLS(d.to_numpy(), np.ones(len(d))).fit(
        cov_type="HAC", cov_kwds={"maxlags": lags, "use_correction": False}
    )
    assert np.isclose(dm.p_value(d), 1 - stats.norm.cdf(fit.tvalues[0]))


def test_hac_p_value_is_larger_with_positive_autocorrelation() -> None:
    d = ar1(731, 0.5, 0.1, seed=4)
    assert dm.p_value(d) > dm.p_value(d, lags=0)
