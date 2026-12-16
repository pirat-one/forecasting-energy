"""Build the processed data of step 3: clean table, load features and CSV samples.

ADR 0005 (common schema), ADR 0007 (Parquet + CSV sample), ADR 0012 (outlier flag),
ADR 0014 (features and availability rules).

Run: uv run python -m src.features.build
"""

from pathlib import Path

import pandas as pd

from src.data import quality, smard
from src.features.calendar import calendar_features, holiday_features
from src.features.lags import LOAD_LAGS_HOURS, lag_features, level_feature

PROCESSED_DIR = Path("data/processed")
SAMPLE_DIR = Path("data/sample")
# Last week of March 2024, Monday to Sunday local time: it contains the 23-hour DST day.
SAMPLE_START = pd.Timestamp("2024-03-25", tz="Europe/Berlin").tz_convert("UTC")
SAMPLE_END = pd.Timestamp("2024-04-01", tz="Europe/Berlin").tz_convert("UTC")
# 2025 is the test set: the outlier flag is computed on 2019-2024 only.
TEST_START = pd.Timestamp("2025-01-01", tz="Europe/Berlin").tz_convert("UTC")


def clean_table(raw_dir: Path = smard.RAW_DIR) -> pd.DataFrame:
    """Join all SMARD series on a complete hourly UTC grid. Values are not changed.

    Missing hours stay as NaN, so that every later step sees them.
    """
    frames = [smard.load_series(series_id, raw_dir) for series_id in smard.SERIES]
    for frame in frames:
        if frame.index.duplicated().any():
            raise ValueError(f"Duplicate timestamps in {frame.columns[0]}")
    grid = pd.date_range(smard.PERIOD_START, smard.PERIOD_END, freq="h", inclusive="left")
    table = pd.concat(frames, axis=1).reindex(grid)
    table.index.name = "timestamp_utc"
    return table


def load_outlier_flag(load: pd.Series) -> pd.Series:
    """IQR k = 3.0 flag on the seasonal residual (ADR 0012), for 2019-2024; NA in 2025."""
    train = load[load.index < TEST_START].dropna()
    flags = quality.flag_outliers_iqr(quality.seasonal_residual(train))
    return flags.reindex(load.index).astype("boolean")


def load_features(table: pd.DataFrame) -> pd.DataFrame:
    """Target, calendar, holiday, lag and level features for the load model (Part 1)."""
    load = table["load_mw"]
    return pd.concat(
        [
            load,
            calendar_features(table.index),
            holiday_features(table.index),
            lag_features(load, LOAD_LAGS_HOURS),
            level_feature(load),
        ],
        axis=1,
    )


def write_outputs(name: str, frame: pd.DataFrame) -> None:
    """Write the full frame as Parquet and the sample week as CSV."""
    frame.to_parquet(PROCESSED_DIR / f"{name}.parquet")
    sample = frame[(frame.index >= SAMPLE_START) & (frame.index < SAMPLE_END)]
    sample.to_csv(SAMPLE_DIR / f"{name}_sample.csv")
    print(f"{name}: {frame.shape[0]} rows x {frame.shape[1]} columns, sample {len(sample)} rows")


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)

    table = clean_table()
    table["load_outlier_flag"] = load_outlier_flag(table["load_mw"])
    missing = table.drop(columns="load_outlier_flag").isna().sum()
    print("Missing values per column:", missing[missing > 0].to_dict() or "none")
    flagged = table["load_outlier_flag"]
    print(f"Load outliers 2019-2024: {int(flagged.sum())} hours ({flagged.mean():.1%})")
    write_outputs("smard_clean", table)

    features = load_features(table)
    write_outputs("features_load", features)


if __name__ == "__main__":
    main()
