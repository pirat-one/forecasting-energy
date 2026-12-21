# ADR 0018 — Rolling-origin backtest (monthly refit, expanding window) and Diebold–Mariano test

- **Status:** Accepted (2026-12-18)
- **Builds on:** ADR 0002 (cut-off), ADR 0015 (reference, window, DM in the roadmap),
  ADR 0016 (linear model), ADR 0017 (LightGBM, level-difference target)

## Context
Steps 5a and 5b scored models with a yearly refit: the model for December saw no data newer than
the previous 31 December. Step 6 replaces this with a rolling-origin backtest on the same window
(2023–2024, 17,544 h) and adds a statistical test for every model comparison.
Forecasts are made every day with features known at 12:00 on D−1 (ADR 0014), so the open
questions are how often to refit, which training rows to use, how to implement the
Diebold–Mariano (DM) test, and which loss the test uses.

## Options — D1: refit frequency
| | A. Monthly refit (24 refits) | B. Daily refit (731 refits) |
|---|---|---|
| Pro | About 7 min in total; the LightGBM grid is re-tuned at each refit | Closest to daily operation |
| Con | A model can be up to one month old | About 30× more compute; no re-tuning possible |

## Options — D2: training window
| | A. Expanding (all data from 2019) | B. Sliding (last 2 years) |
|---|---|---|
| Pro | Most data; same rows as 5a/5b, so the effect of the refit is clear | Forgets the old level |
| Con | Raw-target models keep the old level | Less data; each season seen only twice |

## Options — D3: DM implementation
| | A. Own code following `epftoolbox` | B. `epftoolbox` as a dependency |
|---|---|---|
| Pro | About 30 lines, tested, easy to explain; no new dependency | The reference itself |
| Con | Must match the reference | Not a normal PyPI package; heavy deep-learning dependencies |

## Options — D4: DM loss
| | A. L1 only | B. L2 only | C. L1 main + L2 check |
|---|---|---|---|
| Pro | Consistent with rMAE; robust to extreme days | Matches the training loss; penalises large misses | A disagreement is a finding |
| Con | Ignores that large misses cost more | Can disagree with the ranking; a few days dominate | Two tables |

## Decision
**D1 = A, D2 = A, D3 = A, D4 = C**, and a new variant **linear diff** (owner's choices).
- `src/evaluation/backtest.py`: refit on the first day of each local month. Training rows: all
  target hours whose load is known at the cut-off of that day (`linear.train_mask`), from 2019.
  Each model is a function `fit_predict(features, train, scored)`. The LightGBM grid and early
  stopping use the last 12 months before each refit (ADR 0017).
- `src/evaluation/dm.py`: one-sided DM test. Formula checked against `epftoolbox`
  `evaluation/_dm.py`: DM = mean(d) / sqrt(var(d) / N), variance with ddof 0, p = 1 − Φ(DM).
  Univariate (per local hour) and multivariate (daily mean of the hourly loss differential).
  Losses are averaged per local day, so the 23-hour and 25-hour DST days need no reshape.
  A test checks equality with the `epftoolbox` formula on days without DST.
- Linear diff: target and lags minus the level, as the LightGBM diff target (ADR 0017).
- Check: a yearly schedule through `backtest.run` reproduces the 5a and 5b MAE exactly
  (1,773, 1,670 and 1,420 MW).

## Consequences
- Results on 2023–2024, `uv run python -m src.evaluation.backtest` (about 7 min):

  | Model | MAE (MW) | RMSE (MW) | rMAE | MASE | Bias (MW) |
  |---|---|---|---|---|---|
  | similar day (reference) | 2,439 | 3,823 | 1.000 | 1.049 | −100 |
  | linear control | 1,760 | 2,349 | 0.722 | 0.757 | +452 |
  | linear level | 1,650 | 2,230 | 0.676 | 0.710 | +363 |
  | linear diff | 1,619 | 2,241 | 0.664 | 0.697 | +6 |
  | LightGBM raw, default | 1,532 | 1,990 | 0.628 | 0.659 | +403 |
  | LightGBM raw, tuned | 1,509 | 1,959 | 0.619 | 0.649 | +388 |
  | LightGBM diff, default | 1,411 | 1,838 | 0.579 | 0.607 | −62 |
  | LightGBM diff, tuned | 1,407 | 1,830 | 0.577 | 0.606 | −52 |

- The monthly refit improves every model a little against the yearly refit. The largest gain is
  LightGBM raw (−53 MW of MAE): it sees the new level sooner.
- DM, multivariate (`reports/backtest_dm_multivariate.csv`): LightGBM diff is significantly
  better than every linear model and LightGBM raw (p < 0.001, L1 and L2). Tuned vs default:
  significant for raw (p 0.006 L1, 0.010 L2), not for diff (p 0.30 L1, 0.22 L2).
- L1 and L2 disagree on one pair: linear diff vs linear level (p 0.025 L1, 0.72 L2). The diff
  target lowers MAE and removes the bias, but not RMSE: it does not fix the largest errors.
- DM, univariate (`reports/backtest_dm_univariate.csv`): LightGBM diff tuned beats linear diff
  in 22 of 24 hours (L1) and 23 (L2). The hours without significance are night hours
  (00:00, 22:00), where load is flat and all models do well.
- LightGBM beats linear also with the same target: the gain is not only the diff target.
- The tuned grid often picks `min_child_samples` 100 and `learning_rate` 0.03
  (`reports/backtest_gbm_params.csv`), but the gain over the defaults is not significant for diff.
- Forecasts of all models: `data/processed/backtest_forecasts.parquet` (input of step 7).
- **Update (ADR 0023):** p-values recomputed with HAC variance and Holm; linear diff vs level and
  raw tuned vs default (L1) are no longer significant.
