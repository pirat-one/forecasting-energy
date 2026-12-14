"""Lag features that are known at the forecast cut-off (ADR 0002, ADR 0014).

Fixed lags valid for every target hour (ADR 0014, D1 = A). With the load rule (end of hour + 3 h),
the newest known value at 12:00 on D-1 is the one of 08:00, so a target hour needs a lag of
16 to 40 hours. 48 h and 168 h are valid for every hour, also on DST days.
"""

import pandas as pd

from src.features.availability import lag_is_known

LOAD_LAGS_HOURS = (48, 168)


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
