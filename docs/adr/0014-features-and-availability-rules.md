# ADR 0014 — Features: per-series availability rules, fixed lags, population-weighted holidays

- **Status:** Accepted (2026-12-11)
- **Amends:** ADR 0002 (the "newest known value is about 11:00 on D−1" consequence)

## Context
Step 3 builds the cleaned table and the load features. Three questions:
when is each value known, which lags are valid at the cut-off (12:00 Europe/Berlin on D−1),
and how to turn 16 sets of state holidays into features.

Facts checked once (Firecrawl, 2026-12-11):
- **Actual load:** the TSOs send it to ENTSO-E at the latest 1 h after the hour
  (Art. 6(1)(a) Regulation (EU) 543/2013). SMARD shows live data with a 3 h delay, and values
  can be revised later ([SMARD user handbook 09-2026](https://www.smard.de/resource/blob/221462/078c832e6e821e841b522f6d46d499af/smard-benutzerhandbuch-09-2026-data.pdf), §B1.3, §D2.1.1).
- **Day-ahead price:** published at the latest 1 h after the 12:00 gate closure (same handbook).
- **Day-ahead generation forecasts:** sent by 18:00 on D−1 (same handbook; confirms ADR 0003).
- **State population** on 31.12.2023: Destatis GENESIS table 12411-0010 (census 2022 basis).

## Options — D0: one availability rule or one rule per series
| | A. One rule for all series ("value at t is known at t + 2 h") | B. One rule per series |
|---|---|---|
| Pro | One line of code | Correct for each source; Part 2 reuses it |
| Con | Wrong for prices (D−1 prices are known on D−2) and for forecasts (published at 18:00 D−1) | A small function with three cases |

## Options — D1: lags valid at the cut-off
| | A. Fixed lags valid for every target hour (48 h, 168 h) | B. Lag depends on the hour (24 h if known, else 48 h) |
|---|---|---|
| Pro | One rule, one test, the same on DST days | Uses D−1 values for the early hours of D |
| Con | Never uses the most recent day | More code and edge cases; one feature means different things at different hours |

## Options — D2: regional holidays
| | A. Share of the 16 states with a holiday | B. Population-weighted share |
|---|---|---|
| Pro | No extra data | Closer to the effect on load (NRW ≠ Saarland) |
| Con | Treats all states the same | Needs 16 population figures |

## Decision
**D0 = B, D1 = A, D2 = B** (owner's choices).

Availability rules (`src/features/availability.py`), for a value of the hour that starts at *t*:
- `load_mw`: known at *t* + 1 h (end of the hour) + 3 h (SMARD delay) = *t* + 4 h.
  The newest known load at 12:00 on D−1 is the value of 08:00.
- `price_eur_mwh`: the prices of delivery day D are known at 13:00 on D−1.
- `*_forecast_mw`: known at 18:00 on D−1, after the cut-off (the open issue of Part 2).

Features (`src/features/`), all on the UTC index:
- Calendar (local time): `hour`, `day_of_week`, `month`, `day_of_year`, `is_weekend`.
- Holidays (local day): `is_national_holiday`, `holiday_pop_share`, `bridge_day_pop_share`
  (working Monday before a holiday Tuesday, or working Friday after a holiday Thursday, per state),
  `is_christmas_period` (22 Dec – 2 Jan, from the EDA, ADR 0012).
- Lags: `load_mw_lag_48h`, `load_mw_lag_168h`. `lag_features()` refuses a lag that breaks the
  availability rule.

## Consequences
- A test checks every lag against the rule for all hours 2019–2025. With the load rule the
  shortest valid lag is **40 h** (the last hour of a 25-hour day); 39 h fails.
- Lags are shifts in UTC hours. On DST weeks the 168 h lag is the same local hour ± 1.
  The test found a related case: a 24 h *price* lag is not known for the last hour of the
  25-hour day (24 UTC hours before it is 00:00 of day D). Part 2 must use 25 h or a local-clock lag.
- The rules use the latest published values; SMARD can revise them later. The backtest does not
  model data revisions (vintages). This is a known limitation.
- The load outlier flag (ADR 0012) is computed on 2019–2024 only and is NA in 2025 (test set).
  It is not a model feature.
- Bavaria uses the `holidays` subdivision `BY`, without Assumption Day (a holiday only in part of
  Bavaria). Population weights are fixed at 31.12.2023.
- Found in the clean table, for Part 2: every forecast series misses the first hour of each
  autumn DST Sunday (3 hours), and `total_generation_forecast_mw` misses 338 hours in 2023–2024.
  The values stay NaN; Part 2 decides how to treat them.
