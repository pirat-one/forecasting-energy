# ADR 0003 — Data source: SMARD, period 2019–2025

- **Status:** Accepted (2026-12-09). Open checks closed in step 1 (2026-12-10).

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
- **Series:** load `410` (DE); price `4169` (DE-LU); generation forecasts `122`, `123`, `3791`,
  `125`, `5097` (DE-LU). `3791` was added in step 1 (owner's choice, 2026-12-10).
  Meaning (checked on the data in step 1): `122` total forecast generation; `123` wind onshore;
  `3791` wind offshore; `125` solar; `5097` wind + solar = 123 + 3791 + 125 (max. difference
  0.01 MW). Download a series directly; do not compute it from other series (nulls and rounding differ).
- **Not downloaded:** `715` "other" forecast generation (all sources except wind and solar; no split
  by fuel). `715` = 122 − 5097 (max. difference 0.01 MW), but `715` has 946 null hours and
  122 − 5097 has 339. Decide in Part 2 if it is needed.

## Consequences
- **Closed check — 15-minute prices (step 1):** since 2025-10-01 the day-ahead auction uses
  15-minute products ([SMARD news, 2025-10-10](https://www.smard.de/en/15-minute-wholesale-prices-available-218078)).
  SMARD still publishes series `4169` with resolution `hour`. Its value is the mean of the four
  15-minute prices (checked on the data: 82.95, 69.03, 70.04, 58.13 → 70.04 on 2025-10-19 22:00 UTC).
  No own aggregation is needed. The 2025 test set (Part 2) therefore forecasts an hourly mean price.
- **Closed check — licence (step 1):** SMARD market data is under CC BY 4.0. Attribution text:
  "Bundesnetzagentur | SMARD.de" ([SMARD Datennutzung](https://www.smard.de/home/datennutzung)).
  The page says that the licence of wholesale prices is under legal review (procedure "HEDWIG").
  Check this page again before price data goes into `data/sample/` (Part 2).
- **Open issue for Part 2 — publication time of the forecasts:** SMARD says that the TSOs report
  the day-ahead generation forecasts at 18:00 on D−1
  ([SMARD Prognosedaten](https://www.smard.de/page/home/wiki-article/446/206258/prognosedaten)).
  This is after the cut-off (12:00 D−1, ADR 0002). The stored values are therefore not known at the
  cut-off. Part 2 must decide how to treat them (new ADR) before it uses them as features.
- The cloud environment must allow the host `www.smard.de`.
