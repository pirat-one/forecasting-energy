"""LightGBM for day-ahead load: one global model, yearly refit, tuned vs default (ADR 0017).

- One global model for all hours: `hour`, `day_of_week` and `day_of_year` are features, so
  the trees learn the hour x weekday x season interactions themselves.
- Yearly refit with the same training rows as the linear model (`linear.train_mask`).
- Two targets measure the 2022 level shift (ADR 0012). Trees cannot predict outside the range
  of the training targets, so the shift hurts them more than OLS:
  - raw: target `load_mw`; features include the level `load_mw_mean_168h`.
  - diff: target, 48 h lag and 168 h lag minus the level; the forecast adds the level back.
- Two settings measure the value of tuning: `default` (LightGBM defaults) and `tuned` (small
  grid). Both pick the number of trees by early stopping on a temporal validation slice: the
  last 12 months of the training rows. The scored years are never used for any choice.

Run: uv run python -m src.models.gbm   (needs: uv run python -m src.features.build)
"""

import itertools

import lightgbm as lgb
import pandas as pd

from src.evaluation.metrics import mae
from src.evaluation.results import log_result
from src.features.availability import LOCAL_TZ
from src.features.build import PROCESSED_DIR, TEST_START
from src.models import baselines
from src.models.linear import SCORED_YEARS, TARGET, train_mask

LEVEL = "load_mw_mean_168h"
LAGS = ["load_mw_lag_48h", "load_mw_lag_168h"]
FEATURES = [
    "hour",
    "day_of_week",
    "day_of_year",
    "is_national_holiday",
    "holiday_pop_share",
    "bridge_day_pop_share",
    "is_christmas_period",
    *LAGS,
    LEVEL,
]
TARGETS = ("raw", "diff")
DEFAULT_PARAMS = {"num_leaves": 31, "min_child_samples": 20, "learning_rate": 0.1}
GRID = {"num_leaves": [15, 31, 63], "min_child_samples": [20, 100], "learning_rate": [0.03, 0.1]}
MAX_TREES = 5000
EARLY_STOPPING_ROUNDS = 100
VALIDATION_LENGTH = pd.DateOffset(years=1)
IMPORTANCE_PATH = baselines.REPORTS_DIR / "gbm_importance.csv"
CHOSEN_PATH = baselines.REPORTS_DIR / "gbm_chosen_params.csv"


def model_inputs(features: pd.DataFrame, target: str) -> tuple[pd.DataFrame, pd.Series]:
    """Feature matrix and training target. `diff` removes the current level from y and lags."""
    x = features[FEATURES].astype(float)
    y = features[TARGET]
    if target == "diff":
        x = x.drop(columns=LEVEL)
        x[LAGS] = x[LAGS].sub(features[LEVEL], axis=0)
        y = y - features[LEVEL]
    return x, y


def make_model(params: dict, n_estimators: int) -> lgb.LGBMRegressor:
    return lgb.LGBMRegressor(
        **params, n_estimators=n_estimators, random_state=0, n_jobs=1, verbose=-1
    )


def early_stopped(params: dict, x: pd.DataFrame, y: pd.Series, valid: pd.Series) -> tuple:
    """Fit on the rows before the validation slice; return (validation MAE, best tree count)."""
    model = make_model(params, MAX_TREES).fit(
        x[~valid],
        y[~valid],
        eval_X=(x[valid],),
        eval_y=(y[valid],),
        eval_metric="l1",
        callbacks=[lgb.early_stopping(EARLY_STOPPING_ROUNDS, verbose=False)],
    )
    return model.best_score_["valid_0"]["l1"], model.best_iteration_


def select_params(x: pd.DataFrame, y: pd.Series, valid: pd.Series, setting: str) -> dict:
    """Best parameters and tree count by validation MAE. `default` tunes only the tree count."""
    candidates = [DEFAULT_PARAMS]
    if setting == "tuned":
        candidates = [
            dict(zip(GRID, values, strict=True)) for values in itertools.product(*GRID.values())
        ]
    scored = []
    for params in candidates:
        valid_mae, n_trees = early_stopped(params, x, y, valid)
        scored.append({**params, "n_estimators": n_trees, "valid_mae_mw": valid_mae})
    return min(scored, key=lambda row: row["valid_mae_mw"])


def fit_predict(
    features: pd.DataFrame, train: pd.Series, scored: pd.Series, target: str, setting: str
) -> tuple[pd.Series, dict, pd.Series]:
    """One refit: choose params on the last 12 months of `train`, fit, forecast `scored` (MW)."""
    x, y = model_inputs(features, target)
    first_scored = features.index[scored][0].tz_convert(LOCAL_TZ)
    valid_start = (first_scored - VALIDATION_LENGTH).tz_convert("UTC")
    valid = pd.Series(features.index >= valid_start, index=features.index)[train]
    best = select_params(x[train], y[train], valid, setting)
    params = {key: best[key] for key in DEFAULT_PARAMS}
    model = make_model(params, best["n_estimators"]).fit(x[train], y[train])
    forecast = pd.Series(model.predict(x[scored]), index=x.index[scored])
    if target == "diff":
        forecast += features.loc[scored, LEVEL]
    importance = pd.Series(model.booster_.feature_importance("gain"), index=x.columns)
    return forecast, best, importance


def run_variant(
    features: pd.DataFrame, target: str, setting: str
) -> tuple[pd.Series, list[dict], pd.DataFrame]:
    """Yearly refit over SCORED_YEARS. Returns forecast (MW), chosen params, importances."""
    local_year = pd.Series(features.index.tz_convert(LOCAL_TZ).year, index=features.index)
    forecasts, chosen, importance = [], [], {}
    for year in SCORED_YEARS:
        start = pd.Timestamp(f"{year}-01-01", tz=LOCAL_TZ).tz_convert("UTC")
        train = train_mask(features.index, start)
        forecast, best, importance[year] = fit_predict(
            features, train, local_year == year, target, setting
        )
        forecasts.append(forecast)
        chosen.append({"year": year, **best})
    importances = pd.DataFrame(importance)
    return pd.concat(forecasts), chosen, importances / importances.sum()


def main() -> None:
    features = pd.read_parquet(PROCESSED_DIR / "features_load.parquet")
    features = features[features.index < TEST_START]  # never read the test year
    features = features.dropna(subset=[TARGET, *FEATURES])

    # Scales of rMAE and MASE: the similar-day reference, as in the baselines (ADR 0015).
    reference = baselines.forecasts(features[TARGET]).dropna()
    in_window = reference.index >= baselines.WINDOW_START
    rmae_scale = mae(reference["actual"][in_window], reference[baselines.REFERENCE][in_window])
    mase_scale = mae(reference["actual"][~in_window], reference[baselines.REFERENCE][~in_window])

    window = features[features.index >= baselines.WINDOW_START][[TARGET]]
    window = window.rename(columns={TARGET: "actual"})
    local_index = window.index.tz_convert(LOCAL_TZ)
    summary, all_chosen, all_importance = {}, [], {}
    for target, setting in itertools.product(TARGETS, ("default", "tuned")):
        name = f"{target}_{setting}"
        forecast, chosen, all_importance[name] = run_variant(features, target, setting)
        window[name] = forecast
        metrics = baselines.score(window, name, rmae_scale, mase_scale)
        metrics["bias_mw"] = float((window[name] - window["actual"]).mean())
        params = {
            "model": f"lightgbm_global_{name}",
            "deployable": True,
            "window": "2023-01-01/2025-01-01 Europe/Berlin",
            "scale_reference": baselines.REFERENCE,
            "mase_scale_period": "2019-01-08/2023-01-01 Europe/Berlin",
            "refit": "yearly, train = targets known at the cut-off of 1 Jan",
            "validation": "last 12 months of training rows, early stopping on MAE",
            "target": "load_mw" if target == "raw" else "load_mw - load_mw_mean_168h",
            "features": "+".join(FEATURES),
            "chosen": "; ".join(
                f"{c['year']}: leaves {c['num_leaves']}, min_child {c['min_child_samples']}, "
                f"lr {c['learning_rate']}, trees {c['n_estimators']}"
                for c in chosen
            ),
        }
        log_result(params, metrics, [str(IMPORTANCE_PATH), str(CHOSEN_PATH)])
        summary[name] = metrics
        all_chosen += [{"variant": name, **row} for row in chosen]

    pd.concat(all_importance, names=["variant", "feature"]).round(4).to_csv(IMPORTANCE_PATH)
    pd.DataFrame(all_chosen).round(3).to_csv(CHOSEN_PATH, index=False)
    names = list(summary)
    errors = window[names].sub(window["actual"], axis=0)
    print(f"Window 2023-2024: {len(window)} hours. rMAE scale {rmae_scale:.0f} MW")
    print(pd.DataFrame(summary).T.round(3).to_string())
    print(pd.DataFrame(all_chosen).round(3).to_string(index=False))
    print("Bias by year (MW):")
    print(errors.groupby(local_index.year).mean().round(0).to_string())
    print("Bias by month, 2023 (MW), check of day_of_year memorisation:")
    in_2023 = local_index.year == 2023
    print(errors[in_2023].groupby(local_index[in_2023].month).mean().round(0).T.to_string())
    print(f"Importances (gain share): {IMPORTANCE_PATH}")


if __name__ == "__main__":
    main()
