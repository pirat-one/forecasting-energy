# Architecture

Status: step 5c done (per-hour SARIMAX; MSTL + ARIMA as a negative result; test year 2025 still closed). Update this file at every structure change.

## Data flow (planned)

```
SMARD API ──► src/data/smard.py ──► data/raw/smard/{id}_{region}_hour/*.json  (one file per week, unchanged)
                                     └─► data/raw/smard/manifest.csv  (sha256 per file, ADR 0011)
                                         │
     .github/workflows/data-snapshot.yml ┴─► GitHub Release data-smard-v1: smard_raw.tar.gz  (ADR 0013)
                                               │
     scripts/get_raw_data.sh ◄─────────────────┘  (new sessions, Dev Container: download + manifest check)
                                         │
                                         ▼
                 src/data (loader) ──► common schema (UTC index, standard columns)
                                         │
                                         ├─► src/data/quality.py ──► notebooks/01_eda_load.ipynb  (checks, EDA)
                                         │
                                         ▼
   src/features/build.py ──► data/processed/smard_clean.parquet   (8 series incl. TSO load forecast + load_outlier_flag)
                         └─► data/processed/features_load.parquet (target, calendar, holidays, lags, level)
                         └─► data/sample/*_sample.csv  (last week of March 2024, 167 rows)
                                         │
                                         ▼
   src/models/baselines.py ──► reports/results.csv (via src/evaluation log_result, ADR 0010)
                           └─► reports/baselines_by_year.csv, reports/baselines_by_weekday.csv
   src/models/linear.py ──► reports/results.csv, reports/linear_coefficients.csv  (ADR 0016)
   src/models/gbm.py ──► reports/results.csv, reports/gbm_importance.csv, reports/gbm_chosen_params.csv  (ADR 0017)
                                         │
                                         ▼
   src/evaluation/backtest.py ──► reports/results.csv, reports/backtest_dm_*.csv (claims with Holm, ADR 0023), reports/backtest_gbm_params.csv
                              └─► data/processed/backtest_forecasts.parquet  (ADR 0018; input of step 7)
                                         │
                                         ▼
   src/evaluation/arima_order.py, mstl_diagnostics.py ──► reports/arima_order_2022.csv, reports/mstl_diagnostics.csv
   src/evaluation/report.py ──► reports/report_*.csv  (metrics, MAE by day type, residuals, worst days)
                            └─► reports/figures/*.png  (README figures; ADR 0019)
                                         │
                                         ▼
   src/evaluation/test_year.py ──► reports/results.csv, reports/test_*.csv  (test year 2025, run once; ADR 0021)
                               └─► data/processed/test_forecasts.parquet
                                         │
                                         ▼
   src/evaluation/benchmark.py ──► reports/results.csv, reports/benchmark_*.csv  (TSO forecast, SMARD 411; ADR 0024)
```

## Folders

| Path | Content | In git |
|---|---|---|
| `src/data/` | Download and load modules, one per source (ADR 0005). `smard.py`: download, manifest, loader. `quality.py`: gaps, DST, flat runs, seasonal residual, outlier flags (ADR 0012) | Yes |
| `src/features/` | `availability.py`: cut-off and per-series availability rules. `calendar.py`: calendar and holiday features. `lags.py`: lags and the level feature, checked against the rules. `build.py`: cleaning and output files (ADR 0014) | Yes |
| `src/models/` | `baselines.py`: source-hour rules of the baselines, scoring of the 2023–2024 window, diagnostics (ADR 0015). `linear.py`: 24 per-hour OLS models, yearly refit, control and level variants (ADR 0016). `gbm.py`: one global LightGBM model, raw and level-difference targets, default and tuned settings (ADR 0017). `statistical.py`: 24 per-hour SARIMAX models, k-day-ahead forecasts from the Kalman filter; MSTL + ARIMA on the hourly series, 16–39 h ahead (ADR 0020) | Yes |
| `src/evaluation/` | `metrics.py`: MAE, RMSE, scaled MAE (rMAE, MASE). `results.py`: `log_result()` (ADR 0010). `backtest.py`: rolling-origin backtest, monthly refit, expanding window. `dm.py`: Diebold–Mariano test, univariate and multivariate, L1 and L2 (ADR 0018). `arima_order.py`: ARIMA order of MSTL + ARIMA chosen on the validation year 2022. `mstl_diagnostics.py`: level/shape error split and holiday-leak test (ADR 0020). `report.py`: results tables, error plots, residual analysis of the chosen model (ADR 0019). `test_year.py`: all deployable models on the test year 2025, same protocol as the backtest, run once (ADR 0021). `benchmark.py`: TSO day-ahead load forecast against the chosen model on both windows, from the saved forecasts (ADR 0024) | Yes |
| `tests/` | Unit tests; no network access (ADR 0008) | Yes |
| `notebooks/` | Exploration only, numbered `01_`, `02_`, ... (ADR 0009). `01_eda_load.ipynb`: EDA of load | Yes |
| `data/raw/` | Downloaded files, never edited (ADR 0003) | No |
| `data/processed/` | Parquet files (ADR 0007) | No |
| `data/sample/` | Small CSV sample for checks and tests (ADR 0007) | Yes |
| `reports/figures/` | Figures produced by commands, used in the README | Yes |
| `docs/adr/` | Architecture Decision Records | Yes |
| `.github/workflows/` | `ci.yml`: lint, format check, tests (ADR 0008). `data-snapshot.yml`: manual run, builds the raw data release (ADR 0013) | Yes |
| `scripts/` | Shell helpers. `get_raw_data.sh`: downloads and verifies the raw data snapshot (ADR 0013) | Yes |
| `.devcontainer/` | `devcontainer.json`: VS Code Dev Container, ready Python image, no Dockerfile (ADR 0013) | Yes |

## Key configuration files

| File | Purpose |
|---|---|
| `pyproject.toml` | Dependencies, pytest and ruff settings |
| `uv.lock` | Exact versions of all libraries (ADR 0006) |
| `.python-version` | Python version used by uv |
| `.env.example` | Names of the secrets (no values) |
| `CLAUDE.md` | Working rules for the coding agent |
