"""Calendar and holiday features for an hourly UTC index.

ADR 0004 (local time only for calendar features), ADR 0012 (holidays, Christmas period, bridge
days), ADR 0014 (regional holidays weighted by state population).
All calendar values are known in advance, so they are valid at the cut-off.
"""

import holidays
import numpy as np
import pandas as pd

LOCAL_TZ = "Europe/Berlin"

# Population on 31.12.2023, Destatis GENESIS table 12411-0010 (census 2022 basis).
STATE_POPULATION = {
    "BW": 11_230_740,
    "BY": 13_176_426,
    "BE": 3_662_381,
    "BB": 2_554_464,
    "HB": 702_655,
    "HH": 1_851_596,
    "HE": 6_267_546,
    "MV": 1_578_041,
    "NI": 8_008_135,
    "NW": 18_017_520,
    "RP": 4_125_163,
    "SL": 1_014_047,
    "SN": 4_054_689,
    "ST": 2_144_570,
    "SH": 2_953_202,
    "TH": 2_114_870,
}


def local_days(index: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Return the local calendar day (naive midnight) of each UTC hour."""
    return index.tz_convert(LOCAL_TZ).tz_localize(None).normalize()


def calendar_features(index: pd.DatetimeIndex) -> pd.DataFrame:
    """Local hour, day of week (0 = Monday), month, day of year and a weekend flag."""
    local = index.tz_convert(LOCAL_TZ)
    return pd.DataFrame(
        {
            "hour": local.hour,
            "day_of_week": local.dayofweek,
            "month": local.month,
            "day_of_year": local.dayofyear,
            "is_weekend": (local.dayofweek >= 5).astype(int),
        },
        index=index,
    )


def _holiday_flags(days: pd.DatetimeIndex, calendar: holidays.HolidayBase) -> np.ndarray:
    return days.isin(pd.DatetimeIndex(list(calendar.keys())))


def daily_holiday_features(days: pd.DatetimeIndex) -> pd.DataFrame:
    """Holiday features for unique local days.

    - is_national_holiday: a public holiday in every state.
    - holiday_pop_share: share of the population with a public holiday (national = 1.0).
    - bridge_day_pop_share: share of the population with a bridge day: a working Monday before a
      holiday Tuesday, or a working Friday after a holiday Thursday.
    - is_christmas_period: 22 December to 2 January.
    """
    years = range(days.year.min() - 1, days.year.max() + 2)
    one_day = pd.Timedelta(days=1)
    weekday = days.dayofweek
    total = sum(STATE_POPULATION.values())
    holiday_share = np.zeros(len(days))
    bridge_share = np.zeros(len(days))
    for state, population in STATE_POPULATION.items():
        calendar = holidays.Germany(subdiv=state, years=years)
        is_holiday = _holiday_flags(days, calendar)
        working = (weekday < 5) & ~is_holiday
        bridge = working & (
            ((weekday == 0) & _holiday_flags(days + one_day, calendar))
            | ((weekday == 4) & _holiday_flags(days - one_day, calendar))
        )
        holiday_share += population * is_holiday / total
        bridge_share += population * bridge / total
    christmas = ((days.month == 12) & (days.day >= 22)) | ((days.month == 1) & (days.day <= 2))
    return pd.DataFrame(
        {
            "is_national_holiday": _holiday_flags(days, holidays.Germany(years=years)).astype(int),
            "holiday_pop_share": holiday_share.round(4),
            "bridge_day_pop_share": bridge_share.round(4),
            "is_christmas_period": christmas.astype(int),
        },
        index=days,
    )


def holiday_features(index: pd.DatetimeIndex) -> pd.DataFrame:
    """Holiday features of the local day of each UTC hour."""
    days = local_days(index)
    daily = daily_holiday_features(days.unique())
    return daily.reindex(days).set_axis(index)
