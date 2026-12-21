"""Step 8b: professional benchmark, the TSO day-ahead total load forecast (ADR 0024).

SMARD filter 411 equals the ENTSO-E day-ahead total load forecast of Germany (A65, checked to
0 MW). It is scored on the same hours as our models: the backtest 2023-2024 (ADR 0018) and the
test year 2025 (ADR 0021). The script reads the saved forecasts: it fits no model and chooses
nothing. The DM tests (HAC variance, ADR 0023) compare the chosen model with the TSO forecast.
They are a separate family: the Holm p-values of ADR 0023 do not change.

Run: uv run python -m src.evaluation.benchmark
     (needs: uv run python -m src.evaluation.backtest and uv run python -m src.evaluation.test_year)
"""

import pandas as pd

from src.evaluation import backtest, dm, test_year
from src.evaluation.results import log_result
from src.features.availability import LOCAL_TZ
from src.features.build import PROCESSED_DIR, TEST_START
from src.models import baselines, gbm, linear

TSO = "tso"
CHOSEN = backtest.CHOSEN
METRICS_PATH = baselines.REPORTS_DIR / "benchmark_metrics.csv"
DM_PATH = baselines.REPORTS_DIR / "benchmark_dm.csv"
HOURLY_PATH = baselines.REPORTS_DIR / "benchmark_hourly.csv"
# window -> (saved forecasts, start of the rMAE window, log label)
WINDOWS = {
    "2023-2024": (backtest.FORECASTS_PATH, baselines.WINDOW_START, "2023-01-01/2025-01-01"),
    "2025": (test_year.FORECASTS_PATH, TEST_START, "2025-01-01/2026-01-01"),
}


def compare(window: pd.DataFrame) -> tuple[pd.Series, pd.DataFrame]:
    """DM p-values of CHOSEN against TSO, both directions, for L1 and L2 (one per norm), and per
    local hour: MAE of both and L1 p-values with a Holm correction over the 24 hours."""
    actual = window["actual"]
    p = {}
    for norm in (1, 2):
        p[f"p_chosen_better_l{norm}"] = dm.multivariate(actual, window[TSO], window[CHOSEN], norm)
        p[f"p_tso_better_l{norm}"] = dm.multivariate(actual, window[CHOSEN], window[TSO], norm)
    hour = window.index.tz_convert(LOCAL_TZ).hour
    errors = window[[CHOSEN, TSO]].sub(actual, axis=0).abs()
    hourly = errors.groupby(hour).mean().add_prefix("mae_mw_")
    hourly.index.name = "hour"
    chosen_better = dm.univariate(actual, window[TSO], window[CHOSEN], 1)
    tso_better = dm.univariate(actual, window[CHOSEN], window[TSO], 1)
    hourly["p_holm_chosen_better_l1"] = backtest.holm(chosen_better)
    hourly["p_holm_tso_better_l1"] = backtest.holm(tso_better)
    return pd.Series(p), hourly


def main() -> None:
    features = pd.read_parquet(PROCESSED_DIR / "features_load.parquet")
    features = features.dropna(subset=[linear.TARGET, *gbm.FEATURES])
    tso = pd.read_parquet(PROCESSED_DIR / "smard_clean.parquet")["tso_load_forecast_mw"]

    metrics_rows, dm_rows, hourly_tables = [], {}, {}
    for name, (path, start, label) in WINDOWS.items():
        load = features[linear.TARGET]
        if name == "2023-2024":
            load = load[load.index < TEST_START]  # as in backtest.main: never read 2025
        rmae_scale, mase_scale = baselines.scales(load, start)
        window = pd.read_parquet(path)
        window[TSO] = tso.reindex(window.index)
        if window[TSO].isna().any():
            raise ValueError(f"TSO forecast missing in {name}: {window[TSO].isna().sum()} hours")

        for model in window.columns.drop("actual"):
            metrics = baselines.score(window, model, rmae_scale, mase_scale)
            metrics["bias_mw"] = float((window[model] - window["actual"]).mean())
            metrics_rows.append({"window": name, "model": model, **metrics})
        # The loop ends with TSO, the last column: log its metrics.
        log_result(
            {
                "model": TSO,
                # Publication time not verified against the 12:00 cut-off (ADR 0024).
                "deployable": False,
                "window": f"{label} Europe/Berlin",
                "scale_reference": baselines.REFERENCE,
                "refit": "none: TSO day-ahead forecast, SMARD filter 411",
            },
            metrics,
            [str(METRICS_PATH), str(DM_PATH), str(HOURLY_PATH)],
        )
        dm_rows[name], hourly_tables[name] = compare(window)

    metrics = pd.DataFrame(metrics_rows).set_index(["window", "model"])
    shown = metrics.loc[(slice(None), [baselines.REFERENCE, CHOSEN, TSO]), :]
    decimals = {"mae_mw": 0, "rmse_mw": 0, "rmae": 3, "mase": 3, "bias_mw": 0}
    metrics.round(decimals).to_csv(METRICS_PATH)
    dm_table = pd.DataFrame(dm_rows).T.rename_axis("window")
    dm_table.round(4).to_csv(DM_PATH)
    hourly = pd.concat(hourly_tables, names=["window"])
    hourly.round(4).to_csv(HOURLY_PATH)

    print(shown.round(decimals).to_string())
    print(f"DM p-values, {CHOSEN} against {TSO} (daily mean loss, HAC):")
    print(dm_table.round(4).to_string())
    for name, table in hourly_tables.items():
        tso_hours = table.index[table["p_holm_tso_better_l1"] < 0.05].tolist()
        chosen_hours = table.index[table["p_holm_chosen_better_l1"] < 0.05].tolist()
        print(f"{name}: Holm p < 0.05, TSO better in hours {tso_hours}; chosen in {chosen_hours}")
    print(f"Files: {METRICS_PATH}, {DM_PATH}, {HOURLY_PATH}")


if __name__ == "__main__":
    main()
