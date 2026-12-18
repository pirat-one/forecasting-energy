"""Linear regression for day-ahead load: 24 per-hour OLS models with a yearly refit (ADR 0016).

- One ordinary least squares (OLS) model per local hour of the day (as the LEAR model of
  epftoolbox): each hour gets its own weekday and holiday effects.
- Yearly refit: the model for scored year Y is fitted on all target hours whose load is known
  at the cut-off of 1 January of Y. Step 6 replaces this with a rolling-origin backtest.
- Two variants measure the 2022 level shift (ADR 0012):
  - control: lags 48 h and 168 h, weekday dummies, holidays.
  - level: control + `load_mw_mean_168h`, the mean of the last 168 hours known at the cut-off.

Run: uv run python -m src.models.linear   (needs: uv run python -m src.features.build)
"""

import pandas as pd
from sklearn.linear_model import LinearRegression

from src.evaluation.metrics import mae
from src.evaluation.results import log_result
from src.features.availability import LOAD_DELAY, LOCAL_TZ, cutoff
from src.features.build import PROCESSED_DIR, TEST_START
from src.models import baselines

TARGET = "load_mw"
CONTROL_FEATURES = [
    "load_mw_lag_48h",
    "load_mw_lag_168h",
    "is_national_holiday",
    "holiday_pop_share",
    "bridge_day_pop_share",
    "is_christmas_period",
]
VARIANTS = {
    "control": CONTROL_FEATURES,
    "level": [*CONTROL_FEATURES, "load_mw_mean_168h"],
}
SCORED_YEARS = (2023, 2024)
COEFFICIENTS_PATH = baselines.REPORTS_DIR / "linear_coefficients.csv"


def design_matrix(features: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Selected columns plus weekday dummies (Monday is the base level)."""
    weekdays = pd.get_dummies(features["day_of_week"], prefix="dow", drop_first=True, dtype=float)
    return pd.concat([features[columns].astype(float), weekdays], axis=1)


def train_mask(index: pd.DatetimeIndex, scored_start: pd.Timestamp) -> pd.Series:
    """True for target hours whose load is known at the cut-off of the first scored day."""
    first_cutoff = cutoff(pd.DatetimeIndex([scored_start]))[0]
    return pd.Series(index + LOAD_DELAY <= first_cutoff, index=index)


def fit_predict(
    x: pd.DataFrame, y: pd.Series, hours: pd.Series, train: pd.Series, scored: pd.Series
) -> tuple[pd.Series, pd.DataFrame]:
    """Fit one OLS per local hour on `train` rows; predict the `scored` rows."""
    predictions, coefficients = [], {}
    for hour in sorted(hours.unique()):
        in_hour = hours == hour
        model = LinearRegression().fit(x[train & in_hour], y[train & in_hour])
        rows = scored & in_hour
        predictions.append(pd.Series(model.predict(x[rows]), index=x.index[rows]))
        coefficients[hour] = pd.Series(model.coef_, index=x.columns)
        coefficients[hour]["intercept"] = model.intercept_
    return pd.concat(predictions).sort_index(), pd.DataFrame(coefficients).T


def run_variant(features: pd.DataFrame, columns: list[str]) -> tuple[pd.Series, pd.DataFrame]:
    """Yearly refit over SCORED_YEARS. Returns the forecast and the coefficients per year/hour."""
    x = design_matrix(features, columns)
    y, hours = features[TARGET], features["hour"]
    local_year = pd.Series(features.index.tz_convert(LOCAL_TZ).year, index=features.index)
    forecasts, coefficients = [], {}
    for year in SCORED_YEARS:
        start = pd.Timestamp(f"{year}-01-01", tz=LOCAL_TZ).tz_convert("UTC")
        train = train_mask(features.index, start)
        forecast, coefficients[year] = fit_predict(x, y, hours, train, local_year == year)
        forecasts.append(forecast)
    return pd.concat(forecasts), pd.concat(coefficients, names=["year", "hour"])


def predict(features: pd.DataFrame, train: pd.Series, scored: pd.Series, variant: str) -> pd.Series:
    """One refit for the backtest (ADR 0018). `diff`: target and lags minus the level (ADR 0017)."""
    columns = VARIANTS.get(variant, CONTROL_FEATURES)
    x, y = design_matrix(features, columns), features[TARGET]
    level = features["load_mw_mean_168h"]
    if variant == "diff":
        lags = ["load_mw_lag_48h", "load_mw_lag_168h"]
        x[lags] = x[lags].sub(level, axis=0)
        y = y - level
    forecast, _ = fit_predict(x, y, features["hour"], train, scored)
    return forecast + level[forecast.index] if variant == "diff" else forecast


def main() -> None:
    features = pd.read_parquet(PROCESSED_DIR / "features_load.parquet")
    features = features[features.index < TEST_START]  # never read the test year
    features = features.dropna(subset=[TARGET, *VARIANTS["level"]])

    # Scales of rMAE and MASE: the similar-day reference, as in the baselines (ADR 0015).
    reference = baselines.forecasts(features[TARGET]).dropna()
    in_window = reference.index >= baselines.WINDOW_START
    rmae_scale = mae(reference["actual"][in_window], reference[baselines.REFERENCE][in_window])
    mase_scale = mae(reference["actual"][~in_window], reference[baselines.REFERENCE][~in_window])

    window = features[features.index >= baselines.WINDOW_START][[TARGET]]
    window = window.rename(columns={TARGET: "actual"})
    local_year = window.index.tz_convert(LOCAL_TZ).year
    all_coefficients, summary = {}, {}
    for name, columns in VARIANTS.items():
        forecast, all_coefficients[name] = run_variant(features, columns)
        window[name] = forecast
        metrics = baselines.score(window, name, rmae_scale, mase_scale)
        metrics["bias_mw"] = float((window[name] - window["actual"]).mean())
        params = {
            "model": f"linear_per_hour_{name}",
            "deployable": True,
            "window": "2023-01-01/2025-01-01 Europe/Berlin",
            "scale_reference": baselines.REFERENCE,
            "mase_scale_period": "2019-01-08/2023-01-01 Europe/Berlin",
            "refit": "yearly, train = targets known at the cut-off of 1 Jan",
            "features": "+".join(columns) + "+weekday_dummies",
        }
        log_result(params, metrics, [str(COEFFICIENTS_PATH)])
        summary[name] = metrics

    pd.concat(all_coefficients, names=["variant"]).round(4).to_csv(COEFFICIENTS_PATH)
    print(f"Window 2023-2024: {len(window)} hours. rMAE scale {rmae_scale:.0f} MW")
    print(pd.DataFrame(summary).T.round(3).to_string())
    errors = window[list(VARIANTS)].sub(window["actual"], axis=0)
    by_year = pd.concat(
        {
            "mae_mw": errors.abs().groupby(local_year).mean(),
            "bias_mw": errors.groupby(local_year).mean(),
        },
        axis=1,
    )
    print(by_year.round(0).to_string())
    print(f"Coefficients: {COEFFICIENTS_PATH}")


if __name__ == "__main__":
    main()
