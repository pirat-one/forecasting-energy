"""Why does MSTL + ARIMA fail (rMAE > 1)? Two diagnostic tests (ADR 0020, step 5c-2).

1. Level vs shape: split each model's backtest error into the daily mean error (level) and the
   rest within the day (shape), on normal days, holidays and days after a holiday. No refit.
2. Holiday leak: on the validation year 2022, replace the one national-holiday regressor with 24
   per-hour regressors. If the error on the days after holidays falls, one daily holiday
   coefficient lets the midday holiday drop enter the ARIMA level (d = 1).

Run: uv run python -m src.evaluation.mstl_diagnostics  (about 15 min; needs src.evaluation.backtest)
"""

from functools import partial

import pandas as pd

from src.evaluation.arima_order import STARTS
from src.evaluation.backtest import FORECASTS_PATH, run
from src.features.availability import LOCAL_TZ
from src.features.build import PROCESSED_DIR
from src.models import baselines, statistical
from src.models.linear import TARGET

MODELS = ["mstl_arima", "sarimax", "gbm_diff_default"]
HOURLY_HOLIDAY = [f"is_national_holiday_h{h:02d}" for h in range(24)]
OUTPUT_PATH = baselines.REPORTS_DIR / "mstl_diagnostics.csv"


def day_groups(features: pd.DataFrame) -> pd.Series:
    """Label each hour: holiday (national or Christmas period), day after a holiday, or normal."""
    holiday = (features["is_national_holiday"] > 0) | (features["is_christmas_period"] > 0)
    day = features.index.tz_convert(LOCAL_TZ).tz_localize(None).normalize()
    holiday_days = set(day[holiday])
    after = day.map(lambda d: d - pd.Timedelta(days=1) in holiday_days) & ~holiday
    labels = pd.Series("normal", index=features.index)
    labels[after.to_numpy()] = "after holiday"
    labels[holiday.to_numpy()] = "holiday"
    return labels


def level_and_shape(errors: pd.DataFrame, groups: pd.Series) -> pd.DataFrame:
    """MAE of the daily mean error (level) and of the error minus it (shape), per day group."""
    day = errors.index.tz_convert(LOCAL_TZ).date
    level = errors.groupby(day).transform("mean")
    parts = {"level": level.abs(), "shape": (errors - level).abs(), "total": errors.abs()}
    table = pd.concat({k: v.groupby(groups).mean() for k, v in parts.items()}, axis=1)
    return table.stack(0, future_stack=True).T  # rows = model, columns = (group, part)


def main() -> None:
    features = pd.read_parquet(PROCESSED_DIR / "features_load.parquet")
    window = pd.read_parquet(FORECASTS_PATH)
    groups = day_groups(features)

    errors = window[MODELS].sub(window["actual"], axis=0)
    test1 = level_and_shape(errors, groups.reindex(window.index))
    test1.index = [f"backtest 2023-2024: {m}" for m in test1.index]

    local_hour = features.index.tz_convert(LOCAL_TZ).hour
    for h, column in enumerate(HOURLY_HOLIDAY):
        features[column] = features["is_national_holiday"] * (local_hour == h)
    hourly_exog = [*HOURLY_HOLIDAY, *[c for c in statistical.EXOG if c != "is_national_holiday"]]
    validation = features[features.index < STARTS[-1]]
    variants = {"daily holiday regressor": statistical.EXOG, "24 hourly regressors": hourly_exog}
    forecasts = {}
    for name, exog in variants.items():
        fit_predict = partial(statistical.mstl_arima_fit_predict, exog=exog)
        forecasts[f"validation 2022: {name}"] = run(validation, fit_predict, STARTS)
        print(f"{name}: done")
    forecasts = pd.DataFrame(forecasts)
    errors_2022 = forecasts.sub(validation.loc[forecasts.index, TARGET], axis=0)
    test2 = level_and_shape(errors_2022, groups.reindex(forecasts.index))

    table = pd.concat([test1, test2]).round(0)
    table.to_csv(OUTPUT_PATH)
    for part in ("total", "level", "shape"):
        print(f"MAE (MW), {part} part:")
        print(table.xs(part, axis=1, level=1).to_string())
    print(f"File: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
