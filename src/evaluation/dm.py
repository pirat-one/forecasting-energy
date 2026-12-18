"""Diebold-Mariano (DM) test for day-ahead forecasts, as in epftoolbox (ADR 0018).

One-sided test. H0: forecast 2 is not more accurate than forecast 1. A small p-value means
forecast 2 is significantly more accurate. Loss: norm 1 (absolute error, main) or norm 2
(squared error, check). Formula checked against epftoolbox `evaluation/_dm.py`:
DM = mean(d) / sqrt(var(d) / N), var with ddof 0, p = 1 - Phi(DM).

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


def p_value(d: pd.Series) -> float:
    """One-sided DM p-value of a loss-differential series."""
    statistic = d.mean() / np.sqrt(d.var(ddof=0) / len(d))
    return float(1 - stats.norm.cdf(statistic))


def multivariate(
    actual: pd.Series, forecast_1: pd.Series, forecast_2: pd.Series, norm: int = 1
) -> float:
    """One p-value for the 24 hours jointly (daily mean loss differential)."""
    d = loss_differential(actual, forecast_1, forecast_2, norm)
    return p_value(d.groupby(d.index.tz_convert(LOCAL_TZ).date).mean())


def univariate(
    actual: pd.Series, forecast_1: pd.Series, forecast_2: pd.Series, norm: int = 1
) -> pd.Series:
    """One p-value per local hour of the day (24 tests)."""
    d = loss_differential(actual, forecast_1, forecast_2, norm)
    local = d.index.tz_convert(LOCAL_TZ)
    daily = d.groupby([local.hour, local.date]).mean()  # 25-hour day: mean of the two hours
    return daily.groupby(level=0).apply(p_value).rename_axis("hour")
