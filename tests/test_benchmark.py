"""Tests for src/evaluation/benchmark: DM test direction and the hourly table. No network."""

import numpy as np
import pandas as pd

from src.evaluation import benchmark


def test_compare_finds_the_better_forecast_in_both_tables() -> None:
    index = pd.date_range(pd.Timestamp("2024-03-01", tz="Europe/Berlin"), periods=60 * 24, freq="h")
    rng = np.random.default_rng(0)
    actual = pd.Series(rng.normal(55_000, 5_000, len(index)), index=index.tz_convert("UTC"))
    window = pd.DataFrame(
        {
            "actual": actual,
            benchmark.CHOSEN: actual + rng.normal(0, 3_000, len(index)),
            benchmark.TSO: actual + rng.normal(0, 1_000, len(index)),  # TSO is better
        }
    )
    p, hourly = benchmark.compare(window)
    assert p["p_tso_better_l1"] < 0.01 and p["p_chosen_better_l1"] > 0.99
    assert p["p_tso_better_l2"] < 0.01
    assert list(hourly.index) == list(range(24))
    assert (hourly["mae_mw_tso"] < hourly[f"mae_mw_{benchmark.CHOSEN}"]).all()
    assert (hourly["p_holm_tso_better_l1"] < 0.05).all()
