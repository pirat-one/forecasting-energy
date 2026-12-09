# ADR 0005 — Data layer: one module per source, common schema

- **Status:** Accepted (2026-12-09)

## Context
Part 3 adds a second data source (ENTSO-E). The rest of the pipeline must not change.

## Options
| | A. One module per source, same output schema | B. SMARD code directly in the pipeline |
|---|---|---|
| Pro | Part 3 adds only one file | Less code today |
| Con | A little more work at the start | Part 3 requires rewriting finished code |

## Decision
**A.** `src/data/smard.py` now, `src/data/entsoe.py` in Part 3. No abstract classes: only a rule
on the output format, enforced by a test.

## Consequences
- Common schema: a `pandas.DataFrame` with a UTC `DatetimeIndex` named `timestamp_utc` and
  standard column names with units (for example `load_mw`, `price_eur_mwh`, `wind_onshore_forecast_mw`).
