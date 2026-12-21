# Architecture Decision Records

Each file records one design decision: the context, two options with pros and cons, the choice
and its consequences. Records are never deleted. If a decision changes, a new ADR supersedes it.

| ADR | Title | Status |
|---|---|---|
| [0001](0001-dedicated-repository.md) | Dedicated repository | Accepted |
| [0002](0002-target-two-linked-parts.md) | Target: two linked parts (load, then price) | Accepted |
| [0003](0003-data-source-smard.md) | Data source: SMARD, period 2019–2025 | Accepted |
| [0004](0004-timestamps-in-utc.md) | Store timestamps in UTC | Accepted |
| [0005](0005-data-layer-common-schema.md) | Data layer: one module per source, common schema | Accepted |
| [0006](0006-environment-uv-lockfile.md) | Environment: uv with lock file | Accepted |
| [0007](0007-processed-data-parquet-csv-sample.md) | Processed data: Parquet plus a CSV sample | Accepted |
| [0008](0008-ci-github-actions.md) | CI with GitHub Actions | Accepted |
| [0009](0009-notebooks-with-outputs.md) | Notebooks with outputs, figures by command | Accepted |
| [0010](0010-experiment-logging.md) | Experiment logging: results file, MLflow-compatible interface | Accepted |
| [0011](0011-raw-data-download.md) | Raw data download: all series, one file per SMARD week | Accepted |
| [0012](0012-eda-quality-checks-and-outliers.md) | EDA: quality checks in `src/`, outliers flagged on the seasonal residual | Accepted |
| [0013](0013-dev-environment-and-data-access.md) | Development environment and data access | Accepted |
| [0014](0014-features-and-availability-rules.md) | Features: per-series availability rules, fixed lags, population-weighted holidays | Accepted |
| [0015](0015-baselines-and-metrics.md) | Baselines (similar-day reference), scored window 2023–2024, rMAE and MASE | Accepted |
| [0016](0016-linear-model-and-level-feature.md) | Linear model: per-hour OLS, yearly refit, level feature for the 2022 shift | Accepted |
| [0017](0017-lightgbm-global-model.md) | LightGBM: global model, level-difference target, small grid with a default control | Accepted |
| [0018](0018-rolling-origin-backtest-and-dm-test.md) | Rolling-origin backtest (monthly refit, expanding window) and Diebold–Mariano test | Accepted |
| [0019](0019-results-chosen-model-and-closed-test-year.md) | Results of Part 1: chosen model (LightGBM diff, default), test year stays closed | Accepted |
| [0020](0020-statistical-models-per-hour-sarimax.md) | Statistical models: per-hour SARIMAX, then MSTL + ARIMA | Accepted |
| [0021](0021-test-year-2025-scored-once.md) | Test year 2025: all deployable models, scored once with the backtest protocol | Accepted |
| [0022](0022-part-1-hardening-and-hold-out-2026.md) | Part 1 hardening (steps 8–9), new hold-out 2026-01 to 2026-11, imbalance-cost metric | Accepted |
| [0023](0023-dm-test-hac-variance-and-holm.md) | DM test with HAC (Newey–West) variance and Holm for reported claims | Accepted |
| [0024](0024-tso-load-forecast-benchmark.md) | Professional benchmark: TSO day-ahead load forecast from SMARD filter 411 | Accepted |
