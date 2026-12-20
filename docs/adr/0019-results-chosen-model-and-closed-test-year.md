# ADR 0019 — Results of Part 1: chosen model (LightGBM diff, default) and the test year stays closed

- **Status:** Accepted (2026-12-20)
- **Builds on:** ADR 0009 (figures by command), ADR 0012 (outlier flags), ADR 0015 (metrics),
  ADR 0017 (LightGBM), ADR 0018 (rolling-origin backtest, DM test)

## Context
Step 7 reports the results of Part 1: a metrics table, error plots and a residual analysis.
It needs one chosen model for the residual analysis and the README. ADR 0018 shows that the
tuned and the default LightGBM diff are not significantly different (DM p 0.30 L1, 0.22 L2).
CLAUDE.md allows the test year 2025 only after the model is chosen. The statistical models
(statsmodels) of roadmap step 5 are not done yet.

## Options — D1: chosen model
| | A. LightGBM diff, default settings | B. LightGBM diff, tuned |
|---|---|---|
| Pro | No grid search at each refit; simpler to run and explain; agrees with the DM result | Lowest MAE (1,407 vs 1,411 MW) |
| Con | 4 MW higher MAE "on paper" | Extra complexity for a gain the DM test does not support; the chosen grid values change between refits |

## Options — D2: test year 2025
| | A. Keep 2025 closed | B. Score 2025 now, once |
|---|---|---|
| Pro | 2025 stays clean for a later statsmodels step and one final check of Part 1 | A real hold-out number in the README now |
| Con | The README shows only validation numbers (2023–2024), which are a little optimistic | After this, no later model can be picked on 2025 |

## Decision
**D1 = A, D2 = A** (owner's choices).
- `src/evaluation/report.py` reads `data/processed/backtest_forecasts.parquet` (ADR 0018). It
  fits no model and never reads 2025. It writes `reports/report_*.csv` and
  `reports/figures/*.png`.
- Error plots compare three forecasts: similar day (reference), linear diff (best linear) and
  the chosen model.
- Residual analysis of the chosen model: distribution, ACF of the daily mean residual,
  Ljung–Box test (lag 7), MAE by day type, MAE on outlier hours (ADR 0012), worst 10 days.

## Consequences
- Results on 2023–2024, `uv run python -m src.evaluation.report`: chosen model MAE 1,411 MW,
  RMSE 1,838 MW, rMAE 0.579, MASE 0.607, bias −62 MW. Better than every model except the tuned
  variant (DM p < 0.001, L1 and L2).
- Errors depend on the day type: workday 1,339 MW, weekend 1,494, bridge day 1,517,
  national holiday 1,745, Christmas period 2,057 MW. The similar-day reference fails much more
  on holidays (10,256 MW), so the calendar features carry most of the gain there.
- The residuals are close to symmetric (skewness 0.19) with heavier tails than a normal
  distribution (excess kurtosis 1.39); 9.9% of hours miss by more than 3,000 MW.
- The daily mean residual is autocorrelated: ACF 0.52 at lag 1, −0.23 at lag 7, Ljung–Box
  p < 0.001. Errors last a few days, because the newest load known at the cut-off is 40 h old
  (ADR 0014). The negative lag-7 value is consistent with the 168 h lag carrying last week's
  error into this week (not tested).
- The worst days are level errors: the whole day has one sign (|bias| = MAE). Outlier hours
  (810, 4.6% of the window) have MAE 2,201 MW against 1,373 MW for the other hours. Easter
  Sunday 2024 (21 of 24 hours flagged) is the worst day.
- MAE is highest at 10:00–16:00 local time, for all models.
- 2025 is scored once, at the end of Part 1, after the statsmodels step or after the owner
  decides to skip it. Done in ADR 0021: chosen model rMAE 0.628 on 2025.
