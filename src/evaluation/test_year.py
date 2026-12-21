"""Test year 2025, scored once at the end of Part 1 (ADR 0021).

Same protocol as the backtest (ADR 0018): every deployable model, monthly refit, expanding
window from 2019, features known at 12:00 on D-1. The chosen model is fixed before this run
(ADR 0019): nothing is tuned or re-chosen on 2025.

Run: uv run python -m src.evaluation.test_year   (needs: uv run python -m src.features.build;
for the side-by-side table also uv run python -m src.evaluation.report)
"""

import pandas as pd

from src.evaluation import backtest, report
from src.evaluation.results import log_result
from src.features.availability import LOCAL_TZ
from src.features.build import PROCESSED_DIR, TEST_START
from src.models import baselines, gbm, linear

REFIT_STARTS = pd.date_range("2025-01-01", "2026-01-01", freq="MS", tz=LOCAL_TZ).tz_convert("UTC")
FORECASTS_PATH = PROCESSED_DIR / "test_forecasts.parquet"
METRICS_PATH = baselines.REPORTS_DIR / "test_metrics.csv"
DAY_TYPE_PATH = baselines.REPORTS_DIR / "test_mae_by_day_type.csv"
DM_PATH = baselines.REPORTS_DIR / "test_dm_multivariate.csv"
DM_HOURLY_PATH = baselines.REPORTS_DIR / "test_dm_univariate.csv"
DM_CLAIMS_PATH = baselines.REPORTS_DIR / "test_dm_claims.csv"


def main() -> None:
    features = pd.read_parquet(PROCESSED_DIR / "features_load.parquet")
    features = features.dropna(subset=[linear.TARGET, *gbm.FEATURES])
    rmae_scale, mase_scale = baselines.scales(features[linear.TARGET], TEST_START)

    window = baselines.forecasts(features[linear.TARGET])
    window = window[window.index >= TEST_START][["actual", baselines.REFERENCE]]
    for name, fit_predict in backtest.models([]).items():
        window[name] = backtest.run(features, fit_predict, REFIT_STARTS)
        print(f"{name}: done")

    names = list(window.columns.drop("actual"))
    rows = {}
    for name in names:
        metrics = baselines.score(window, name, rmae_scale, mase_scale)
        metrics["bias_mw"] = float((window[name] - window["actual"]).mean())
        params = {
            "model": name,
            "deployable": True,
            "window": "2025-01-01/2026-01-01 Europe/Berlin",
            "scale_reference": baselines.REFERENCE,
            # Not "rolling origin, ...": report.results_table keeps showing validation rows only.
            "refit": "test year 2025: monthly refit, expanding window from 2019",
        }
        log_result(params, metrics, [str(FORECASTS_PATH), str(METRICS_PATH), str(DM_PATH)])
        rows[name] = metrics

    table = pd.DataFrame(rows).T.add_prefix("test_")
    validation = pd.read_csv(baselines.REPORTS_DIR / "report_metrics.csv", index_col=0)
    table = table.join(validation[["mae_mw", "rmae"]].add_prefix("valid_"))
    table = table.sort_values("test_rmae", ascending=False).round(3)

    errors = window[names].sub(window["actual"], axis=0)
    types = report.day_type(features.reindex(window.index))
    by_type = errors.abs().groupby(types).mean().reindex(report.DAY_TYPES).round(0)
    by_type.insert(0, "hours", types.value_counts().reindex(report.DAY_TYPES))
    multivariate, claims, hourly = backtest.dm_tables(window, names)

    window.to_parquet(FORECASTS_PATH)
    table.to_csv(METRICS_PATH)
    by_type.to_csv(DAY_TYPE_PATH)
    multivariate.round(4).to_csv(DM_PATH)
    claims.round(4).to_csv(DM_CLAIMS_PATH, index=False)
    hourly.round(4).to_csv(DM_HOURLY_PATH)

    print(f"Test 2025: {len(window)} hours, {len(REFIT_STARTS) - 1} refits")
    print(table.to_string())
    print("MAE by day type (MW):")
    print(by_type[["hours", *report.SHOWN]].to_string())
    dm_chosen = pd.DataFrame(
        {
            "p_chosen_better_l1": multivariate.xs(1)[report.CHOSEN],
            "p_chosen_better_l2": multivariate.xs(2)[report.CHOSEN],
            "p_row_better_l1": multivariate.xs(1).loc[report.CHOSEN],
            "p_row_better_l2": multivariate.xs(2).loc[report.CHOSEN],
        }
    ).drop(report.CHOSEN)
    print(f"Multivariate DM p-values, {report.CHOSEN} against each model:")
    print(dm_chosen.round(3).to_string())
    print("Reported claims, DM p-values (raw and Holm):")
    print(claims.round(3).to_string(index=False))
    print(f"Files: {FORECASTS_PATH}, {METRICS_PATH}, {DAY_TYPE_PATH}")
    print(f"       {DM_PATH}, {DM_CLAIMS_PATH}, {DM_HOURLY_PATH}")


if __name__ == "__main__":
    main()
