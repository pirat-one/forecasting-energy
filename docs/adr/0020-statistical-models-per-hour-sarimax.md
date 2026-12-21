# ADR 0020 — Statistical models (step 5c): per-hour SARIMAX, then MSTL + ARIMA

- **Status:** Accepted (2026-12-20). Part 1 (SARIMAX) and part 2 (MSTL + ARIMA) done.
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
| Con | 24 models per refit; no information shared across hours | Holidays are hard to add; slow; long horizon (16–39 hourly steps) |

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

## Options — D4: holidays (5c-2)
| | A. Pure MSTL + ARIMA, load only | B. ARIMA with the holiday regressors |
|---|---|---|
| Pro | The textbook method | Same holiday information as SARIMAX and LightGBM: a fair comparison |
| Con | Holidays look like normal days | Holidays still distort the MSTL seasons |

## Options — D5: ARIMA order (5c-2)
| | B. AIC grid at each refit | C. Fixed order, chosen by MAE on the validation year 2022 |
|---|---|---|
| Pro | The textbook method; no separate validation | Selects on the real horizon (16–39 h); 12 months; 2022 is before the backtest window |
| Con | AIC measures the 1-step fit, not our horizon | 2022 is unusual (energy crisis); about 15 min of compute |

Rejected without a test run: a yearly MSTL season (8,766 h). One MSTL fit takes 272 s instead of
6 s; the trend and d = 1 take the yearly pattern. A fixed order from one month (November 2022)
was rejected by the owner: one month is too little evidence.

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

## Decision — part 2 (MSTL + ARIMA)
**D4 = B, D5 = C** (owner's choices).
- `src/models/statistical.py`: MSTL with periods 24 h and 168 h on the training load; the seasons
  repeat the last fitted week until the next refit (seasonal naive). An ARIMA with the holiday
  regressors (no weekday dummies: the weekly season holds the weekday effect) models the rest.
- Horizon: at 12:00 on D−1 the newest known load is hour 08 of D−1, so the hours of day D are
  16–39 hourly steps ahead (16–38 and 16–40 on the DST days). The k-step Kalman forecast of part 1
  is called once per step count. Tests: step counts on DST days, no leakage after the cut-off,
  fast filter equals the slow loop at 16 steps.
- Order rule, fixed before the run: lowest 2022 MAE, but the simplest order within 1 % of it.
  `uv run python -m src.evaluation.arima_order` (`reports/arima_order_2022.csv`):

  | Order | MAE 2022 (MW) | Months won | MAE rank | AIC rank |
  |---|---|---|---|---|
  | (0,1,0) | 2,665 | 1 | 5 | 6 |
  | (1,1,0) | 2,680 | 0 | 6 | 5 |
  | (1,1,1) | 2,648 | 0 | 4 | 4 |
  | **(2,1,1)** chosen | 2,581 | 10 | 1 | 3 |
  | (2,1,2) | 2,586 | 0 | 3 | 1 |
  | (3,1,2) | 2,585 | 1 | 2 | 2 |

  AIC would choose (2,1,2). All orders are within 4 %: the order does not decide the result.

## Consequences — part 2
- Backtest 2023–2024: MAE 2,686 MW, RMSE 3,991 MW, **rMAE 1.101**, MASE 1.156, bias +184 MW.
  Worse than the similar-day reference, so it **fails the rule rMAE < 1**: not usable.
  DM: worse than SARIMAX and the chosen model in all 24 hours (L1 and L2).
- No bug found (the three tests above). The frozen season is not the main cause: MAE does not grow
  within the month (days 1–7: 2,809 MW, days 15–21: 2,432 MW, days 22–31: 2,918 MW).
- Diagnostics, `uv run python -m src.evaluation.mstl_diagnostics` (`reports/mstl_diagnostics.csv`).
  The error splits into a level part (daily mean error) and a shape part (the rest):

  | MAE (MW) | Normal: level | Normal: shape | Holiday: total | After holiday: total |
  |---|---|---|---|---|
  | MSTL + ARIMA | 1,969 | 1,137 | 7,219 | 11,394 |
  | SARIMAX | 1,038 | 792 | 3,808 | 2,262 |
  | LightGBM diff (chosen) | 1,090 | 833 | 1,901 | 2,230 |

  1. **Level, normal days.** The level error is about twice that of the other models; the shape
     error is only 1.4 times. With d = 1 the forecast carries the deseasonalised value of one hour
     (08:00 on D−1) to all 24 hours of day D; the 2022 table shows that a random walk (0,1,0) is
     almost as good as (2,1,1). SARIMAX uses the history of each hour, LightGBM the 168 h mean.
  2. **Holiday leak.** On the validation year 2022, 24 per-hour national-holiday regressors instead
     of one halve the error on the days after a holiday (11,087 → 5,618 MW) and leave normal days
     unchanged (2,191 → 2,202 MW). One daily coefficient cannot follow the holiday shape (small at
     night, large at midday); the rest enters the ARIMA level and d = 1 carries it into the next day.
     This also supports the untested idea of part 1.
- Even with perfect holidays, the normal-day MAE (2,268 MW) is far above SARIMAX (1,282) and the
  chosen model (1,369). The model is closed as a negative result; the chosen model is unchanged.
- **Update (ADR 0023):** with HAC variance the L2 result is p 0.076 (Holm 0.23): the chosen model
  is no longer significantly better than SARIMAX.
