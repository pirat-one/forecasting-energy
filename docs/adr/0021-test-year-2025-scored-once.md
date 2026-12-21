# ADR 0021 — Test year 2025: all deployable models, scored once with the backtest protocol

- **Status:** Accepted (2026-12-20)
- **Builds on:** ADR 0015 (metrics), ADR 0018 (rolling-origin backtest, DM test),
  ADR 0019 (chosen model, closed test year), ADR 0020 (statistical models)

## Context
Step 5c is done, so ADR 0019 allows to open the test year 2025 once and close Part 1.
The chosen model stays LightGBM diff, default settings (ADR 0019). Two questions are open:
which models to score on 2025, and how to refit them during 2025.

## Options — D1: models scored on 2025
| | A. Chosen model + similar-day reference | B. All deployable models of the backtest |
|---|---|---|
| Pro | One prediction, one test; fast | Shows whether the validation ranking holds on new data |
| Con | Nothing new about the other models | Temptation to re-choose the model on 2025 (selection leakage); slower (SARIMAX, MSTL) |

## Options — D2: refit during 2025
| | A. Monthly refit, expanding window (ADR 0018) | B. One fit on 2019–2024, frozen |
|---|---|---|
| Pro | Same protocol as validation: a fair comparison; matches production use | Simplest pure hold-out |
| Con | 2025 actuals enter later refits (valid: known at the cut-off) | Different protocol from validation; drift raises the error |

## Decision
**D1 = B, D2 = A** (owner's choices).
- `src/evaluation/test_year.py` runs every model of `backtest.models()` with 12 monthly refits
  (2025-01 to 2025-12, Europe/Berlin). The training window starts in 2019.
- rMAE scale: similar-day MAE on 2025. MASE scale: similar-day MAE before 2025.
- **Rules fixed before the run:** the chosen model does not change, whatever the 2025 ranking.
  Nothing is tuned or re-run on 2025 after this result. A worse 2025 is reported as it is.

## Consequences
- Results on 2025, `uv run python -m src.evaluation.test_year` (about 20 min), 8,760 hours,
  12 refits (`reports/test_metrics.csv`). Chosen model: MAE 1,500 MW, RMSE 1,919 MW,
  rMAE 0.628, MASE 0.635, bias −46 MW. Validation 2023–2024: MAE 1,411 MW, rMAE 0.579. The test
  MAE is 6% higher: the validation numbers were a little optimistic, as ADR 0019 expected.
- The ranking holds. Every model except MSTL + ARIMA (rMAE 1.221) reaches rMAE < 1. The chosen
  model beats the reference, all linear models and MSTL + ARIMA (DM p < 0.001, L1 and L2) and the
  raw-target LightGBM default (p 0.018 L1). SARIMAX is not significantly different (p 0.33 L1,
  0.066 L2; on 2023–2024 the chosen model was better on L2, p 0.032).
- **LightGBM diff tuned is significantly better than the chosen default on 2025** (MAE 1,477 vs
  1,500 MW; DM p 0.002 L1, 0.016 L2). On 2023–2024 the difference was not significant (p 0.30).
  Under the rule above, the chosen model does not change. Lesson for Part 2: the small grid may give
  a small real gain that two validation years did not show; test it again there.
- MAE by day type (`reports/test_mae_by_day_type.csv`): workday 1,480 MW, weekend 1,450,
  national holiday 2,331, bridge day 1,456, Christmas period 1,798. On the Christmas period
  linear diff fails (4,571 MW); on the 96 bridge-day hours it is better (1,298 MW).
- `report.py` still shows the validation rows only: the test rows have another `refit` label.
- **Update (ADR 0023):** with HAC variance and Holm, tuned beats default on L1 only (Holm 0.015);
  the chosen model no longer beats LightGBM raw default (Holm 0.22).
