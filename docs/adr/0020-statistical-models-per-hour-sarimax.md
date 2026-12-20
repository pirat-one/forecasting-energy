# ADR 0020 — Statistical models (step 5c): per-hour SARIMAX, then MSTL + ARIMA

- **Status:** Accepted (2026-12-20). Part 1 (SARIMAX) done; part 2 (MSTL + ARIMA) open.
- **Builds on:** ADR 0014 (availability rules), ADR 0016 (per-hour structure), ADR 0018 (backtest,
  DM test), ADR 0019 (chosen model, test year closed)

## Context
Roadmap step 5 lists three model families; only linear (5a) and LightGBM (5b) were done.
Step 7 found that the daily mean residual of LightGBM is autocorrelated (ACF 0.52 at lag 1 day).
An ARIMA error term models this autocorrelation directly. Step 5c tests two statistical models
(owner's choice): **5c-1** per-hour SARIMAX with holiday features, and **5c-2** MSTL + ARIMA on the
hourly series. The cut-off limits ARIMA: at 12:00 on D−1, load of hours 00–08 of D−1 is known
(h + 4 h ≤ 12:00), so these hours are forecast 1 day ahead and hours 09–23 are 2 days ahead.

## Options — D1: model family (5c)
| | A. Per-hour SARIMAX (24 daily series) | B. MSTL + ARIMA on the hourly series |
|---|---|---|
| Pro | Fast; holiday features enter directly; same structure as 5a | The textbook multi-seasonal method; one model |
| Con | 24 models per refit; no information shared across hours | Holidays are hard to add; slow; long horizon (36–60 steps) |

## Options — D2: ARIMA order (5c-1)
| | A. Fixed (1,1,1)x(1,0,1,7) | B. AIC grid per hour and refit |
|---|---|---|
| Pro | About 12 min for 24 refits; stable; easy to explain | Adapts to each hour |
| Con | Not tuned per hour | About 3× the time; a test fit failed numerically (AIC 32), so selection is fragile |

## Options — D3: level shift (5c-1)
| | A. Level-difference target, d = 0 | B. Differencing, d = 1, raw load |
|---|---|---|
| Pro | Same handling as the winning models; only the model type changes | The classical ARIMA answer to a level shift |
| Con | Not the classical way | Model type and level handling change at once |

## Decision
**D1 = both, A first then B; D2 = A; D3 = B** (owner's choices).
- `src/models/statistical.py`: one SARIMAX(1,1,1)x(1,0,1,7) per local hour, exogenous holiday
  features and weekday dummies (as level effects), fitted once per monthly refit (ADR 0018).
- Forecasts: the Kalman filter with fixed parameters runs once over the series up to the end of
  the scored month. The k-day-ahead forecast of day d uses the predicted state from the data
  before day d − k + 1, moved k − 1 days forward. A test checks equality with a slow loop that
  re-filters only the known data for each day (k = 1 and 2).
- Shortcut: DST days (local hour missing or repeated) are taken by position in each hour's series.

## Consequences
- Results on 2023–2024, `uv run python -m src.evaluation.backtest` (about 20 min):

  | Model | MAE (MW) | RMSE (MW) | rMAE | MASE | Bias (MW) |
  |---|---|---|---|---|---|
  | linear diff | 1,619 | 2,241 | 0.664 | 0.697 | +6 |
  | SARIMAX | 1,425 | 1,986 | 0.584 | 0.613 | −9 |
  | LightGBM diff, default (chosen) | 1,411 | 1,838 | 0.579 | 0.607 | −62 |

- DM, multivariate: SARIMAX beats every linear model and LightGBM raw (p ≤ 0.013, L1).
  Against the chosen model: not significant with L1 (p 0.35), but the chosen model is
  significantly better with L2 (p 0.032). SARIMAX makes more large errors.
- The horizon decides the winner. Hours 00–08 (1 day ahead): SARIMAX MAE 1,162 MW, chosen model
  1,302 MW. Hours 09–23 (2 days ahead): SARIMAX 1,583 MW, chosen model 1,477 MW. The newest
  known value helps ARIMA much more than LightGBM, whose newest lag is 48 h.
- Day type (`reports/report_mae_by_day_type.csv`): SARIMAX is the best model on workdays
  (1,277 MW) and weekends (1,342 MW), but bad on national holidays (4,041 MW, chosen model 1,745)
  and the Christmas period (3,575 vs 2,057 MW). Linear models with the same holiday features
  are also bad there (3,513 MW): additive holiday effects per hour are too simple. A possible
  extra cause (not tested): with d = 1 the low load of a holiday enters the state of the next days.
- The chosen model stays LightGBM diff default (ADR 0019): equal on L1, better on L2.
  The results suggest a combination (SARIMAX for hours 00–08, or an ARIMA correction of the
  LightGBM residual), recorded as an idea, not done.
