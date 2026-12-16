# ADR 0015 — Baselines, scored window and scaled metrics

- **Status:** Accepted (2026-12-15)
- **Builds on:** ADR 0002 (cut-off), ADR 0010 (`log_result`), ADR 0014 (availability rules)

## Context
Step 4 needs baselines that every model must beat. The usual "naive" and "seasonal naive 24 h"
copy load of D−1, but at 12:00 on D−1 the newest known load is the one of 08:00 (ADR 0014).
We also need a scored window and a scale for MASE.

Reference checked once (source code of `epftoolbox`, Lago, Marcjasz, De Schutter, Weron 2021,
*Forecasting day-ahead electricity prices: a review…*, Applied Energy 293, 116983):
- Standard naive of electricity price forecasting (EPF): Tuesday–Friday copy D−1,
  Saturday–Monday copy D−7.
- rMAE = MAE / MAE of the naive on the **same** period. MASE = MAE / MAE of the naive on the
  **in-sample** period.
- Model comparison: Diebold–Mariano (DM) test, univariate (per hour) or multivariate (24 h jointly).

Exploration on 2019–2024 (2025 not read): MAE of the 48 h lag by weekday is 7,600–11,200 MW on
Mon, Tue, Sat, Sun (it copies the wrong day type) and 2,000–3,000 MW on Wed–Fri.
The oracle 24 h lag (MAE 3,931 MW on 2023–2024) is worse than the 168 h lag (2,498 MW).

## Options — D0: "naive" baseline
| | A. Last known value, flat for all hours of D | B. No separate naive |
|---|---|---|
| Pro | The true naive for the information at the cut-off; catches broken pipelines | One baseline fewer |
| Con | Weak (ignores the daily shape) | No sanity floor |

## Options — D1: replacement of "seasonal naive 24 h"
| | A. Fixed 48 h lag | C. Similar-day: 48 h for Wed–Fri, else 168 h |
|---|---|---|
| Pro | Same rule as the features (ADR 0014) | Standard EPF naive moved from D−1 to D−2; best valid baseline |
| Con | Copies the wrong day type 4 days of 7 | Calendar logic; holidays not handled |

Also considered: mean of the last 3 weeks (worse than 168 h alone), local-clock lags (only DST days).

## Options — D1b: Wednesday in the similar-day rule
| | A. Wed–Fri use 48 h (Wed copies Mon) | B. Only Thu–Fri use 48 h |
|---|---|---|
| Pro | Faithful to the published benchmark; defined before looking at data | Better on Wednesdays in 2019–2022 (2,266 vs 2,822 MW) |
| Con | Loses about 80 MW of total MAE | A baseline fitted on data needs a defence |

## Options — D2: scored window
| | A. 2024 only | B. Each year 2019–2024 | C. 2023–2024 |
|---|---|---|---|
| Pro | Closest to 2025 | Shows regimes | After the 2022 level shift; each season twice |
| Con | One odd season can decide | Models cannot be scored on 2019 | Less training data before it |

## Options — D3: scale of the scaled MAE
| | A. Same period (rMAE) | B. In-sample (MASE) |
|---|---|---|
| Pro | Easy to read: 0.9 = 10 % better than the reference on the same days | Hyndman's definition; comparable across windows |
| Con | Scale changes with the window | Scale comes from the old regime |

## Decision
**D0 = A, D1 = C, D1b = A, D2 = C, D3 = A as main and B as a check** (owner's choices).
- Baselines (`src/models/baselines.py`): `flat_naive`, `seasonal_naive_168h`, `similar_day`,
  and `oracle_lag_24h` with `deployable = False`. `lag_48h` is a diagnostic only.
- **Reference = `similar_day`**, as in `epftoolbox`: it is the bar every model must beat, and the
  scale of both rMAE (2023–2024) and MASE (2019-01-08 to 2022). rMAE < 1 means "beats the bar".
- Scored window 2023-01-01 to 2025-01-01 (Europe/Berlin). Yearly table 2019–2024 and a weekday
  table are diagnostics (`reports/baselines_by_year.csv`, `reports/baselines_by_weekday.csv`).
- Step 6 adds the DM test for model comparisons (ROADMAP).

## Consequences
- Results on 2023–2024 (17,544 h): similar-day MAE 2,439 MW (rMAE 1.000, MASE 1.044);
  168 h 2,498 MW (1.024); flat naive 8,652 MW (3.547); oracle 3,931 MW (1.612).
- The two scales differ (2,439 vs 2,336 MW): the baseline was slightly better in 2019–2022.
- Weakness of the similar-day rule, kept as a finding: a Wednesday copies a Monday
  (2,972 vs 2,315 MW for the 168 h lag in 2023–2024). Models should learn it from `day_of_week`.
- The oracle 24 h lag leaks only for 09:00–23:00 local; 00:00–08:00 of D−1 is known at the cut-off.
- Our naive uses D−2, so rMAE values are not directly comparable with EPF papers.
- Lags are UTC shifts: on DST weeks the copied hour is the same local hour ± 1 (ADR 0014).
- `log_result()` appends; a re-run adds rows with the same metrics and a new `logged_at_utc`.
