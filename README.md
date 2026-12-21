# forecasting-energy

[![CI](https://github.com/pirat-one/forecasting-energy/actions/workflows/ci.yml/badge.svg)](https://github.com/pirat-one/forecasting-energy/actions/workflows/ci.yml)

Day-ahead (24 h) forecasting of hourly electricity **load** and **day-ahead prices** in the
German-Luxembourg bidding zone (DE-LU), with public data from SMARD (Bundesnetzagentur).

> **Status:** Part 1 (load) done — test year 2025 scored once (ADR 0021). Next: Part 2 (day-ahead price).
> See [`docs/ROADMAP.md`](docs/ROADMAP.md).

## Project plan

1. **Part 1 — Load:** baselines, then linear, gradient boosting and statistical models.
2. **Part 2 — Price:** uses published wind and solar forecasts and the Part 1 load forecast.
3. **Part 3 — Italy:** the same pipeline on ENTSO-E data.

Every design decision is recorded in [`docs/adr/`](docs/adr/).
The structure is described in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## How to reproduce

1. Install [uv](https://docs.astral.sh/uv/). Or open the repository in VS Code and choose "Reopen in Container": the Dev Container does steps 1, 2 and 4.
2. Run `uv sync` in the repository root.
3. Run `uv run pytest -q` to check the installation.
4. Run `bash scripts/get_raw_data.sh` to get `data/raw/smard/` from the release snapshot (a few seconds).
5. Check the output: 0 files with a wrong or missing checksum.
   - Alternative: run `uv run python -m src.data.smard` to download from the SMARD API (about 10 minutes).
     Each series must have 61,368 rows and 0 files with a wrong checksum.
6. Run `uv run jupyter nbconvert --to notebook --execute --inplace notebooks/01_eda_load.ipynb` to rebuild the EDA.
7. Run `uv run python -m src.features.build` to write `data/processed/*.parquet` and `data/sample/*.csv`.
8. Check the output: 61,368 rows per table, 167 rows per sample, 2,505 load outlier hours (4.8%).

9. Run `uv run python -m src.evaluation.backtest` to run the rolling-origin backtest (about 25 min).
10. Check the output: 17,544 hours, 24 refits, LightGBM diff default MAE 1,411 MW.
11. Run `uv run python -m src.evaluation.report` to write the results tables and figures.
12. Check the output: `reports/report_*.csv` and 4 figures in `reports/figures/`.
13. Run `uv run python -m src.evaluation.arima_order` to choose the MSTL + ARIMA order on 2022 (about 15 min).
14. Check the output: the rule chooses (2,1,1); AIC would choose (2,1,2).
15. Run `uv run python -m src.evaluation.mstl_diagnostics` to split the MSTL + ARIMA error (about 15 min).
16. Check the output: after-holiday MAE falls from 11,087 to 5,618 MW with 24 hourly holiday regressors.
17. Run `uv run python -m src.evaluation.test_year` to score the test year 2025 (about 20 min). Run it after step 11.
18. Check the output: 8,760 hours, 12 refits, LightGBM diff default MAE 1,500 MW.
19. Run `uv run python -m src.evaluation.benchmark` to score the TSO forecast (SMARD 411). Run it after step 17.
20. Check the output: TSO MAE 1,953 MW on 2023–2024 and 1,933 MW on 2025.

## Results — Part 1, load (validation window 2023–2024)

Day-ahead forecast of hourly load, made with data known at 12:00 on D−1. Rolling-origin backtest:
monthly refit, expanding window from 2019, 17,544 hours (ADR 0018). The reference for rMAE is
the similar-day naive (ADR 0015). The test year 2025 is in the next section.

| Model | MAE (MW) | RMSE (MW) | rMAE | MASE | Bias (MW) |
|---|---|---|---|---|---|
| Similar day (reference) | 2,439 | 3,823 | 1.000 | 1.049 | −100 |
| Linear, control | 1,760 | 2,349 | 0.722 | 0.757 | +452 |
| Linear, level feature | 1,650 | 2,230 | 0.676 | 0.710 | +363 |
| Linear, level-difference target | 1,619 | 2,241 | 0.664 | 0.697 | +6 |
| LightGBM, raw target, default | 1,532 | 1,990 | 0.628 | 0.659 | +403 |
| LightGBM, raw target, tuned | 1,509 | 1,959 | 0.619 | 0.649 | +388 |
| SARIMAX per hour, d = 1 | 1,425 | 1,986 | 0.584 | 0.613 | −9 |
| MSTL + ARIMA(2,1,1), hourly (fails rMAE < 1) | 2,686 | 3,991 | 1.101 | 1.156 | +184 |
| **LightGBM, level-difference target, default (chosen)** | **1,411** | **1,838** | **0.579** | **0.607** | **−62** |
| LightGBM, level-difference target, tuned | 1,407 | 1,830 | 0.577 | 0.606 | −52 |

Source: `reports/report_metrics.csv`. The mean load is 52.7 GW (`reports/report_residual_summary.csv`),
so an MAE of 1,411 MW is about 2.7% of it.

**Findings**
- **Level shift.** Load fell about 8% in 2022. Predicting load minus its recent 168 h mean
  (level-difference target) removes the bias for both model types (ADR 0016, 0017).
- **Significance.** The chosen model beats every linear model and the raw-target LightGBM
  (Diebold–Mariano with HAC variance, Holm-corrected p ≤ 0.004, L1 and L2 loss; ADR 0023).
  Tuning gives no significant gain (p 0.32), so the
  simpler default model is the chosen one (ADR 0019).
- **Statistical model.** A per-hour SARIMAX is not significantly different from the chosen model
  (DM p 0.38 L1, 0.076 L2; ADR 0023). It has a higher RMSE. It wins on hours 00–08, whose load
  of the day before is known at the cut-off, and loses badly on holidays (ADR 0020).
- **Negative result.** MSTL + ARIMA on the hourly series is worse than the similar-day reference
  (rMAE 1.101). Its error is mostly a daily level error: it carries the value of one hour (08:00 on
  D−1) to the whole next day, and one daily holiday coefficient lets the holiday drop leak into
  the days after (`uv run python -m src.evaluation.mstl_diagnostics`, ADR 0020).
- **Special days.** MAE by day type: workday 1,339 MW, weekend 1,494, bridge day 1,517,
  national holiday 1,745, Christmas period 2,057. The similar-day reference reaches 10,256 MW
  on national holidays (`reports/report_mae_by_day_type.csv`).
- **Residuals.** Almost symmetric, with heavier tails than a normal distribution. The daily mean
  error is autocorrelated (lag 1: 0.52): an error lasts a few days, because the newest load
  known at the cut-off is 40 h old. The worst days are whole-day level errors, often on hours
  flagged as outliers, such as Easter Sunday 2024 (`reports/report_worst_days.csv`).

| | |
|---|---|
| ![MAE by hour](reports/figures/mae_by_hour.png) | ![MAE by month](reports/figures/mae_by_month.png) |
| ![Example week](reports/figures/example_week.png) | ![Residuals](reports/figures/residuals.png) |

## Results — Part 1, test year 2025 (scored once)

Same protocol on 2025: all deployable models, 12 monthly refits, 8,760 hours (ADR 0021). The
chosen model and the rules were fixed before this run: nothing was tuned or re-chosen on 2025.

| Model | MAE 2025 (MW) | RMSE 2025 (MW) | rMAE 2025 | Bias 2025 (MW) | rMAE 2023–2024 |
|---|---|---|---|---|---|
| Similar day (reference) | 2,389 | 3,441 | 1.000 | +41 | 1.000 |
| Linear, level-difference target | 1,773 | 2,365 | 0.742 | +53 | 0.664 |
| LightGBM, raw target, default | 1,551 | 1,992 | 0.649 | +82 | 0.628 |
| SARIMAX per hour, d = 1 | 1,519 | 2,010 | 0.636 | −15 | 0.584 |
| **LightGBM, level-difference target, default (chosen)** | **1,500** | **1,919** | **0.628** | **−46** | **0.579** |
| LightGBM, level-difference target, tuned | 1,477 | 1,897 | 0.618 | −74 | 0.577 |
| MSTL + ARIMA(2,1,1) (fails rMAE < 1) | 2,916 | 4,238 | 1.221 | +404 | 1.101 |

Source: `reports/test_metrics.csv` (all 10 models). The mean load in 2025 is 53.2 GW, so an MAE of 1,500 MW is
about 2.8% of it.

**Findings**
- **Generalisation.** The test MAE is 6% higher than on validation. The ranking holds; every model
  except MSTL + ARIMA beats the reference.
- **Significance.** The chosen model beats the reference and all linear models (DM HAC,
  Holm p ≤ 0.003). It is not significantly different from SARIMAX (p 0.35, L1).
- **Honest surprise.** LightGBM tuned is significantly better than the chosen default on 2025
  (p 0.003 L1, Holm 0.015; not on L2), but not on 2023–2024 (p 0.32). The chosen model stays as decided: switching now
  would be selection leakage. Part 2 tests the tuned setting again.

**Professional benchmark (ADR 0024).** The day-ahead load forecast of the German grid operators
(TSO, published on ENTSO-E; SMARD filter 411) has MAE 1,953 MW (rMAE 0.801) on 2023–2024 and
1,933 MW (rMAE 0.809, bias +396 MW) on 2025. The chosen model is significantly better on both windows
(DM HAC p < 0.0001, L1 and L2) and is never significantly worse in any hour. The comparison is
conservative: SMARD keeps no issue time, so a late TSO revision would favour the benchmark.
Source: `reports/benchmark_metrics.csv`, `reports/benchmark_dm.csv`, `reports/benchmark_hourly.csv`.

## Data

Source: **Bundesnetzagentur | SMARD.de**, licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) ([terms](https://www.smard.de/home/datennutzung)).
Period 2019-01-01 to 2025-12-31 (Europe/Berlin), hourly: load (`410`), TSO load forecast (`411`, benchmark only), day-ahead price DE-LU (`4169`)
and published generation forecasts (`122`, `123`, `3791`, `125`, `5097`). Raw files are not in git.
A snapshot of the unchanged raw files is a GitHub Release asset (`data-smard-v1`), built by the
`Data snapshot` workflow (ADR 0013).
