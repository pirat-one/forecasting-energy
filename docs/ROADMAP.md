# Roadmap

One step at a time, in this order. A step is **done** when its code is committed, the docs are
current and `LEARNING_LOG.md` has an entry. Suggested session breaks are marked with ⏸.

## Step 0 — Repository skeleton ✅
Structure, environment, CI, ADRs 0001–0010, docs. ⏸ *New session.*

## Part 1 — Load forecasting (DE, SMARD series 410)

1. **Data** ✅ — Reproducible download in `src/data/`, raw files in `data/raw/`, manifest with checksums.
   Checks: period coverage, idempotent re-run, 61,368 expected hours, licence, 15-minute price issue. ⏸
2. **EDA** ✅ (`notebooks/01_eda_load.ipynb`) — Gaps, duplicates, DST, outliers, daily/weekly/yearly
   seasonality, regime changes (COVID 2020, energy crisis 2022). Quality checks in
   `src/data/quality.py`; outliers flagged on the seasonal residual (ADR 0012). ⏸
   - **2b. Dev setup (ADR 0013)** ✅ — Dev Container (`.devcontainer/devcontainer.json`, ready image,
     no Dockerfile) and a snapshot of `data/raw/smard/` as a GitHub Release asset, built by the
     `Data snapshot` workflow and downloaded by `scripts/get_raw_data.sh`.
     The cloud setup script runs it after `uv sync --locked`: a new session has the data in ~2 s. ⏸
3. **Preparation** ✅ — Cleaning to `data/processed/`, calendar features, lags valid at the cut-off,
   holidays (national, regional, Christmas period, bridge days; ADR 0012), CSV sample.
   Per-series availability rules, lags 48 h and 168 h, population-weighted holidays (ADR 0014). ⏸
4. **Baselines** ✅ — Flat naive, seasonal naive 168 h, similar-day (reference), oracle lag 24 h
   (not deployable). MAE, RMSE, rMAE, MASE on 2023–2024, yearly diagnostic (ADR 0015). ⏸
   **Check first:** load 24 h before is not known at the cut-off (minimum safe lag 40 h, ADR 0014).
   Decide how to define the "naive" and "24 h" baselines so that they respect the cut-off.
5. **Models** — Linear regression with lags → gradient boosting (LightGBM) → statistical models
   (statsmodels). Each must beat the similar-day baseline (rMAE < 1). Compare ways to handle the 2022 level shift
   (training window, level feature, recent lags; ADR 0012). *Possible subagent: hyperparameter search.* ⏸
   - **5a. Linear regression** ✅ — 24 per-hour OLS, yearly refit, control vs level feature (ADR 0016).
     rMAE 0.727 (control), 0.685 (level). A bias of about +400 MW remains. ⏸
   - **5b. LightGBM** ✅ — One global model, raw vs level-difference target, defaults vs small grid
     (ADR 0017). rMAE 0.581 (diff, tuned). The level-difference target removes the bias; tuning gains little. ⏸
   - **5c. Statistical models (ADR 0020)** ✅ — 5c-1 per-hour SARIMAX, d = 1: rMAE 0.584, equal to
     LightGBM on L1, worse on L2 and on holidays; better on hours 00–08. 5c-2 MSTL + ARIMA(2,1,1),
     order chosen on 2022: rMAE 1.101, fails rMAE < 1 (level carried from one hour; holiday leak).
     Negative result. ⏸
6. **Validation** ✅ — Rolling-origin backtest with the cut-off at 12:00 D−1. No shuffle, no leakage.
   Diebold–Mariano test (univariate per hour and multivariate, as in `epftoolbox`) for every
   model comparison (ADR 0015). Monthly refit, expanding window, DM with L1 and L2 (ADR 0018).
   LightGBM diff tuned rMAE 0.577; significantly better than all linear variants. ⏸
7. **Results** ✅ — Metrics table, error plots, residual analysis, README section (ADR 0019).
   Chosen model: LightGBM diff, default settings. The test year 2025 stays closed until the end of
   Part 1 (after the statsmodels models of step 5, or after the owner skips them). ⏸
   - **7b. Test year 2025 (ADR 0021)** ✅ — All deployable models, scored once with the backtest
     protocol. Chosen model rMAE 0.628 (validation 0.579); the ranking holds. LightGBM tuned is
     significantly better on 2025 (p 0.002), but the chosen model does not change. ⏸
8. **Evaluation hardening (ADR 0022)** — No new model information; fix the measurement first.
   - 8a. DM test with HAC (Newey–West) variance and a Holm correction for many comparisons;
     recompute every DM table. ✅ (ADR 0023) Chosen vs SARIMAX on L2 is no longer significant.
   - 8b. Professional benchmark: ENTSO-E day-ahead total load forecast on the same windows.
     ✅ (ADR 0024) SMARD 411 = ENTSO-E forecast for Germany. TSO rMAE 0.80 / 0.81, chosen model
     significantly better on both windows. Open: publication time (needs the ENTSO-E token).
   - 8c. Probabilistic forecast: P10/P50/P90, pinball loss, coverage; calibrated on backtest residuals.
   - 8d. Business metric: imbalance cost with the German imbalance price (reBAP).
     **Check first:** source, licence and history of reBAP; fall back to peak-hour error if not usable.
   - 8e. Explanation of the chosen model with SHAP.
   - 8f. `report.py` for any window: residual analysis and figures for 2025 too.
   - 8g. Check the load vintage and the +4 h publication delay; README section "Limitations". ⏸
9. **New information and final test (ADR 0022)** — Development window 2023–2025, hold-out 2026.
   - 9a. Extend the data to 2026-11-30 (ADR 0003 period, download, snapshot of ADR 0013);
     backtest on 2023–2025 (36 refits).
   - 9b. Weather features from a historical *forecast* archive, issued before the cut-off:
     temperature, and irradiance for the 10:00–16:00 error peak (rooftop PV). ADR for the source.
     **Check first:** archive history depth and allowed hosts.
   - 9c. Combination of SARIMAX and LightGBM.
   - 9d. Re-select the model on 2023–2025, with the HAC DM test of 8a.
   - 9e. Write the rules, then score 2026-01-01 to 2026-11-30 once (as ADR 0021).
     Score the Christmas period of December 2026 later, as an addendum, when its data is available.
   - 9f. Final README results. **Part 1 done.** ⏸

## Part 2 — Day-ahead price forecasting (DE-LU, SMARD series 4169)

Same steps 1–7. Exogenous features: published generation forecasts (122 total, 123 wind onshore,
3791 wind offshore, 125 solar, 5097 wind + solar) and
the Part 1 load forecast. Never actual generation values (ADR 0002). No MAPE.
**First decision of Part 2:** SMARD forecasts are published at 18:00 D−1, after the 12:00 cut-off
(ADR 0003). Choose how to treat them before using them.

## Part 3 — Generalisation to Italy (ENTSO-E, short)

Add `src/data/entsoe.py` with the common schema (ADR 0005). Token in `.env` only. Run the same
pipeline on Italian load and a zonal price. Question: does the method work in a different market?
**Check first:** which per-fuel generation data ENTSO-E has (e.g. nuclear, for a base-load analysis
like France), and whether each series is a forecast (valid feature) or only actual values (ADR 0002).

## Extension 1 — ML Engineering

- Replace the body of `log_result()` with MLflow (ADR 0010).
- Docker image (Dockerfile, reused by the Dev Container; ADR 0013) and a daily batch forecast job
  (scheduled GitHub Actions).
- **Multi-series deep-learning experiment.** Question: does one global model for ~15 European
  bidding zones beat one model per zone? Data: SMARD day-ahead prices of ~15 zones
  (~900,000 rows). Models with the same backtest: seasonal naive; LightGBM per zone; global
  LightGBM (`ForecasterRecursiveMultiSeries`); global RNN (`ForecasterRnn`). CPU only.
  Term to use: "multi-series / global forecasting" (not "big data").
  *Possible subagent: the 15-zone runs.*

## Extension 2 — Analytics Engineering + Data Analysis

- dbt with DuckDB: staging and mart models with dbt tests, built on the processed data.
- Remote reading: DuckDB reads Parquet over HTTPS without a local copy (only the needed columns
  and row groups). Measure when it helps and when a local copy is better (ADR 0013).
- Power BI report (owner builds it on Windows) in Power BI Project format (`.pbip`), reviewed
  through git diffs. Topics: renewable share, negative-price hours, forecast error by hour.

## Not planned (documented only)

- Spark and Kafka: a README section "How this design scales" explains them at concept level.
