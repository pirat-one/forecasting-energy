"""Baselines for day-ahead load forecasting (ADR 0015).

Each baseline is a source-hour rule: for each target hour, the past hour whose load it copies.
The same rule is checked against the availability rule of load (ADR 0014), so a test can prove
that a deployable baseline uses only values known at the cut-off (12:00 Europe/Berlin on D-1).

- flat_naive: the newest load known at the cut-off (08:00 on D-1), for all hours of D.
- seasonal_naive_168h: same UTC hour one week before.
- similar_day: 48 h before if the target is Wed-Fri (D-2 is a weekday), else 168 h before.
  It is the standard naive of electricity price forecasting (epftoolbox, Lago et al. 2021:
  D-1 for Tue-Fri, D-7 otherwise), moved from D-1 to D-2 to respect the cut-off.
  It is the bar every model must beat, and the reference of rMAE and MASE.
- lag_48h: diagnostic only, not a baseline. It copies the wrong day type on Mon, Tue, Sat, Sun.
- oracle_lag_24h: NOT deployable. The load of D-1 is known at the cut-off only up to 08:00, so
  the hours 09:00-23:00 of D leak. It shows what leakage would give.

Run: uv run python -m src.models.baselines   (needs: uv run python -m src.features.build)
"""

from collections.abc import Callable
from pathlib import Path

import pandas as pd

from src.evaluation.metrics import mae, rmse, scaled_mae
from src.evaluation.results import log_result
from src.features.availability import LOAD_DELAY, LOCAL_TZ, cutoff
from src.features.build import PROCESSED_DIR, TEST_START

REPORTS_DIR = Path("reports")
# Scored window (ADR 0015, D2): 2023-2024, after the 2022 level shift. 2025 is the test set.
WINDOW_START = pd.Timestamp("2023-01-01", tz=LOCAL_TZ).tz_convert("UTC")
WINDOW_END = TEST_START
REFERENCE = "similar_day"


def flat_naive_source(target: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """The hour whose load is published exactly at the cut-off: 08:00 local on D-1."""
    return cutoff(target) - LOAD_DELAY


def lag_source(hours: int) -> Callable[[pd.DatetimeIndex], pd.DatetimeIndex]:
    """Return a rule that copies the load `hours` UTC hours before the target."""
    return lambda target: target - pd.Timedelta(hours=hours)


def similar_day_source(target: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """48 h before for Wed-Fri targets (D-2 is Mon-Wed), else 168 h before."""
    day_of_week = target.tz_convert(LOCAL_TZ).dayofweek
    midweek = (day_of_week >= 2) & (day_of_week <= 4)
    return lag_source(48)(target).where(midweek, lag_source(168)(target))


# name -> (source-hour rule, deployable)
BASELINES = {
    "flat_naive": (flat_naive_source, True),
    "seasonal_naive_168h": (lag_source(168), True),
    "similar_day": (similar_day_source, True),
    "oracle_lag_24h": (lag_source(24), False),
}
DIAGNOSTICS = {"lag_48h": (lag_source(48), True)}


def forecast(load: pd.Series, source: pd.DatetimeIndex, target: pd.DatetimeIndex) -> pd.Series:
    """Copy the load of each source hour to its target hour. Missing source hours give NaN."""
    return pd.Series(load.reindex(source).to_numpy(), index=target)


def forecasts(load: pd.Series) -> pd.DataFrame:
    """Actual load and every baseline and diagnostic forecast, on the load index."""
    target = load.index
    rules = {**BASELINES, **DIAGNOSTICS}
    columns = {name: forecast(load, rule(target), target) for name, (rule, _) in rules.items()}
    return pd.DataFrame({"actual": load, **columns})


def score(frame: pd.DataFrame, name: str, rmae_scale: float, mase_scale: float) -> dict:
    """MAE, RMSE (MW), rMAE and MASE of one forecast column."""
    actual, predicted = frame["actual"], frame[name]
    return {
        "mae_mw": mae(actual, predicted),
        "rmse_mw": rmse(actual, predicted),
        "rmae": scaled_mae(actual, predicted, rmae_scale),
        "mase": scaled_mae(actual, predicted, mase_scale),
    }


def scales(load: pd.Series, window_start: pd.Timestamp = WINDOW_START) -> tuple[float, float]:
    """rMAE scale (similar-day MAE on the window) and MASE scale (similar-day MAE before it)."""
    reference = forecasts(load).dropna()
    in_window = reference.index >= window_start
    rmae_scale = mae(reference["actual"][in_window], reference[REFERENCE][in_window])
    mase_scale = mae(reference["actual"][~in_window], reference[REFERENCE][~in_window])
    return rmae_scale, mase_scale


def diagnostic_table(frame: pd.DataFrame, groups: pd.Index, scale_by_group: bool) -> pd.DataFrame:
    """MAE per group for each forecast column; with `scale_by_group`, also rMAE per group."""
    errors = frame.drop(columns="actual").sub(frame["actual"], axis=0).abs()
    table = errors.groupby(groups).mean().round(0)
    if scale_by_group:
        rmae = table.div(table[REFERENCE], axis=0).round(3).add_suffix("_rmae")
        table = pd.concat([table.add_suffix("_mae_mw"), rmae], axis=1)
    return table


def main() -> None:
    load = pd.read_parquet(PROCESSED_DIR / "smard_clean.parquet")["load_mw"]
    load = load[load.index < TEST_START]  # never read the test year
    # Drop the first week of 2019, where the 168 h lag has no source; all columns share rows.
    frame = forecasts(load).dropna()
    window = frame[(frame.index >= WINDOW_START) & (frame.index < WINDOW_END)]
    train = frame[frame.index < WINDOW_START]
    rmae_scale = mae(window["actual"], window[REFERENCE])
    mase_scale = mae(train["actual"], train[REFERENCE])

    local = frame.index.tz_convert(LOCAL_TZ)
    window_local = window.index.tz_convert(LOCAL_TZ)
    by_year = diagnostic_table(frame, pd.Index(local.year, name="year"), scale_by_group=True)
    weekdays = pd.Index(window_local.day_name(), name="day_of_week")
    by_weekday = diagnostic_table(window, weekdays, scale_by_group=False)
    by_weekday = by_weekday.reindex(
        ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    )
    REPORTS_DIR.mkdir(exist_ok=True)
    year_path = REPORTS_DIR / "baselines_by_year.csv"
    weekday_path = REPORTS_DIR / "baselines_by_weekday.csv"
    by_year.to_csv(year_path)
    by_weekday.to_csv(weekday_path)

    summary = {}
    for name, (_, deployable) in BASELINES.items():
        metrics = score(window, name, rmae_scale, mase_scale)
        params = {
            "model": name,
            "deployable": deployable,
            "window": "2023-01-01/2025-01-01 Europe/Berlin",
            "scale_reference": REFERENCE,
            "mase_scale_period": "2019-01-08/2023-01-01 Europe/Berlin",
        }
        log_result(params, metrics, [str(year_path), str(weekday_path)])
        summary[name] = metrics

    print(
        f"Window 2023-2024: {len(window)} hours. rMAE scale {rmae_scale:.0f} MW, "
        f"MASE scale {mase_scale:.0f} MW"
    )
    print(pd.DataFrame(summary).T.round(3).to_string())
    print(f"Diagnostics: {year_path}, {weekday_path}")


if __name__ == "__main__":
    main()
