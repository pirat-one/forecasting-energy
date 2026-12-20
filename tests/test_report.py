"""Tests for src/evaluation/report: day-type priority and the metrics table."""

import pandas as pd

from src.evaluation import report


def test_day_type_takes_the_most_special_label() -> None:
    features = pd.DataFrame(
        {
            "is_weekend": [0, 1, 1, 0, 1],
            "bridge_day_pop_share": [0.0, 0.0, 0.0, 0.4, 0.0],
            "is_christmas_period": [0, 0, 1, 0, 1],
            "is_national_holiday": [0, 0, 0, 0, 1],
        }
    )
    expected = ["workday", "weekend", "christmas period", "bridge day", "national holiday"]
    assert report.day_type(features).tolist() == expected


def test_results_table_keeps_the_latest_rolling_origin_row_per_model() -> None:
    row = {"metrics.rmse_mw": 1.0, "metrics.rmae": 0.5, "metrics.mase": 0.5, "metrics.bias_mw": 0.0}
    results = pd.DataFrame(
        [
            {"params.model": "m", "params.refit": "yearly", "metrics.mae_mw": 9.0, **row},
            {
                "params.model": "m",
                "params.refit": "rolling origin, a",
                "metrics.mae_mw": 2.0,
                **row,
            },
            {
                "params.model": "m",
                "params.refit": "rolling origin, b",
                "metrics.mae_mw": 3.0,
                **row,
            },
        ]
    )
    assert report.results_table(results)["mae_mw"].tolist() == [3.0]
