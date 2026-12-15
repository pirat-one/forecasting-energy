"""Tests for src/evaluation: metrics against hand-computed values, and log_result. No network."""

import pandas as pd
import pytest

from src.evaluation.metrics import mae, rmse, scaled_mae
from src.evaluation.results import log_result

ACTUAL = pd.Series([10.0, 20.0, 30.0, 40.0])
FORECAST = pd.Series([12.0, 18.0, 30.0, 44.0])  # errors: -2, 2, 0, -4


def test_mae_by_hand() -> None:
    assert mae(ACTUAL, FORECAST) == pytest.approx(2.0)  # (2 + 2 + 0 + 4) / 4


def test_rmse_by_hand() -> None:
    assert rmse(ACTUAL, FORECAST) == pytest.approx(6.0**0.5)  # sqrt((4 + 4 + 0 + 16) / 4)


def test_scaled_mae_below_one_beats_the_reference() -> None:
    assert scaled_mae(ACTUAL, FORECAST, scale=4.0) == pytest.approx(0.5)


def test_log_result_appends_one_row_per_call_and_adds_new_columns(tmp_path) -> None:
    path = tmp_path / "results.csv"
    log_result({"model": "a"}, {"mae_mw": 1.0}, ["x.csv"], path=path)
    log_result({"model": "b"}, {"mae_mw": 2.0, "rmae": 0.9}, [], path=path)
    table = pd.read_csv(path)
    assert list(table["params.model"]) == ["a", "b"]
    assert list(table["metrics.mae_mw"]) == [1.0, 2.0]
    assert table["metrics.rmae"].isna().iloc[0]
    assert table["artifacts"].iloc[0] == "x.csv"
