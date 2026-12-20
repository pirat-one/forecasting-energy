"""Statistical models for day-ahead load (ADR 0020, step 5c).

Part 1: 24 per-hour SARIMAX models. Part 2: MSTL + ARIMA on the hourly series (end of file).

- One SARIMAX per local hour on the daily series of that hour (as the per-hour OLS, ADR 0016).
  Order (1,1,1)x(1,0,1,7), the same for every hour and refit. The day-to-day difference (d=1)
  handles the 2022 level shift; the weekly season (7) and the weekday dummies handle the week.
- Exogenous variables: holiday features and weekday dummies of the linear model, as level
  effects. AR terms replace the 48 h and 168 h lags.
- Cut-off (ADR 0014): load of hour h is known at h + 4 h, so at 12:00 on D-1 the hours 00-08 of
  D-1 are known (forecast 1 day ahead) and the hours 09-23 are not (2 days ahead).
- Fit once per refit; then a Kalman filter with fixed parameters gives every k-day-ahead forecast
  in one pass. Each forecast uses only the days before day d - k + 1.
"""

import numpy as np
import pandas as pd
from statsmodels.tsa.seasonal import MSTL
from statsmodels.tsa.statespace.sarimax import SARIMAX

from src.features.availability import LOAD_DELAY, cutoff
from src.models.linear import CONTROL_FEATURES, TARGET, design_matrix

ORDER = (1, 1, 1)
SEASONAL_ORDER = (1, 0, 1, 7)
EXOG = [c for c in CONTROL_FEATURES if not c.startswith("load_mw_lag")]
LAST_KNOWN_HOUR = 8  # 08:00 + 4 h = 12:00, the cut-off


def steps_ahead(hour: int) -> int:
    """Days between the newest known value of this local hour and the target day."""
    return 1 if hour <= LAST_KNOWN_HOUR else 2


def k_step_forecast(fitted, y: np.ndarray, x: np.ndarray, positions: np.ndarray, steps: int):
    """Forecast of y at `positions`, each from the data before position - steps + 1.

    The filter's predicted state at t uses y[:t] only. Move it steps - 1 periods forward with
    the transition matrix, then add the regression part (obs_intercept = x_t * beta).
    """
    result = fitted.apply(y, exog=x).filter_results
    transition, design = result.transition[:, :, 0], result.design[:, :, 0]
    states = result.predicted_state[:, positions - (steps - 1)]
    states = np.linalg.matrix_power(transition, steps - 1) @ states
    return (design @ states)[0] + result.obs_intercept[0, positions]


def fit_predict(features: pd.DataFrame, train: pd.Series, scored: pd.Series) -> pd.Series:
    """One refit for the backtest (ADR 0018): fit 24 per-hour SARIMAX models on `train` rows,
    forecast the `scored` rows."""
    x_all = design_matrix(features, EXOG)
    known = features.index <= features.index[scored].max()  # the filter is causal: no leakage
    forecasts = []
    for hour in range(24):
        rows = known & (features["hour"] == hour).to_numpy()
        y, x = features.loc[rows, TARGET].to_numpy(), x_all[rows].to_numpy()
        in_train, in_scored = train[rows].to_numpy(), scored[rows].to_numpy()
        model = SARIMAX(y[in_train], exog=x[in_train], order=ORDER, seasonal_order=SEASONAL_ORDER)
        fitted = model.fit(disp=False)
        forecast = k_step_forecast(fitted, y, x, np.flatnonzero(in_scored), steps_ahead(hour))
        forecasts.append(pd.Series(forecast, index=features.index[rows][in_scored]))
    return pd.concat(forecasts).sort_index()


# --- Part 2: MSTL + ARIMA on the hourly series (step 5c-2) ---------------------------------------
# MSTL removes the daily and weekly seasons; an ARIMA with holiday regressors models the rest.
# No weekday dummies: the weekly MSTL season already holds the weekday effect.
# The order is chosen on the validation year 2022: uv run python -m src.evaluation.arima_order
MSTL_PERIODS = (24, 168)
MSTL_ORDER = (2, 1, 1)


def hours_ahead(index: pd.DatetimeIndex) -> np.ndarray:
    """Hourly steps from the newest load known at the cut-off (local 08:00 on D-1) to each hour.

    16-39 on a normal day; 16-38 on the spring DST day and 16-40 on the autumn DST day.
    """
    newest_known = cutoff(index) - LOAD_DELAY
    return ((index - newest_known) // pd.Timedelta(hours=1)).to_numpy()


def mstl_arima_fit_predict(
    features: pd.DataFrame,
    train: pd.Series,
    scored: pd.Series,
    order: tuple[int, int, int] = MSTL_ORDER,
    aic_log: list[float] | None = None,
    exog: list[str] = EXOG,
) -> pd.Series:
    """One refit for the backtest (ADR 0018): MSTL + ARIMA on `train`, forecast `scored` rows.

    `aic_log`, if given, receives the AIC of the fitted ARIMA (check for ADR 0020, D5).
    `exog`: the regressor columns (other columns only for the diagnostics of ADR 0020).
    """
    known = features.index <= features.index[scored].max()  # the filter is causal: no leakage
    rows = features[known]
    assert (np.diff(rows.index.asi8) == 3_600_000_000_000).all(), "needs a gap-free hourly series"
    n = int(train[known].sum())
    assert train[known].iloc[:n].all(), "training rows must come first"
    y, x = rows[TARGET].to_numpy(), rows[exog].to_numpy(dtype=float)

    season = MSTL(y[:n], periods=MSTL_PERIODS).fit().seasonal.sum(axis=1)
    # shortcut: seasons repeat the last fitted week until the next monthly refit; refit more often
    # if the seasonal shape moves within a month (e.g. at the DST change).
    season = np.concatenate([season, np.resize(season[-max(MSTL_PERIODS) :], len(y) - n)])
    fitted = SARIMAX(y[:n] - season[:n], exog=x[:n], order=order).fit(disp=False)
    if aic_log is not None:
        aic_log.append(fitted.aic)

    positions = np.flatnonzero(scored[known])
    steps = hours_ahead(rows.index[positions])
    forecast = np.empty(len(positions))
    for k in np.unique(steps):
        at = positions[steps == k]
        forecast[steps == k] = k_step_forecast(fitted, y - season, x, at, int(k)) + season[at]
    return pd.Series(forecast, index=rows.index[positions])
