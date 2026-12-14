"""When is a value known? One availability rule per series, and the forecast cut-off.

ADR 0002 (cut-off 12:00 Europe/Berlin on D-1), ADR 0014 (per-series rules).
A feature is valid for a target hour only if its source value is known at the cut-off.
All inputs and outputs are UTC; the local clock is used only to place the daily deadlines.

Sources (SMARD user handbook, 09-2026):
- Actual load: sent to ENTSO-E at the latest 1 h after the hour; the SMARD live view shows
  data with a 3 h delay. Rule: known at the end of the hour + 3 h.
- Day-ahead price: published at the latest 1 h after the 12:00 gate closure.
  Rule: the prices of delivery day D are known at 13:00 on D-1.
- Day-ahead generation forecasts: sent by 18:00 on D-1. Rule: known at 18:00 on D-1.
"""

import pandas as pd

LOCAL_TZ = "Europe/Berlin"
CUTOFF_HOUR = 12
LOAD_DELAY = pd.Timedelta(hours=1 + 3)  # end of the hour + SMARD publication delay
PRICE_HOUR = 13
FORECAST_HOUR = 18


def local_time_on_day_before(index: pd.DatetimeIndex, hour: int) -> pd.DatetimeIndex:
    """For each UTC hour, return local `hour`:00 of the day before its local delivery day, in UTC.

    The arithmetic is done on the local calendar, so that DST days give the correct clock time.
    """
    local_day = index.tz_convert(LOCAL_TZ).tz_localize(None).normalize()
    deadline = local_day - pd.Timedelta(days=1) + pd.Timedelta(hours=hour)
    return deadline.tz_localize(LOCAL_TZ).tz_convert("UTC")


def cutoff(target_index: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Return the forecast cut-off of each target hour: 12:00 local on D-1, in UTC."""
    return local_time_on_day_before(target_index, CUTOFF_HOUR)


def known_at(column: str, source_index: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Return the UTC time at which the value of `column` for each source hour is published."""
    if column == "load_mw":
        return source_index + LOAD_DELAY
    if column == "price_eur_mwh":
        return local_time_on_day_before(source_index, PRICE_HOUR)
    if column.endswith("_forecast_mw"):
        return local_time_on_day_before(source_index, FORECAST_HOUR)
    raise KeyError(f"No availability rule for column {column!r}")


def lag_is_known(column: str, lag_hours: int, target_index: pd.DatetimeIndex) -> bool:
    """Return True if a lag of `lag_hours` of `column` is known at the cut-off of every target."""
    source_index = target_index - pd.Timedelta(hours=lag_hours)
    return bool((known_at(column, source_index) <= cutoff(target_index)).all())
