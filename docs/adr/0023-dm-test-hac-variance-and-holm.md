# ADR 0023 — DM test with HAC (Newey–West) variance and a Holm correction for reported claims

- **Status:** Accepted (2026-12-21)
- **Builds on:** ADR 0018 (DM test), ADR 0019 (autocorrelated residual), ADR 0021 (test year),
  ADR 0022 (step 8a)

## Context
`src/evaluation/dm.py` used the epftoolbox formula: DM = mean(d) / sqrt(var(d) / N), var with
ddof 0. This variance is correct only if the daily loss differentials d are independent. They are
not: the daily mean residual of the chosen model has lag-1 ACF 0.52 (ADR 0019). Positive
autocorrelation makes var(d)/N too small, so the p-values are too small.
Also, the README and the ADRs report about ten pairwise tests at the 5% level with no correction
for multiple comparisons. Re-testing saved forecasts fits no model, so re-testing 2025 is not
leakage.

## Options — D4: HAC lag length
| | A. Newey–West rule, floor(4 (N/100)^(2/9)) | B. Fixed lag 7 (one week) |
|---|---|---|
| Pro | Standard, citable, fixed before any result | Easy to explain; matches the weekly cycle |
| Con | Generic; ignores the weekly cycle | A project-specific choice to defend |

## Options — D5: Holm family
| | A. Only the reported claims | B. The whole pairwise matrix |
|---|---|---|
| Pro | Standard for confirmatory tests; keeps power | Nothing stays uncorrected |
| Con | The family must be listed; the matrix stays raw | About 55 pairs: very conservative |

## Decision
**D4 = A, D5 = A** (owner's choices).
- HAC variance with Bartlett weights: V = γ0 + 2 Σ_{k=1..L} (1 − k/(L+1)) γk, L = floor(4 (N/100)^(2/9)).
  L = 6 for 2023–2024 (N = 731 days), L = 5 for 2025 (N = 365). Normal reference distribution.
  `lags=0` gives back the epftoolbox formula (kept as a test).
- Holm family: `backtest.CLAIMS`, the ordered pairs that the README and ADRs report.
  One family per loss norm (L1, L2) and per window (2023–2024, 2025).
  The 24 hourly tests of each pair in `MAIN_PAIRS` are one more Holm family per pair.
- The full matrix (`*_dm_multivariate.csv`) keeps HAC p-values without Holm: exploratory only.

## Consequences
- Recompute from the saved forecasts, no model fit: `uv run python -m src.evaluation.backtest`
  (about 25 min) and `uv run python -m src.evaluation.test_year` (about 20 min). The metrics do not
  change (rMAE 0.579 and 0.628). New files: `reports/backtest_dm_claims.csv`,
  `reports/test_dm_claims.csv` (raw HAC p and Holm p per claim).
- Claims kept (Holm p < 0.05): the chosen model beats the reference, every linear model and
  MSTL + ARIMA, on both windows, L1 and L2. On 2023–2024 it also beats LightGBM raw default.
  On 2025, LightGBM tuned beats the chosen default with L1 (p 0.003, Holm 0.015).
- Claims that change:
  - Chosen better than SARIMAX on L2, 2023–2024 (ADR 0020): p 0.032 → 0.076, Holm 0.23.
    **No longer significant.** SARIMAX and the chosen model are not distinguishable.
  - Linear diff better than linear level on L1, 2023–2024 (ADR 0018): p 0.025 → 0.12. Not significant.
  - LightGBM raw tuned better than raw default, 2023–2024 (ADR 0018): L1 p 0.006 → 0.015, Holm 0.058
    (not significant); L2 Holm 0.031 (still significant).
  - Chosen better than LightGBM raw default on 2025 (ADR 0021): L1 p 0.018 → 0.055, Holm 0.22.
    Not significant.
  - LightGBM tuned better than default on 2025 (ADR 0021): L1 still significant (Holm 0.015);
    L2 p 0.016 → 0.017, Holm 0.087, no longer significant.
- Hourly tests, 2023–2024, L1: the chosen model beats SARIMAX in 9 of 24 hours (raw), 0 after
  Holm. LightGBM diff tuned beats linear diff in 21 hours (raw), 15 after Holm.
- The chosen model does not change (ADR 0021 rules). Step 9d uses this test.
