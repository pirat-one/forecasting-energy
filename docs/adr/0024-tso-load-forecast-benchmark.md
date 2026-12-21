# ADR 0024 — Professional benchmark: TSO day-ahead load forecast from SMARD filter 411

- **Status:** Accepted (2026-12-21)
- **Builds on:** ADR 0002 (cut-off), ADR 0003 (SMARD), ADR 0018 (backtest), ADR 0021 (test year),
  ADR 0022 (step 8b), ADR 0023 (DM test with HAC variance)

## Context
Step 8b compares our models with a professional forecast: the day-ahead total load forecast of
the transmission system operators (TSO), published on the ENTSO-E Transparency Platform
(document A65, process A01). SMARD shows TSO data from ENTSO-E as filter 411 ("forecasted
consumption", region DE, hourly MW), in the same format as filter 410 (our target).
The ENTSO-E API needs a personal token. SMARD needs none.

## Options — D0: source of the benchmark
| | A. SMARD filter 411 | B. ENTSO-E API (A65) |
|---|---|---|
| Pro | No token; same code, format and region as the target | Original source; each document has `createdDateTime` |
| Con | No issue time or version | Token in the environment; a second data module |

## Check of option A (2026-12-21, before the decision was final)
The ENTSO-E API returned HTTP 401 (the environment variable held a wrong key). The owner exported
the day-ahead forecast from the ENTSO-E website (CSV, 15 min, UTC) instead. Scripts were in the
scratchpad, not in `src/`. Hourly mean of the 15-min values, compared with SMARD:

| ENTSO-E area | Days | Forecast − SMARD 411 | Actual − SMARD 410 |
|---|---|---|---|
| BZN DE-LU | 6–7, 10–11, 30–31 March 2024 | +400 to +730 MW | +400 to +710 MW, same shape |
| Germany (DE) | 6–7 March 2024 | **0 MW in all 48 hours** | **0 MW in all 48 hours** |

- **Result:** filter 411 is the ENTSO-E A65 forecast for Germany without Luxembourg, the same
  region as the target (410). The DE-LU gap is the load of Luxembourg.
- **One wrong hour:** 2024-03-31 01:00 UTC (first hour after the spring clock change). There,
  SMARD 411 equals the DE-LU value, about 400 MW too high. It is 1 of 17,544 scored hours.
- **Not verified:** the publication time. The website export has no `createdDateTime`.
- Filter 411 has 24 missing hours (2020-01-31), outside the scored windows.

## Options — D1: how 411 enters the project
| | A. One more entry in `smard.SERIES` | B. A separate loader for the benchmark |
|---|---|---|
| Pro | Reuses download, manifest and loader; one line | The clean table stays as before |
| Con | The release snapshot v1 lacks it: `python -m src.data.smard` downloads it | A second download path to maintain |

## Options — D2: how the benchmark is scored
| | A. New script on the saved forecasts | B. TSO as one more backtest model and claim |
|---|---|---|
| Pro | No refit; the Holm families of ADR 0023 stay the same | One table with everything |
| Con | One more script and output files | Full rerun (~45 min); every Holm p-value changes |

## Decision
**D0 = A, D1 = A, D2 = A** (owner's choices).
- `smard.SERIES[411] = ("DE", "tso_load_forecast_mw")`. The column is in `smard_clean.parquet`.
  It is **not** a model feature: its publication time is not verified against the cut-off.
- `src/evaluation/benchmark.py` reads `backtest_forecasts.parquet` (2023–2024) and
  `test_forecasts.parquet` (2025), adds the TSO column and scores it with the same metrics and
  rMAE scale. It logs the TSO rows with `deployable: False`.
- DM test (HAC, ADR 0023), chosen model against TSO, both directions, L1 and L2: a separate family.
  Per local hour: L1 tests with Holm over the 24 hours.

## Consequences
- Run: `uv run python -m src.data.smard` (adds 411), `uv run python -m src.features.build`, then
  `uv run python -m src.evaluation.benchmark` (needs the saved forecasts of the backtest and the
  test year). Files: `reports/benchmark_metrics.csv`, `benchmark_dm.csv`, `benchmark_hourly.csv`.
- Results:

| Window | Model | MAE (MW) | RMSE (MW) | rMAE | Bias (MW) |
|---|---|---|---|---|---|
| 2023–2024 | TSO forecast | 1,953 | 2,472 | 0.801 | −115 |
| 2023–2024 | Chosen model | 1,411 | 1,838 | 0.579 | −62 |
| 2025 | TSO forecast | 1,933 | 2,462 | 0.809 | +396 |
| 2025 | Chosen model | 1,500 | 1,919 | 0.628 | −46 |

- The chosen model is significantly better than the TSO forecast on both windows, L1 and L2
  (DM HAC p < 0.0001). Per hour (L1, Holm): better in all 24 hours on 2023–2024 and in 16 of 24
  on 2025; the TSO forecast is never significantly better. Its MAE is 1.3–1.5 times ours in
  the day hours; at night in 2025 the gap is small (1.05–1.16).
- **Interpretation, conservative for our model:** SMARD keeps no issue time or version. If the
  TSO revised its forecast after the cut-off, the benchmark had more information than our model.
- **Limits:** the TSO forecast is a grid-operation forecast, not built to minimise MAE on this
  target. Our model uses the latest load vintage (ADR 0014); step 8g checks this.
- Open: check the publication time with the ENTSO-E API (`createdDateTime`) when the owner has the
  token. Until then the TSO forecast cannot be a model feature.
