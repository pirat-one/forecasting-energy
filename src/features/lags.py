"""Lag features that are known at the forecast cut-off (ADR 0002, ADR 0014).

Fixed lags valid for every target hour (ADR 0014, D1 = A). With the load rule (end of hour + 3 h),
the newest known value at 12:00 on D-1 is the one of 08:00, so a target hour needs a lag of
16 to 40 hours. 48 h and 168 h are valid for every hour, also on DST days.

The level feature (ADR 0016) is the mean load of the last 168 hours known at the cut-off.
It follows the level shift of 2022 more steadily than one lag hour.
"""

import pandas as pd

from src.features.availability import LOAD_DELAY, cutoff, lag_is_known

LOAD_LAGS_HOURS = (48, 168)
LEVEL_WINDOW_HOURS = 168


def lag_features(values: pd.Series, lags_hours: tuple[int, ...]) -> pd.DataFrame:
    """Return one column per lag: the value `lag` UTC hours before each hour.

    The input must be on a complete hourly UTC grid, so that a shift of n rows is n hours.
    Each lag is checked against the availability rule of the series; an invalid lag raises.
    """
    if pd.infer_freq(values.index) != "h":
        raise ValueError("lag_features needs a complete hourly index")
    for lag in lags_hours:
        if not lag_is_known(values.name, lag, values.index):
            raise ValueError(f"Lag {lag} h of {values.name} is not known at the cut-off")
    return pd.DataFrame(
        {f"{values.name}_lag_{lag}h": values.shift(lag) for lag in lags_hours}, index=values.index
    )


def level_source(target: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """The newest load hour known at the cut-off of each target: 08:00 local on D-1."""
    return cutoff(target) - LOAD_DELAY


def level_feature(load: pd.Series) -> pd.Series:
    """Mean load of the 168 hours that end at the newest hour known at the cut-off.

    All hours of one delivery day get the same value. A window with a missing hour gives NaN.
    """
    if pd.infer_freq(load.index) != "h":
        raise ValueError("level_feature needs a complete hourly index")
    rolling = load.rolling(LEVEL_WINDOW_HOURS, min_periods=LEVEL_WINDOW_HOURS).mean()
    values = rolling.reindex(level_source(load.index)).to_numpy()
    return pd.Series(values, index=load.index, name=f"{load.name}_mean_{LEVEL_WINDOW_HOURS}h")
