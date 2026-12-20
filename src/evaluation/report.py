"""Step 7 results: metrics table, error plots and residual analysis of the backtest (ADR 0019).

Reads the step-6 forecasts (2023-2024, monthly refit); it fits no model and never reads 2025.
Chosen model: LightGBM diff with default settings (tuned is not significantly better, ADR 0018).

Run: uv run python -m src.evaluation.report   (needs: uv run python -m src.evaluation.backtest)
"""

import matplotlib.pyplot as plt
import pandas as pd
from scipy import stats
from statsmodels.graphics.tsaplots import plot_acf
from statsmodels.stats.diagnostic import acorr_ljungbox

from src.evaluation.backtest import FORECASTS_PATH
from src.features.availability import LOCAL_TZ
from src.features.build import PROCESSED_DIR
from src.models.baselines import REPORTS_DIR

CHOSEN = "gbm_diff_default"
SHOWN = ["similar_day", "linear_diff", CHOSEN]  # reference, best linear, chosen
FIGURES_DIR = REPORTS_DIR / "figures"
EXAMPLE_WEEK = ("2024-03-25", "2024-04-01")  # the data/sample week; Good Friday and Easter Monday
DAY_TYPES = ["workday", "weekend", "national holiday", "bridge day", "christmas period"]


def day_type(features: pd.DataFrame) -> pd.Series:
    """One label per hour. A day with more than one type takes the most special one."""
    label = pd.Series("workday", index=features.index)
    label[features["is_weekend"] == 1] = "weekend"
    label[features["bridge_day_pop_share"] > 0] = "bridge day"
    label[features["is_christmas_period"] == 1] = "christmas period"
    label[features["is_national_holiday"] == 1] = "national holiday"
    return label


def results_table(results: pd.DataFrame) -> pd.DataFrame:
    """Latest rolling-origin rows of reports/results.csv, one per model."""
    rolling = results[results["params.refit"].str.startswith("rolling origin", na=False)]
    table = rolling.drop_duplicates("params.model", keep="last").set_index("params.model")
    columns = [
        "metrics.mae_mw",
        "metrics.rmse_mw",
        "metrics.rmae",
        "metrics.mase",
        "metrics.bias_mw",
    ]
    table = table[columns].rename(columns=lambda c: c.removeprefix("metrics."))
    decimals = {"mae_mw": 0, "rmse_mw": 0, "rmae": 3, "mase": 3, "bias_mw": 0}
    return table.sort_values("rmae", ascending=False).round(decimals)


def residual_summary(residual: pd.Series, local_day: pd.Index, outlier: pd.Series) -> pd.Series:
    """Distribution of the hourly residual, autocorrelation of the daily mean residual and the
    MAE on hours flagged as load outliers (ADR 0012) against the other hours."""
    daily = residual.groupby(local_day).mean()
    return pd.Series(
        {
            "hours": len(residual),
            "bias_mw": residual.mean(),
            "std_mw": residual.std(),
            "skewness": stats.skew(residual),
            "excess_kurtosis": stats.kurtosis(residual),
            "p05_mw": residual.quantile(0.05),
            "p95_mw": residual.quantile(0.95),
            "share_abs_over_3000_mw": (residual.abs() > 3000).mean(),
            "daily_mean_acf_lag1": daily.autocorr(1),
            "daily_mean_acf_lag7": daily.autocorr(7),
            "daily_mean_ljungbox_p_lag7": acorr_ljungbox(daily, lags=[7])["lb_pvalue"].iloc[0],
            "outlier_hours": outlier.sum(),
            "mae_outlier_hours_mw": residual[outlier].abs().mean(),
            "mae_other_hours_mw": residual[~outlier].abs().mean(),
        }
    )


def plot_mae_by(errors: pd.DataFrame, groups: pd.Index, xlabel: str, path) -> None:
    table = errors[SHOWN].abs().groupby(groups).mean()
    ax = table.plot(marker="o", figsize=(9, 4))
    ax.set(xlabel=xlabel, ylabel="MAE (MW)", title=f"Backtest 2023-2024: MAE by {xlabel}")
    ax.grid(alpha=0.3)
    ax.figure.tight_layout()
    ax.figure.savefig(path, dpi=120)
    plt.close(ax.figure)


def plot_example_week(window: pd.DataFrame, path) -> None:
    local = window.tz_convert(LOCAL_TZ)
    week = local.loc[EXAMPLE_WEEK[0] : EXAMPLE_WEEK[1]].iloc[:-1]
    ax = week[["actual", *SHOWN]].plot(figsize=(11, 4), style=["k-", ":", "--", "-"])
    ax.set(xlabel="Europe/Berlin", ylabel="Load (MW)", title="Example week (Easter 2024)")
    ax.grid(alpha=0.3)
    ax.figure.tight_layout()
    ax.figure.savefig(path, dpi=120)
    plt.close(ax.figure)


def plot_residuals(residual: pd.Series, local_day: pd.Index, path) -> None:
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4))
    left.hist(residual, bins=80)
    left.set(xlabel="Forecast - actual (MW)", ylabel="Hours", title=f"{CHOSEN}: hourly residual")
    plot_acf(residual.groupby(local_day).mean(), lags=21, ax=right)
    right.set(xlabel="Lag (days)", title="ACF of the daily mean residual")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def main() -> None:
    window = pd.read_parquet(FORECASTS_PATH)
    features = pd.read_parquet(PROCESSED_DIR / "features_load.parquet").reindex(window.index)
    models = list(window.columns.drop("actual"))
    errors = window[models].sub(window["actual"], axis=0)
    local = window.index.tz_convert(LOCAL_TZ)
    local_day = pd.Index(local.date, name="local_day")
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    table = results_table(pd.read_csv(REPORTS_DIR / "results.csv"))
    table.to_csv(REPORTS_DIR / "report_metrics.csv")

    types = day_type(features)
    by_type = errors.abs().groupby(types).mean().reindex(DAY_TYPES).round(0)
    by_type.insert(0, "hours", types.value_counts().reindex(DAY_TYPES))
    by_type.to_csv(REPORTS_DIR / "report_mae_by_day_type.csv")

    clean = pd.read_parquet(PROCESSED_DIR / "smard_clean.parquet")
    outlier = clean["load_outlier_flag"].reindex(window.index).astype(bool)
    residual = errors[CHOSEN]
    summary = residual_summary(residual, local_day, outlier)
    summary["mean_actual_mw"] = window["actual"].mean()
    summary = summary.round(3)
    summary.to_csv(REPORTS_DIR / "report_residual_summary.csv", header=["value"])

    daily = errors[CHOSEN].abs().groupby(local_day).mean()
    worst = pd.DataFrame({"mae_mw": daily, "day_type": types.groupby(local_day).first()})
    worst = worst.nlargest(10, "mae_mw").round(0)
    worst.insert(1, "bias_mw", residual.groupby(local_day).mean().reindex(worst.index).round(0))
    worst["outlier_hours"] = outlier.groupby(local_day).sum().reindex(worst.index)
    worst.to_csv(REPORTS_DIR / "report_worst_days.csv")

    plot_mae_by(
        errors, pd.Index(local.hour, name="hour"), "local hour", FIGURES_DIR / "mae_by_hour.png"
    )
    months = pd.Index(local.strftime("%Y-%m"), name="month")
    plot_mae_by(errors, months, "month", FIGURES_DIR / "mae_by_month.png")
    plot_example_week(window, FIGURES_DIR / "example_week.png")
    plot_residuals(residual, local_day, FIGURES_DIR / "residuals.png")

    print("Metrics (2023-2024, rolling origin):")
    print(table.to_string())
    print("MAE by day type (MW):")
    print(by_type[["hours", *SHOWN]].to_string())
    print(f"Residuals of {CHOSEN}:")
    print(summary.to_string())
    print("Worst days:")
    print(worst.to_string())
    print(f"Files: {REPORTS_DIR}/report_*.csv, {FIGURES_DIR}/*.png")


if __name__ == "__main__":
    main()
