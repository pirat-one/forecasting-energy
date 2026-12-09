# ADR 0007 — Processed data: Parquet plus a CSV sample

- **Status:** Accepted (2026-12-09)

## Context
Processed data must keep types and the UTC timezone. The owner also wants a readable check.

## Options
| | A. Parquet | B. CSV |
|---|---|---|
| Pro | Keeps types and timezone; small and fast | Readable in any editor |
| Con | Not readable by eye | Loses types; dates and timezone are parsed again at each read |

## Decision
**A, plus a CSV sample.** `data/processed/` holds Parquet files (not in git). A command exports a
fixed sample to `data/sample/` (in git): one week of every series, the week of the change to summer
time (last week of March 2024), because it contains the 23-hour day.

## Consequences
- The sample is never edited by hand. Tests use it as input without network access.
- The sample goes into git only after the SMARD licence check (ADR 0003).
