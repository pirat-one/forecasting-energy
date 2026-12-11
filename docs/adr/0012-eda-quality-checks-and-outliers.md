# ADR 0012 — EDA: quality checks in `src/`, outliers flagged on the seasonal residual

- **Status:** Accepted (2026-12-11)

## Context
Step 2 explores the load series (410) in `notebooks/01_eda_load.ipynb`. Two questions:
where the quality checks live, and how to find outliers. The EDA uses 2019–2024 only:
2025 is the test set, so we do not use it to choose a method.

Findings that drive the decision (2019–2024, 52,608 hours):
- No gaps, duplicates, nulls, zeros or flat runs. The largest hourly jumps are Monday-morning ramps.
- Hour of week explains 71% of the variance, so an outlier is contextual: test the residual.
- Residual = load − median of the same (year, month, hour of week). Its skew is −3.1 and its excess
  kurtosis 15.6. The std is 3.19 GW, the robust std (1.4826 × MAD) 1.35 GW.
- Tests on the raw value flag 0 hours: they miss even Christmas.
- With IQR k = 3.0 on the residual, about 90% of the flagged hours are calendar events
  (national and regional holidays, 22 Dec – 2 Jan, bridge days). The rest are cold spells and
  March 2020. None is a data error.
- The 2022 energy crisis is a level shift (−7 to −9%) that stays in 2023–2024.
  COVID 2020 was temporary.

## Options — D1: where the quality checks live
| | A. Only in the notebook | B. Functions in `src/data/quality.py` with tests, called from the notebook |
|---|---|---|
| Pro | Smallest step | Step 3 reuses the same checks; tests protect them |
| Con | Step 3 writes the checks again | A little more code now |

## Options — D2: outlier method
| | A. Residual + IQR k = 3.0 (Tukey fences), flag only | B. Residual + MAD > 3.5 (robust z-score), flag only |
|---|---|---|
| Pro | No symmetry assumption (residual skew −3.1); short list (4.8% of hours, 93% below expected) | Standard "robust z-score" |
| Con | k = 3.0 is a choice, not a standard | Assumes symmetry; flags 7.1% of hours, many of them ordinary |

z-score was rejected: holidays inflate the std by a factor of 2.4, so it hides the outliers it
should find (masking). Isolation Forest was rejected: it needs a contamination guess and is hard
to explain for one series.

## Decision
**D1 = B**, **D2 = A** (owner's choice), plus a separate rule:

- Outliers are **flagged, never removed or replaced**. They are real calendar events; step 3 adds
  holiday features so that the model learns them.
- **Regime changes** (the 2022 level shift) are handled **in the model and the backtest**
  (training window, level feature or recent lags), not as outliers.

## Consequences
- `src/data/quality.py`: `missing_hours`, `local_hours_per_day`, `flat_run_hours`,
  `seasonal_residual`, `flag_outliers_iqr`. Tests in `tests/test_quality.py`.
- The notebook is executed with `nbconvert` (new dev dependency) so that its outputs are
  reproducible by one command (ADR 0009).
- Step 3 must add national holidays, regional holidays, the Christmas period and bridge days.
- Steps 5–6 must compare ways to handle the 2022 level shift.
