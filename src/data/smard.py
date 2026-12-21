"""SMARD data: download raw weekly files and load them in the common schema.

ADR 0003 (source and period), ADR 0005 (common schema), ADR 0011 (raw file layout).
Data licence: CC BY 4.0, attribution "Bundesnetzagentur | SMARD.de".

Run: uv run python -m src.data.smard
"""

import csv
import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import requests

BASE_URL = "https://www.smard.de/app/chart_data"
RAW_DIR = Path("data/raw/smard")
RESOLUTION = "hour"

# Period of ADR 0003: 2019-01-01 to 2025-12-31 in local market time. End is exclusive.
PERIOD_START = pd.Timestamp("2019-01-01", tz="Europe/Berlin").tz_convert("UTC")
PERIOD_END = pd.Timestamp("2026-01-01", tz="Europe/Berlin").tz_convert("UTC")

# SMARD filter id -> (region, column name in the common schema).
SERIES = {
    410: ("DE", "load_mw"),
    # TSO day-ahead total load forecast, Germany without Luxembourg = ENTSO-E A65 (ADR 0024).
    # Benchmark only: its publication time is not verified, so it is not a model feature.
    411: ("DE", "tso_load_forecast_mw"),
    4169: ("DE-LU", "price_eur_mwh"),
    122: ("DE-LU", "total_generation_forecast_mw"),
    123: ("DE-LU", "wind_onshore_forecast_mw"),
    3791: ("DE-LU", "wind_offshore_forecast_mw"),
    125: ("DE-LU", "solar_forecast_mw"),
    5097: ("DE-LU", "wind_solar_forecast_mw"),
}

MANIFEST_COLUMNS = ["file", "url", "sha256", "bytes", "downloaded_at_utc"]
WEEK_MS = 7 * 24 * 3600 * 1000


def series_dir(series_id: int, raw_dir: Path = RAW_DIR) -> Path:
    region, _ = SERIES[series_id]
    return raw_dir / f"{series_id}_{region}_{RESOLUTION}"


def week_url(series_id: int, week_start_ms: int) -> str:
    region, _ = SERIES[series_id]
    name = f"{series_id}_{region}_{RESOLUTION}_{week_start_ms}.json"
    return f"{BASE_URL}/{series_id}/{region}/{name}"


def weeks_in_period(timestamps_ms: list[int]) -> list[int]:
    """Keep the weekly files that overlap the period. A week can hold up to 169 hours (DST)."""
    start_ms = PERIOD_START.value // 10**6
    end_ms = PERIOD_END.value // 10**6
    return [t for t in timestamps_ms if t < end_ms and t + WEEK_MS + 3600 * 1000 > start_ms]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def download_series(
    series_id: int, raw_dir: Path = RAW_DIR, session: requests.Session | None = None
) -> int:
    """Download the missing weekly files of one series. Return the number of new files.

    Existing files are skipped, so a second run downloads nothing (idempotent).
    Each new file gets one row in manifest.csv.
    """
    session = session or requests.Session()
    region, _ = SERIES[series_id]
    index_url = f"{BASE_URL}/{series_id}/{region}/index_{RESOLUTION}.json"
    response = session.get(index_url, timeout=30)
    response.raise_for_status()
    weeks = weeks_in_period(response.json()["timestamps"])

    out_dir = series_dir(series_id, raw_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = raw_dir / "manifest.csv"
    new_files = 0
    for week_start_ms in weeks:
        url = week_url(series_id, week_start_ms)
        path = out_dir / url.rsplit("/", 1)[1]
        if path.exists():
            continue
        response = session.get(url, timeout=30)
        response.raise_for_status()
        # Write to a temporary file first: an interrupted run leaves no partial file.
        tmp_path = path.with_suffix(".tmp")
        tmp_path.write_bytes(response.content)
        tmp_path.rename(path)
        _append_manifest_row(manifest, path, url, raw_dir)
        new_files += 1
        time.sleep(0.1)  # Be polite to the SMARD server.
    return new_files


def _append_manifest_row(manifest: Path, path: Path, url: str, raw_dir: Path) -> None:
    is_new = not manifest.exists()
    with manifest.open("a", newline="") as f:
        writer = csv.writer(f)
        if is_new:
            writer.writerow(MANIFEST_COLUMNS)
        writer.writerow(
            [
                path.relative_to(raw_dir).as_posix(),
                url,
                sha256(path),
                path.stat().st_size,
                datetime.now(UTC).isoformat(timespec="seconds"),
            ]
        )


def check_manifest(raw_dir: Path = RAW_DIR) -> list[str]:
    """Return the files whose checksum is different from the manifest, or that are missing."""
    with (raw_dir / "manifest.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    return [
        row["file"]
        for row in rows
        if not (raw_dir / row["file"]).exists() or sha256(raw_dir / row["file"]) != row["sha256"]
    ]


def parse_week(path: Path) -> pd.Series:
    """Read one SMARD weekly file. Timestamps are milliseconds since 1970 in UTC."""
    points = json.loads(path.read_text())["series"]
    index = pd.to_datetime([p[0] for p in points], unit="ms", utc=True)
    values = [float("nan") if p[1] is None else p[1] for p in points]
    return pd.Series(values, index=index, dtype="float64")


def load_series(series_id: int, raw_dir: Path = RAW_DIR) -> pd.DataFrame:
    """Load one series in the common schema (ADR 0005), cut to the period of ADR 0003.

    Duplicate timestamps are kept, so that the caller can detect them.
    """
    _, column = SERIES[series_id]
    files = sorted(series_dir(series_id, raw_dir).glob("*.json"))
    values = pd.concat([parse_week(path) for path in files]).sort_index()
    values = values[(values.index >= PERIOD_START) & (values.index < PERIOD_END)]
    frame = values.to_frame(column)
    frame.index.name = "timestamp_utc"
    return frame


def main() -> None:
    expected = pd.date_range(PERIOD_START, PERIOD_END, freq="h", inclusive="left")
    print(f"Period {PERIOD_START} to {PERIOD_END} (exclusive): {len(expected)} expected hours")
    for series_id in SERIES:
        new_files = download_series(series_id)
        frame = load_series(series_id)
        column = frame.columns[0]
        print(
            f"{series_id:>5} {column:<30} new files {new_files:>3} | rows {len(frame)} | "
            f"duplicates {frame.index.duplicated().sum()} | "
            f"missing hours {len(expected.difference(frame.index))} | "
            f"null values {frame[column].isna().sum()} | "
            f"{frame.index.min()} to {frame.index.max()}"
        )
    bad = check_manifest()
    print(f"Manifest check: {len(bad)} files with a wrong or missing checksum")


if __name__ == "__main__":
    main()
