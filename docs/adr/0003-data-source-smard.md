# ADR 0003 — Data source: SMARD, period 2019–2025

- **Status:** Accepted (2026-12-09). One check is open (see Consequences).

## Context
Two public sources exist: SMARD (Bundesnetzagentur, Germany) and the ENTSO-E Transparency Platform.
The owner prefers a source without a token for the main parts.

## Options
| | A. SMARD (DE-LU) | B. ENTSO-E Transparency (e.g. Italy) |
|---|---|---|
| Pro | No token; simple JSON over HTTP; load, price and renewable forecasts in one place (supports ADR 0002) | Official European source; all bidding zones |
| Con | Foreign market; unofficial API documentation; values can be revised | Token required; XML API with request limits and maximum ranges |

## Decision
**A.** SMARD for Parts 1 and 2. ENTSO-E for the short Part 3 (owner has a token).

- **Period:** 2019-01-01 to 2025-12-31 (61,368 hours).
- **Test set:** calendar year 2025.
- **Series:** load `410` (DE); price `4169` (DE-LU); generation forecasts `122`, `123`, `125`, `5097` (DE-LU).

## Consequences
- **Open check (step 1):** since 2025-10-01 the day-ahead market uses 15-minute products. Verify
  how SMARD publishes the hourly price after that date. If aggregation is needed, propose 2 options.
- **Open check (step 1):** verify the SMARD data licence and its attribution text before any data
  file goes into git.
- The cloud environment must allow the host `www.smard.de`.
