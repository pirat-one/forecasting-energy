"""Rolling-origin backtest on 2023-2024 with a monthly refit and an expanding window (ADR 0018).

- Forecasts are made for every day with features known at 12:00 on D-1 (ADR 0002, 0014).
- Refit on the first day of each local month: the training rows are all target hours whose load
  is known at the cut-off of that day, back to 2019 (expanding window). The model then forecasts
  the whole month. 24 refits.
- Every model is a function `fit_predict(features, train, scored) -> forecast (MW)`.
- DM tests (src/evaluation/dm.py) compare every pair, with L1 (main) and L2 (check) loss.
  Holm correction only over CLAIMS (the pairs the README and ADRs report), per loss norm, and over
  the 24 hours of each pair of MAIN_PAIRS (ADR 0023). The full matrix stays raw: exploratory.

Run: uv run python -m src.evaluation.backtest   (needs: uv run python -m src.features.build)
"""

import itertools
from collections.abc import Callable
from functools import partial

import pandas as pd
from statsmodels.stats.multitest import multipletests

from src.evaluation import dm
from src.evaluation.results import log_result
from src.features.availability import LOCAL_TZ
from src.features.build import PROCESSED_DIR, TEST_START
from src.models import baselines, gbm, linear, statistical

FitPredict = Callable[[pd.DataFrame, pd.Series, pd.Series], pd.Series]
REFIT_STARTS = pd.date_range("2023-01-01", "2025-01-01", freq="MS", tz=LOCAL_TZ).tz_convert("UTC")
FORECASTS_PATH = PROCESSED_DIR / "backtest_forecasts.parquet"
GBM_PARAMS_PATH = baselines.REPORTS_DIR / "backtest_gbm_params.csv"
DM_PATH = baselines.REPORTS_DIR / "backtest_dm_multivariate.csv"
DM_HOURLY_PATH = baselines.REPORTS_DIR / "backtest_dm_univariate.csv"
DM_CLAIMS_PATH = baselines.REPORTS_DIR / "backtest_dm_claims.csv"
MAIN_PAIRS = [
    ("linear_level", "gbm_diff_tuned"),
    ("linear_diff", "gbm_diff_tuned"),
    ("sarimax", "gbm_diff_default"),
    ("mstl_arima", "gbm_diff_default"),
    ("mstl_arima", "sarimax"),
]
# Reported claims (forecast_1, forecast_2): "forecast 2 is more accurate than forecast 1".
CHOSEN = "gbm_diff_default"
CLAIMS = [
    *[(name, CHOSEN) for name in ("similar_day", "linear_control", "linear_level", "linear_diff")],
    ("gbm_raw_default", CHOSEN),
    ("gbm_raw_default", "gbm_raw_tuned"),
    ("gbm_diff_default", "gbm_diff_tuned"),
    ("linear_level", "linear_diff"),
    ("sarimax", CHOSEN),
    ("mstl_arima", CHOSEN),
]


def holm(p: pd.Series) -> pd.Series:
    """Holm-adjusted p-values (family-wise error rate)."""
    return pd.Series(multipletests(p, method="holm")[1], index=p.index)


def run(features: pd.DataFrame, fit_predict: FitPredict, starts: pd.DatetimeIndex) -> pd.Series:
    """Refit at each start; forecast the rows up to the next start. Returns the joined forecast."""
    forecasts = []
    for start, end in itertools.pairwise(starts):
        train = linear.train_mask(features.index, start)
        scored = pd.Series((features.index >= start) & (features.index < end), index=features.index)
        forecasts.append(fit_predict(features, train, scored))
    return pd.concat(forecasts)


def models(gbm_params: list[dict]) -> dict[str, FitPredict]:
    """All backtested models. LightGBM refits append their chosen params to `gbm_params`."""

    def gbm_model(features, train, scored, target, setting):
        forecast, best, _ = gbm.fit_predict(features, train, scored, target, setting)
        first = features.index[scored][0].tz_convert(LOCAL_TZ).strftime("%Y-%m")
        gbm_params.append({"model": f"gbm_{target}_{setting}", "refit": first, **best})
        return forecast

    linear_models = {f"linear_{v}": partial(linear.predict, variant=v) for v in linear.VARIANTS}
    linear_models["linear_diff"] = partial(linear.predict, variant="diff")
    gbm_models = {
        f"gbm_{t}_{s}": partial(gbm_model, target=t, setting=s)
        for t, s in itertools.product(gbm.TARGETS, ("default", "tuned"))
    }
    return {
        **linear_models,
        **gbm_models,
        "sarimax": statistical.fit_predict,
        "mstl_arima": statistical.mstl_arima_fit_predict,
    }


def dm_tables(
    window: pd.DataFrame, names: list[str]
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Multivariate p-values of every pair (row = forecast 1, column = forecast 2), the CLAIMS with
    raw and Holm p-values, and the univariate p-values per hour of MAIN_PAIRS (raw and Holm),
    for L1 and L2 loss."""
    actual = window["actual"]
    matrix = {
        (norm, row, column): dm.multivariate(actual, window[row], window[column], norm)
        for norm in (1, 2)
        for row, column in itertools.permutations(names, 2)
    }
    multivariate = pd.Series(matrix).unstack()
    multivariate.index.names = ["norm", "forecast_1"]
    hourly = {
        (norm, f"{first} vs {second}"): dm.univariate(actual, window[first], window[second], norm)
        for norm in (1, 2)
        for first, second in MAIN_PAIRS
    }
    hourly = pd.DataFrame(hourly)
    hourly = pd.concat({"raw": hourly, "holm": hourly.apply(holm)}, axis=1, names=["p"])
    claims = pd.DataFrame(
        [
            {"norm": norm, "forecast_1": f1, "forecast_2": f2, "p": matrix[(norm, f1, f2)]}
            for norm in (1, 2)
            for f1, f2 in CLAIMS
        ]
    )
    claims["p_holm"] = claims.groupby("norm")["p"].transform(holm)
    return multivariate[names], claims, hourly


def main() -> None:
    features = pd.read_parquet(PROCESSED_DIR / "features_load.parquet")
    features = features[features.index < TEST_START]  # never read the test year
    features = features.dropna(subset=[linear.TARGET, *gbm.FEATURES])
    rmae_scale, mase_scale = baselines.scales(features[linear.TARGET])

    window = baselines.forecasts(features[linear.TARGET])
    window = window[window.index >= baselines.WINDOW_START][["actual", baselines.REFERENCE]]
    gbm_params: list[dict] = []
    for name, fit_predict in models(gbm_params).items():
        window[name] = run(features, fit_predict, REFIT_STARTS)
        print(f"{name}: done")

    summary = {}
    for name in window.columns.drop("actual"):
        metrics = baselines.score(window, name, rmae_scale, mase_scale)
        metrics["bias_mw"] = float((window[name] - window["actual"]).mean())
        params = {
            "model": name,
            "deployable": True,
            "window": "2023-01-01/2025-01-01 Europe/Berlin",
            "scale_reference": baselines.REFERENCE,
            "refit": "rolling origin, monthly refit, expanding window from 2019",
        }
        paths = [FORECASTS_PATH, DM_PATH, DM_CLAIMS_PATH, DM_HOURLY_PATH]
        log_result(params, metrics, [str(path) for path in paths])
        summary[name] = metrics

    names = list(window.columns.drop("actual"))
    multivariate, claims, hourly = dm_tables(window, names)
    window.to_parquet(FORECASTS_PATH)
    multivariate.round(4).to_csv(DM_PATH)
    claims.round(4).to_csv(DM_CLAIMS_PATH, index=False)
    hourly.round(4).to_csv(DM_HOURLY_PATH)
    pd.DataFrame(gbm_params).round(3).to_csv(GBM_PARAMS_PATH, index=False)

    local_year = window.index.tz_convert(LOCAL_TZ).year
    errors = window[names].sub(window["actual"], axis=0)
    print(f"Window 2023-2024: {len(window)} hours, {len(REFIT_STARTS) - 1} refits")
    print(pd.DataFrame(summary).T.round(3).to_string())
    print("MAE by year (MW):")
    print(errors.abs().groupby(local_year).mean().round(0).T.to_string())
    print("Multivariate DM p-values, L1 (row = forecast 1, column = forecast 2):")
    print(multivariate.loc[1].round(3).to_string())
    print("Hours with p < 0.05 of 24 (univariate):")
    print((hourly < 0.05).sum().to_string())
    print("Reported claims, DM p-values (raw and Holm):")
    print(claims.round(3).to_string(index=False))
    print(f"Files: {FORECASTS_PATH}, {DM_PATH}, {DM_CLAIMS_PATH}, {DM_HOURLY_PATH}")
    print(f"       {GBM_PARAMS_PATH}")


if __name__ == "__main__":
    main()
