"""Choose the ARIMA order of MSTL + ARIMA on the validation year 2022 (ADR 0020, D5 = C).

- Same scheme as the backtest (ADR 0018): monthly refit, expanding window from 2019, forecasts
  16-39 h after the newest known load. 2022 is before the backtest window: no leakage into it.
- Rule, fixed before the run: lowest 2022 MAE; but take an order with fewer parameters (p + q)
  if its MAE is within 1 % of the best.
- Check (not used for the choice): the mean AIC of each order over the 12 refits.

Run: uv run python -m src.evaluation.arima_order   (about 15 min; needs src.features.build)
"""

from functools import partial

import pandas as pd

from src.evaluation.backtest import run
from src.features.availability import LOCAL_TZ
from src.features.build import PROCESSED_DIR
from src.models import baselines, statistical
from src.models.linear import TARGET

ORDERS = [(0, 1, 0), (1, 1, 0), (1, 1, 1), (2, 1, 1), (2, 1, 2), (3, 1, 2)]
STARTS = pd.date_range("2022-01-01", "2023-01-01", freq="MS", tz=LOCAL_TZ).tz_convert("UTC")
TOLERANCE = 0.01
OUTPUT_PATH = baselines.REPORTS_DIR / "arima_order_2022.csv"


def choose(table: pd.DataFrame) -> str:
    """Apply the rule: the simplest order whose MAE is within TOLERANCE of the best MAE."""
    close = table[table["mae_mw"] <= table["mae_mw"].min() * (1 + TOLERANCE)]
    return close.sort_values(["n_params", "mae_mw"]).index[0]


def main() -> None:
    features = pd.read_parquet(PROCESSED_DIR / "features_load.parquet")
    features = features[features.index < STARTS[-1]]  # 2019-2022 only
    rows, monthly = {}, {}
    for order in ORDERS:
        aic: list[float] = []
        fit_predict = partial(statistical.mstl_arima_fit_predict, order=order, aic_log=aic)
        forecast = run(features, fit_predict, STARTS)
        error = (forecast - features.loc[forecast.index, TARGET]).abs()
        name = str(order)
        monthly[name] = error.groupby(error.index.tz_convert(LOCAL_TZ).month).mean()
        rows[name] = {
            "n_params": order[0] + order[2],
            "mae_mw": error.mean(),
            "mean_aic": sum(aic) / len(aic),
        }
        print(f"{name}: MAE {error.mean():,.0f} MW")

    table = pd.DataFrame(rows).T
    monthly = pd.DataFrame(monthly)
    table["months_won"] = monthly.idxmin(axis=1).value_counts().reindex(table.index, fill_value=0)
    table["aic_rank"] = table["mean_aic"].rank().astype(int)
    table["mae_rank"] = table["mae_mw"].rank().astype(int)
    table.round(1).to_csv(OUTPUT_PATH)
    print(table.round(1).to_string())
    print("MAE by month (MW):")
    print(monthly.round(0).to_string())
    print(f"Chosen by the rule: {choose(table)}  (AIC would choose {table['mean_aic'].idxmin()})")
    print(f"File: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
