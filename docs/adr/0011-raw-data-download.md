# ADR 0011 — Raw data download: all series in step 1, one raw file per SMARD week

- **Status:** Accepted (2026-12-10)

## Context
Step 1 builds the download in `src/data/smard.py`. SMARD serves each series as one JSON file per
week, plus an index file with the start time of each week. Two questions: which series to download
now, and how to store them in `data/raw/`.

## Options — D1: scope of step 1
| | A. All series of ADR 0003 now (6, then 7 with `3791`) | B. Load (410) only; the rest in Part 2 |
|---|---|---|
| Pro | Same code tested once; the 15-minute price check needs the price data anyway | Smaller step; follows the roadmap order exactly |
| Con | Step 1 is a little larger | Part 2 repeats step 1; a separate download for the price check |

## Options — D2: raw file layout
| | A. One file per SMARD week, unchanged | B. One merged file per series |
|---|---|---|
| Pro | "Raw = unchanged" rule holds; one checksum per downloaded file; re-runs skip per week | Fewer files |
| Con | Many small files (~366 per series; not in git) | Merging is already processing; not the original download |

## Decision
**D1 = A** and **D2 = A** (owner's choice).

- Files: `data/raw/smard/{id}_{region}_hour/{id}_{region}_hour_{week_start_ms}.json`.
- `data/raw/smard/manifest.csv`: one row per downloaded file (file, url, sha256, bytes, download time).
- Idempotent: an existing file is skipped. A file is written as `.tmp` and then renamed, so an
  interrupted run leaves no partial file.

## Consequences
- Check after the first run (2026-12-10): 6 × 366 files, 61,368 rows per series, a second run
  downloads 0 files, and all checksums match. Adding `3791` later downloaded only its 366 files.
- A weekly file that is not complete yet (the current week) would be kept as it is. This matters
  only for the daily batch job of Extension 1, which must download the last week again.
