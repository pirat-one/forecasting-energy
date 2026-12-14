# forecasting-energy

[![CI](https://github.com/pirat-one/forecasting-energy/actions/workflows/ci.yml/badge.svg)](https://github.com/pirat-one/forecasting-energy/actions/workflows/ci.yml)

Day-ahead (24 h) forecasting of hourly electricity **load** and **day-ahead prices** in the
German-Luxembourg bidding zone (DE-LU), with public data from SMARD (Bundesnetzagentur).

> **Status:** step 2 — EDA of load done. No model results yet. See [`docs/ROADMAP.md`](docs/ROADMAP.md).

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

Result commands are added in the next steps.

## Data

Source: **Bundesnetzagentur | SMARD.de**, licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) ([terms](https://www.smard.de/home/datennutzung)).
Period 2019-01-01 to 2025-12-31 (Europe/Berlin), hourly: load (`410`), day-ahead price DE-LU (`4169`)
and published generation forecasts (`122`, `123`, `3791`, `125`, `5097`). Raw files are not in git.
A snapshot of the unchanged raw files is a GitHub Release asset (`data-smard-v1`), built by the
`Data snapshot` workflow (ADR 0013).
