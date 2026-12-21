"""Diebold-Mariano (DM) test for day-ahead forecasts, as in epftoolbox (ADR 0018).

One-sided test. H0: forecast 2 is not more accurate than forecast 1. A small p-value means
forecast 2 is significantly more accurate. Loss: norm 1 (absolute error, main) or norm 2
(squared error, check). DM = mean(d) / sqrt(V / N), p = 1 - Phi(DM).
V is the Newey-West (HAC) variance with Bartlett weights and lag floor(4 (N/100)^(2/9)), because
the daily loss differential is autocorrelated (ADR 0023). With lags=0, V = var(d, ddof 0): the
formula of epftoolbox `evaluation/_dm.py` (ADR 0018).

- univariate: one test per local hour of the day, d = loss_1 - loss_2 of that hour per day.
- multivariate: one test, d = mean over the hours of the day of loss_1 - loss_2.
Losses are computed per hour and then averaged per local day (and hour), so the 23-hour and
25-hour DST days need no reshape to (days, 24).
"""

import numpy as np
import pandas as pd
from scipy import stats

from src.features.availability import LOCAL_TZ


def loss_differential(
    actual: pd.Series, forecast_1: pd.Series, forecast_2: pd.Series, norm: int
) -> pd.Series:
    """Hourly loss of forecast 1 minus hourly loss of forecast 2."""
    return (actual - forecast_1).abs() ** norm - (actual - forecast_2).abs() ** norm


def newey_west_lags(n: int) -> int:
    """Rule-of-thumb lag of Newey and West (1994): floor(4 (n/100)^(2/9))."""
    return int(4 * (n / 100) ** (2 / 9))


def p_value(d: pd.Series, lags: int | None = None) -> float:
    """One-sided DM p-value of a loss-differential series, with HAC variance."""
    n = len(d)
    lags = newey_west_lags(n) if lags is None else lags
    x = d.to_numpy() - d.mean()
    variance = x @ x / n
    for k in range(1, lags + 1):
        variance += 2 * (1 - k / (lags + 1)) * (x[k:] @ x[:-k]) / n
    statistic = d.mean() / np.sqrt(variance / n)
    return float(1 - stats.norm.cdf(statistic))


def multivariate(
    actual: pd.Series,
    forecast_1: pd.Series,
    forecast_2: pd.Series,
    norm: int = 1,
    lags: int | None = None,
) -> float:
    """One p-value for the 24 hours jointly (daily mean loss differential)."""
    d = loss_differential(actual, forecast_1, forecast_2, norm)
    return p_value(d.groupby(d.index.tz_convert(LOCAL_TZ).date).mean(), lags)


def univariate(
    actual: pd.Series,
    forecast_1: pd.Series,
    forecast_2: pd.Series,
    norm: int = 1,
    lags: int | None = None,
) -> pd.Series:
    """One p-value per local hour of the day (24 tests)."""
    d = loss_differential(actual, forecast_1, forecast_2, norm)
    local = d.index.tz_convert(LOCAL_TZ)
    daily = d.groupby([local.hour, local.date]).mean()  # 25-hour day: mean of the two hours
    return daily.groupby(level=0).apply(p_value, lags=lags).rename_axis("hour")
