# ADR 0016 — Linear model: per-hour OLS, yearly refit, level feature for the 2022 shift

- **Status:** Accepted (2026-12-16)
- **Builds on:** ADR 0012 (level shift), ADR 0014 (availability rules), ADR 0015 (reference, window)

## Context
Step 5a is the first model: a linear regression. Mean load fell from 57.6 GW (2021) to
52.3 GW (2023). The training years 2019–2022 are mostly at the old level, the scored window
2023–2024 is at the new level. Three questions: how to train before the step 6 backtest,
how to structure the model, and how to handle the level shift.

## Options — D0: training and scoring before step 6
| | A. Yearly refit | B. One fit |
|---|---|---|
| Pro | 2024 is forecast by a model that saw 2023 (new level); only 2 fits | Simplest |
| Con | A little more code | The model never sees post-shift data |

## Options — D1: model structure
| | A. 24 per-hour models | B. One global model, hour as one-hot |
|---|---|---|
| Pro | Each hour has its own weekday and holiday effects (as LEAR in `epftoolbox`) | One fit |
| Con | 24 fits with fewer rows each | Hour × weekday effects need many interaction columns |

## Options — D2: level-shift variants to compare
| | Control (lags only) | Level feature | Short window (from 2022-09-01) |
|---|---|---|---|
| Pro | Measures the problem; no new code | Steady signal of the current level; keeps all data | No old level in training |
| Con | Nothing against the pull to the old mean | One more feature to check for leakage | 4 months of training for 2023; no yearly seasonality |

## Decision
**D0 = A, D1 = A, D2 = control + level feature** (owner's choices; short window not run).
- `src/models/linear.py`: one `LinearRegression` (ordinary least squares, OLS) per local hour.
  Features: `load_mw_lag_48h`, `load_mw_lag_168h`, holiday features, `is_christmas_period`,
  6 weekday dummies (Monday is the base). Variant `level` adds `load_mw_mean_168h`.
- Level feature (`src/features/lags.py`): mean of the 168 hours that end at 08:00 on D−1,
  the newest load known at the cut-off. A test checks it for every hour 2019–2025.
- Training rows for scored year Y: target hours whose load is known at the cut-off of
  1 January of Y (the newest one is 08:00 on 31 December).

## Consequences
- Results on 2023–2024 (17,544 h), `uv run python -m src.models.linear`:

  | Variant | MAE (MW) | RMSE (MW) | rMAE | MASE | Bias (MW) |
  |---|---|---|---|---|---|
  | control | 1,773 | 2,357 | 0.727 | 0.763 | +486 |
  | level | 1,670 | 2,251 | 0.685 | 0.719 | +400 |

- Both variants beat the similar-day reference. The level feature gains 103 MW of MAE (6 %).
- Cause confirmed in the coefficients (`reports/linear_coefficients.csv`): the load
  coefficients sum to 0.83–0.85 in the control, so about 15 % of each forecast comes from the
  intercept, learned at the old level. With the level feature the sum is 0.87–0.88.
- A positive bias remains (+282 MW in 2024 with the level feature). LightGBM (step 5b) and the
  rolling backtest (step 6) must report the bias too.
- No yearly seasonality term: the 168 h lag and the level feature carry the season.
- The yearly refit is not the final validation; step 6 adds the rolling-origin backtest.
