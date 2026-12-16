# ADR 0017 — LightGBM: global model, level-difference target, small grid with a default control

- **Status:** Accepted (2026-12-16)
- **Builds on:** ADR 0012 (level shift), ADR 0014 (availability rules), ADR 0015 (reference, window),
  ADR 0016 (yearly refit, training rows)

## Context
Step 5b is the second model: gradient boosting with LightGBM. It uses the same yearly refit,
training rows and scored window (2023–2024) as the linear model, so the two are comparable.
Trees cannot predict outside the range of the training targets. The training years 2019–2022
are mostly at the old load level, so the 2022 level shift (ADR 0012) can hurt trees more than OLS.
Three questions: model structure, handling of the level shift, and hyperparameters.

## Options — D1: model structure
| | A. One global model, `hour` as a feature | B. 24 per-hour models (as ADR 0016) |
|---|---|---|
| Pro | Trees learn hour × weekday × season interactions; 24× more rows per fit | Same layout as the linear model |
| Con | Different layout from 5a | About 1,400 rows per hour and year; trees overfit easily |

## Options — D2: level shift
| | A. Raw target + level feature | B. Also a level-difference target |
|---|---|---|
| Pro | Same features as the 5a level variant | The trees learn the shape; the current level gives the level |
| Con | Trees keep the pull to the old level | One more variant to explain |

## Options — D3: hyperparameters
| | A. Defaults + early stopping | B. Small grid + early stopping | C. B with A as a control |
|---|---|---|---|
| Pro | Simple | Tuned settings | The gain of tuning is a measured number |
| Con | Maybe a few % from the best | Gain not measured; 2022 is an unusual validation year | Twice the runs (49 s in total) |

## Decision
**D1 = A, D2 = B (run both), D3 = C** (owner's choices). `day_of_year` is added as a feature
(owner approved): it carries the yearly drift that the 168 h lag misses and the hour × daylight
interaction. It is a calendar value, so it is known at the cut-off.
- `src/models/gbm.py`: one `LGBMRegressor` for all hours. Features: `hour`, `day_of_week`,
  `day_of_year`, 4 holiday features, lags 48 h and 168 h, level `load_mw_mean_168h`.
- `diff` target: target, lag 48 h and lag 168 h minus the level; the level column is dropped;
  the forecast adds the level back. `raw` target: `load_mw` with all features.
- Validation slice: the training rows of the last 12 months before 1 January of the scored year
  (2022 for 2023, 2023 for 2024). Early stopping on MAE picks the number of trees (max 5,000,
  patience 100). Then the model is refitted on all training rows with that number of trees.
- `default`: `num_leaves` 31, `min_child_samples` 20, `learning_rate` 0.1.
  `tuned`: grid `num_leaves` {15, 31, 63} × `min_child_samples` {20, 100} ×
  `learning_rate` {0.03, 0.1}, 12 combinations; lowest validation MAE wins.
- The scored years are never used for a choice. A test changes the load after the cut-off and
  checks that the forecast of 2023 does not change.

## Consequences
- Results on 2023–2024 (17,544 h), `uv run python -m src.models.gbm`:

  | Variant | MAE (MW) | RMSE (MW) | rMAE | MASE | Bias (MW) |
  |---|---|---|---|---|---|
  | raw, default | 1,585 | 2,051 | 0.650 | 0.682 | +433 |
  | raw, tuned | 1,561 | 2,017 | 0.640 | 0.672 | +451 |
  | diff, default | 1,420 | 1,854 | 0.582 | 0.611 | −74 |
  | diff, tuned | 1,417 | 1,839 | 0.581 | 0.609 | −61 |
  | *linear, level (ADR 0016)* | *1,670* | *2,251* | *0.685* | *0.719* | *+400* |

- All variants beat the similar-day reference and the linear model.
- The level-difference target is the main gain: −165 MW of MAE against raw (default), and the
  bias falls from about +430 MW to about −70 MW. Bias of raw in 2023: +629 MW (default); diff: −68 MW.
- Tuning gains little: −24 MW with raw, −3 MW with diff. The chosen settings differ from year to
  year (`reports/gbm_chosen_params.csv`), a sign of a flat optimum. Step 6 tunes again with many
  forecast origins.
- `day_of_year` has 3.1–3.5 % of the gain importance; the 168 h lag has 83–86 %
  (`reports/gbm_importance.csv`). The monthly bias in 2023 (diff) is within ±400 MW except
  October (−643 MW) and November (−456 MW): load was higher than the old pattern in autumn 2023.
  Step 7 checks this in the residual analysis.
- The linear model does not get the level-difference target here. Step 6 can compare it there.
