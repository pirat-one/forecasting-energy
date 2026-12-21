# Learning log

Add 3–5 lines at the end of each session: what we did, the key concept, one interview question.

## 2026-12-09 — Session 1: decisions and skeleton (step 0)
- **Done:** Chose target, data source, timezone, data layer, environment, data format, CI, notebooks
  and logging (ADRs 0001–0010). Created the repository skeleton and the roadmap.
- **Key concept:** In a day-ahead forecast, a feature is valid only if it is known at the cut-off
  (12:00 on D−1). This rule defines the safe lags and forbids actual generation values as features.
- **Interview question:** "Why did you store timestamps in UTC, and where do you still need local time?"

## 2026-12-10 — Session 2: data download (step 1)
- **Done:** `src/data/smard.py` downloads 7 SMARD series (366 weekly files each) to `data/raw/smard/`
  with a SHA-256 manifest, and loads them in the common schema. 61,368 rows per series, 0 duplicates,
  a second run downloads 0 files. Closed the licence and 15-minute price checks (ADR 0003, ADR 0011).
- **Finding:** SMARD generation forecasts are published at 18:00 D−1, after our 12:00 cut-off:
  a leakage risk to solve at the start of Part 2.
- **Key concept:** An idempotent, checksummed download makes the raw data reproducible and
  verifiable: anyone can re-run it and prove that the input files are the same.
- **Interview question:** "After 2025-10-01 the auction is in 15-minute products. What does your
  hourly price mean, and how did you check it?"

## 2026-12-11 — Session 3: EDA of load (step 2)
- **Done:** `src/data/quality.py` (gaps, DST, flat runs, seasonal residual, IQR outlier flags) with
  tests, and `notebooks/01_eda_load.ipynb` on 2019–2024 (2025 = test set, not used).
  Decisions: ADR 0012 (checks in `src/`, IQR k = 3.0 on the residual, flag only) and ADR 0013
  (Dev Container next, Dockerfile in Extension 1, raw data snapshot as a GitHub Release asset).
- **Findings:** no data errors; hour of week explains 71% of the variance; outliers are holidays;
  the 2022 energy crisis is a lasting level shift (−7 to −9%), COVID 2020 was temporary.
- **Key concept:** in a time series an outlier is contextual, so test the seasonal residual, not the
  raw value. A z-score fails here because the outliers inflate the std (masking).
- **Interview question:** "Your outlier detector flagged Christmas. Did you remove those hours?
  Why not?"

## 2026-12-11 — Session 4: dev setup (step 2b)
- **Done:** `.devcontainer/devcontainer.json` (ready Python 3.13 image, uv, no Dockerfile),
  `scripts/get_raw_data.sh` (download snapshot, verify manifest, idempotent) and the manual
  workflow `data-snapshot.yml` that publishes the raw data as a GitHub Release asset.
  ADR 0013 amended: the repository becomes public; the release comes from GitHub Actions.
- **Key concept:** the manifest makes the snapshot trustworthy: the files come from GitHub, but
  their SHA-256 checksums prove they are the same bytes that the SMARD API returned.
- **Interview question:** "Your data comes from a release archive, not from the source API.
  How do you know it is the original data?"
- **Follow-up:** the release `data-smard-v1` was built by the workflow; the cloud setup script now
  runs `scripts/get_raw_data.sh` (tested on an empty `data/raw/`: 2,562 files, 0 bad, ~2 s).
  Fixed the Node.js 20 deprecation warning: `actions/checkout@v7`, `astral-sh/setup-uv@v7`.

## 2026-12-11 — Session 5: preparation and features (step 3)
- **Done:** `src/features/` (`availability.py`, `calendar.py`, `lags.py`, `build.py`) with tests.
  One command writes `smard_clean.parquet`, `features_load.parquet` and two 167-row CSV samples.
  ADR 0014: one availability rule per series (checked in the SMARD handbook: load + 3 h, price
  13:00 D−1, forecasts 18:00 D−1), fixed lags 48 h and 168 h, population-weighted holidays.
- **Findings:** the shortest safe load lag is 40 h (last hour of the 25-hour day). A 24 h price lag
  fails on that same hour. Forecast series have gaps (autumn DST hour; 338 h of total generation).
- **Key concept:** a feature is valid only if its source value is *published* before the cut-off.
  "Published" differs per series, so the rule belongs to the series, and a test enforces it.
- **Interview question:** "Why can't your load model use the load of the same hour yesterday?"

## 2026-12-15 — Session 6: baselines (step 4)
- **Done:** `src/models/baselines.py`, `src/evaluation/metrics.py`, `src/evaluation/results.py`
  (`log_result`), tests, ADR 0015. On 2023–2024 the similar-day naive (reference) has MAE 2,439 MW;
  168 h lag rMAE 1.024, flat naive 3.547, oracle lag 24 h 1.612. Definitions follow `epftoolbox`.
- **Findings:** the 48 h lag copies the wrong day type 4 days of 7; the leaky 24 h lag is worse
  than the 168 h lag; a Wednesday copied from Monday is weak (kept: the benchmark is not tuned).
- **Key concept:** a baseline is a source-hour rule, so the same leakage test as for features
  proves it uses only data known at the cut-off.
- **Interview question:** "Why does your naive copy D−2 on Wed–Fri and D−7 otherwise, and why is
  rMAE < 1 against it the bar for every model?"

## 2026-12-16 — Session 7: linear regression (step 5a)
- **Done:** `src/models/linear.py` (24 per-hour OLS, yearly refit), level feature
  `load_mw_mean_168h` in `src/features/lags.py`, tests, ADR 0016. On 2023–2024: control rMAE
  0.727, level variant 0.685 (MAE 1,670 MW). Both beat the similar-day reference.
- **Finding:** the load coefficients sum to about 0.85, so part of each forecast comes from the
  intercept learned at the old (pre-2022) level. Result: a positive bias (+486 MW control,
  +400 MW with the level feature).
- **Key concept:** a control variant turns "the level feature helps" into a measured number.
- **Interview question:** "Your load dropped about 8 % in 2022. Why do lag features alone not
  fix the bias of a linear model, and what did you do about it?"

## 2026-12-16 — Session 8: LightGBM (step 5b)
- **Done:** `src/models/gbm.py` (one global LightGBM, yearly refit, early stopping on the last 12
  months of training rows), tests, ADR 0017. On 2023–2024: raw target rMAE 0.650 (default) and
  0.640 (tuned); level-difference target 0.582 (default) and 0.581 (tuned). All beat linear (0.685).
- **Finding:** trees cannot predict outside the range of the training targets, so the raw target
  keeps a bias of about +430 MW. Predicting `load − level` drops it to about −70 MW. The grid
  gains only 3–24 MW, and its choice changes from year to year.
- **Key concept:** tune only on a temporal validation slice inside the training data; a default
  control turns "tuning helps" into a measured number.
- **Interview question:** "Why did predicting load minus its recent mean help LightGBM much more
  than tuning its hyperparameters?"

## 2026-12-18 — Session 9: rolling-origin backtest and DM test (step 6)
- **Done:** `src/evaluation/backtest.py` (monthly refit, expanding window, 24 refits),
  `src/evaluation/dm.py` (DM test as in `epftoolbox`, L1 and L2), linear diff variant, tests,
  ADR 0018. LightGBM diff tuned: rMAE 0.577; linear diff 0.664; similar day 1.000.
- **Findings:** LightGBM diff beats every linear model (DM p < 0.001, L1 and L2; 22–23 of 24
  hours). Tuning is significant for raw but not for diff. L1 and L2 disagree on linear diff vs
  linear level: the diff target lowers MAE and bias, but not the largest errors.
- **Key concept:** a lower MAE is not proof of a better model; the DM test asks whether the
  daily loss differential is larger than chance, and the loss defines "better".
- **Interview question:** "Your two models differ by 4 MW of MAE. How do you decide whether
  one is really better, and why can the answer depend on L1 vs L2 loss?"

## 2026-12-20 — Session 10: results of Part 1 (step 7)
- **Done:** `src/evaluation/report.py` (metrics table, MAE by hour, month and day type, example
  week, residual analysis), tests, ADR 0019, README results section. Chosen model: LightGBM diff
  default (rMAE 0.579); tuned is not significantly better. 2025 stays closed.
- **Findings:** errors grow on special days (workday 1,339 MW, Christmas period 2,057 MW). The
  daily mean residual is autocorrelated (lag 1: 0.52) because the newest known load is 40 h old.
  The worst days are whole-day level errors, often on hours flagged as outliers (Easter 2024).
- **Key concept:** residual analysis asks what structure the model leaves behind; an
  autocorrelated residual shows information the model could still use.
- **Interview question:** "Your residuals are autocorrelated at lag 1 day. What does that tell
  you, and why can your model not use yesterday's error?"

## 2026-12-20 — Session 10 (cont.): per-hour SARIMAX (step 5c-1)
- **Done:** `src/models/statistical.py` (24 per-hour SARIMAX(1,1,1)x(1,0,1,7), holiday features,
  monthly refit), a test that the fast Kalman forecast equals a slow re-filter loop, ADR 0020.
  rMAE 0.584 vs 0.579 for the chosen LightGBM: not significant on L1 (p 0.35), worse on L2 (p 0.03).
- **Finding:** the forecast horizon decides the winner. Hours 00–08 are known at the cut-off, so
  SARIMAX forecasts them 1 day ahead and wins (1,162 vs 1,302 MW). It loses on hours 09–23 and on
  holidays (4,041 vs 1,745 MW).
- **Key concept:** an ARIMA model is strongest with the newest observation; the cut-off decides
  how new that observation is, hour by hour.
- **Interview question:** "Your SARIMAX beats LightGBM at night but loses in the afternoon. Why,
  and how would you use both?"

## 2026-12-20 — Session 11: MSTL + ARIMA (step 5c-2), a negative result
- **Done:** MSTL (24 h, 168 h) + ARIMA with holiday regressors on the hourly series, 16–39 h ahead.
  Order (2,1,1) chosen by MAE on the validation year 2022 (AIC would choose (2,1,2)). Backtest
  rMAE 1.101: worse than the similar-day reference, so not usable. Two diagnostic tests (ADR 0020).
- **Findings:** the error is mostly a daily level error: d = 1 carries the value of one hour
  (08:00 on D−1) to all of day D. One daily holiday coefficient lets the holiday drop leak into the
  next day; 24 hourly holiday regressors halve the after-holiday error on 2022.
- **Key concept:** choose a setting on a validation period, with the real horizon and cut-off;
  AIC scores the 1-step fit, which is not the question of a 16–39 h forecast.
- **Interview question:** "Your textbook MSTL + ARIMA lost to a naive forecast. How did you find
  out why, and why did you not keep tuning it?"

## 2026-12-20 — Session 12: test year 2025 scored once (step 7b), Part 1 closed
- **Done:** all 10 deployable models on 2025 with the backtest protocol (12 monthly refits),
  rules written in ADR 0021 before the run. Chosen model rMAE 0.628 (validation 0.579), MAE +6%.
- **Findings:** the ranking holds; SARIMAX is not significantly different from the chosen model.
  LightGBM tuned is significantly better on 2025 (p 0.002), not on 2023–2024; the choice stays.
- **Key concept:** a test set answers "how good is the decision I made", not "which model is
  best". Re-choosing on it is selection leakage and makes the reported number optimistic.
- **Interview question:** "Your tuned model won on the test year. Why did you not switch to it?"

## 2026-12-21 — Session 13: DM test with HAC variance and Holm (step 8a)
- **Done:** Newey–West variance (lag 6 on 2023–2024, 5 on 2025) in `dm.py`, Holm over the
  reported claims; all DM tables recomputed from saved forecasts (ADR 0023).
- **Findings:** the main claims hold. "Chosen better than SARIMAX on L2" falls (p 0.032 → 0.076).
- **Key concept:** autocorrelated loss differentials carry less information than N independent
  days, so the naive variance is too small and p-values are too optimistic.
- **Interview question:** "Why can a DM test on daily errors be wrong, and how did you fix it?"

## 2026-12-21 — Session 14: professional benchmark, TSO load forecast (step 8b)
- **Done:** checked that SMARD filter 411 equals the ENTSO-E day-ahead load forecast for Germany
  (0 MW on 48 hours; DE-LU differs by the load of Luxembourg); added 411 to `SERIES`; new
  `benchmark.py` scores it on the saved forecasts of 2023–2024 and 2025 (ADR 0024).
- **Findings:** TSO rMAE 0.80 / 0.81 against 0.58 / 0.63 of the chosen model; DM p < 0.0001.
- **Key concept:** a benchmark must have the same target, region and hours; check the source
  before you trust a label (DE vs DE-LU changes the error by ~500 MW).
- **Interview question:** "Your model beats the grid operators. Why should I believe it?"
