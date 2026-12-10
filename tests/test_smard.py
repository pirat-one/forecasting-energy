"""Tests for src/data/smard.py. No network: HTTP calls go to a fake session."""

import json

import pandas as pd

from src.data import smard

# Monday 2019-01-07 00:00 Europe/Berlin = 2019-01-06 23:00 UTC, in milliseconds.
WEEK_MS = 1546815600000
HOUR_MS = 3600 * 1000
WEEK_FILE = {"meta_data": {"version": 1}, "series": [[WEEK_MS, 50.0], [WEEK_MS + HOUR_MS, None]]}


class FakeResponse:
    def __init__(self, payload: dict) -> None:
        self.content = json.dumps(payload).encode()

    def json(self) -> dict:
        return json.loads(self.content)

    def raise_for_status(self) -> None:
        pass


class FakeSession:
    """Returns an index with two weeks inside the period and one week before it."""

    def __init__(self) -> None:
        self.urls: list[str] = []

    def get(self, url: str, timeout: int) -> FakeResponse:
        self.urls.append(url)
        if "index_" in url:
            old_week = WEEK_MS - 200 * smard.WEEK_MS
            return FakeResponse({"timestamps": [old_week, WEEK_MS, WEEK_MS + smard.WEEK_MS]})
        return FakeResponse(WEEK_FILE)


def test_weeks_in_period_drops_weeks_outside_the_period() -> None:
    start_ms = smard.PERIOD_START.value // 10**6
    end_ms = smard.PERIOD_END.value // 10**6
    weeks = [start_ms - 30 * smard.WEEK_MS, start_ms - smard.WEEK_MS + HOUR_MS, end_ms]
    assert smard.weeks_in_period(weeks) == [weeks[1]]


def test_download_skips_existing_files_and_writes_manifest(tmp_path) -> None:
    session = FakeSession()
    assert smard.download_series(410, raw_dir=tmp_path, session=session) == 2
    # Second run: only the index is requested, no file is downloaded again.
    session = FakeSession()
    assert smard.download_series(410, raw_dir=tmp_path, session=session) == 0
    assert len(session.urls) == 1
    manifest = pd.read_csv(tmp_path / "manifest.csv")
    assert list(manifest.columns) == smard.MANIFEST_COLUMNS
    assert len(manifest) == 2
    assert smard.check_manifest(tmp_path) == []


def test_check_manifest_detects_a_changed_file(tmp_path) -> None:
    smard.download_series(410, raw_dir=tmp_path, session=FakeSession())
    changed = next(smard.series_dir(410, tmp_path).glob("*.json"))
    changed.write_text("{}")
    assert smard.check_manifest(tmp_path) == [changed.relative_to(tmp_path).as_posix()]


def test_load_series_returns_common_schema(tmp_path) -> None:
    out_dir = smard.series_dir(410, tmp_path)
    out_dir.mkdir(parents=True)
    (out_dir / f"410_DE_hour_{WEEK_MS}.json").write_text(json.dumps(WEEK_FILE))
    frame = smard.load_series(410, raw_dir=tmp_path)
    assert frame.index.name == "timestamp_utc"
    assert str(frame.index.tz) == "UTC"
    assert list(frame.columns) == ["load_mw"]
    assert frame.index[0] == pd.Timestamp("2019-01-06 23:00", tz="UTC")
    assert frame["load_mw"].iloc[0] == 50.0
    assert frame["load_mw"].isna().iloc[1]  # SMARD null -> NaN


def test_period_has_61368_hours() -> None:
    hours = pd.date_range(smard.PERIOD_START, smard.PERIOD_END, freq="h", inclusive="left")
    assert len(hours) == 61368
