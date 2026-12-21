"""Tests for src/evaluation/backtest: monthly refits, no training row after the cut-off."""

import pandas as pd

from src.evaluation import backtest
from src.features import availability


def local(text: str) -> pd.Timestamp:
    return pd.Timestamp(text, tz="Europe/Berlin").tz_convert("UTC")


INDEX = pd.date_range(local("2022-10-01"), local("2023-04-01"), freq="h", inclusive="left")
FEATURES = pd.DataFrame({"load_mw": 1.0}, index=INDEX)
STARTS = pd.date_range("2023-01-01", "2023-04-01", freq="MS", tz="Europe/Berlin")


def test_each_refit_trains_only_on_load_known_at_its_cutoff() -> None:
    seen = []

    def fake_model(features, train, scored):
        first_scored = features.index[scored][0]
        newest_known = availability.known_at("load_mw", features.index[train]).max()
        seen.append(newest_known <= availability.cutoff(pd.DatetimeIndex([first_scored]))[0])
        return pd.Series(0.0, index=features.index[scored])

    forecast = backtest.run(FEATURES, fake_model, STARTS.tz_convert("UTC"))
    assert seen == [True, True, True]  # 3 monthly refits
    assert forecast.index.equals(INDEX[INDEX >= local("2023-01-01")])  # each hour once


def test_training_window_expands_from_the_first_row() -> None:
    sizes = []

    def fake_model(features, train, scored):
        assert features.index[train][0] == INDEX[0]
        sizes.append(int(train.sum()))
        return pd.Series(0.0, index=features.index[scored])

    backtest.run(FEATURES, fake_model, STARTS.tz_convert("UTC"))
    assert sizes == sorted(sizes) and len(set(sizes)) == 3


def test_holm_matches_hand_computation() -> None:
    # sorted 0.01, 0.03, 0.04 -> x3, x2, x1 = 0.03, 0.06, 0.04 -> running max 0.03, 0.06, 0.06
    p = pd.Series([0.01, 0.04, 0.03], index=["a", "b", "c"])
    expected = pd.Series([0.03, 0.06, 0.06], index=["a", "b", "c"])
    pd.testing.assert_series_equal(backtest.holm(p), expected)
