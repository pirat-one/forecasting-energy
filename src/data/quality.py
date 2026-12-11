"""Data quality checks for hourly series in the common schema (ADR 0005).

Used by the EDA notebook (step 2) and by the cleaning step (step 3). ADR 0012.
All inputs have a UTC index. Calendar logic converts to Europe/Berlin (ADR 0004).
"""

import pandas as pd

LOCAL_TZ = "Europe/Berlin"


def missing_hours(index: pd.DatetimeIndex, start: pd.Timestamp, end: pd.Timestamp) -> pd.Index:
    """Return the UTC hours in [start, end) that are not in the index."""
    expected = pd.date_range(start, end, freq="h", inclusive="left")
    return expected.difference(index)


def local_hours_per_day(index: pd.DatetimeIndex) -> pd.Series:
    """Count the hours of each local (Europe/Berlin) calendar day.

    A complete series has 24 hours per day, 23 on the spring DST day and 25 on the autumn one.
    """
    local_dates = index.tz_convert(LOCAL_TZ).date
    return pd.Series(1, index=local_dates).groupby(level=0).size()


def flat_run_hours(values: pd.Series, min_hours: int = 4) -> int:
    """Return the number of hours in runs of identical values that are min_hours or longer.

    A long run of one value often means a stuck meter or a filled gap.
    """
    run_id = (values != values.shift()).cumsum()
    run_length = values.groupby(run_id).transform("size")
    return int((run_length >= min_hours).sum())


def seasonal_residual(values: pd.Series) -> pd.Series:
    """Return the value minus the median of the same local year, month and hour of the week.

    The median of each (year, month, hour-of-week) group is the expected value. One group has
    about 4 values. Separate years keep regime changes (for example 2022) out of the residual.
    """
    local = values.index.tz_convert(LOCAL_TZ)
    keys = [local.year, local.month, local.dayofweek * 24 + local.hour]
    return values - values.groupby(keys).transform("median")


def flag_outliers_iqr(residual: pd.Series, k: float = 3.0) -> pd.Series:
    """Flag residuals outside [Q1 - k*IQR, Q3 + k*IQR] (Tukey fences). Values are not changed."""
    q1, q3 = residual.quantile([0.25, 0.75])
    iqr = q3 - q1
    return (residual < q1 - k * iqr) | (residual > q3 + k * iqr)
