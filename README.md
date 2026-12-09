# forecasting-energy

[![CI](https://github.com/pirat-one/forecasting-energy/actions/workflows/ci.yml/badge.svg)](https://github.com/pirat-one/forecasting-energy/actions/workflows/ci.yml)

Day-ahead (24 h) forecasting of hourly electricity **load** and **day-ahead prices** in the
German-Luxembourg bidding zone (DE-LU), with public data from SMARD (Bundesnetzagentur).

> **Status:** step 0 — repository skeleton. No results yet. See [`docs/ROADMAP.md`](docs/ROADMAP.md).

## Project plan

1. **Part 1 — Load:** baselines, then linear, gradient boosting and statistical models.
2. **Part 2 — Price:** uses published wind and solar forecasts and the Part 1 load forecast.
3. **Part 3 — Italy:** the same pipeline on ENTSO-E data.

Every design decision is recorded in [`docs/adr/`](docs/adr/).
The structure is described in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## How to reproduce

1. Install [uv](https://docs.astral.sh/uv/).
2. Run `uv sync` in the repository root.
3. Run `uv run pytest -q` to check the installation.

Data download and result commands are added in the next steps.

## Data

Source: [SMARD.de](https://www.smard.de/), Bundesnetzagentur. Licence and attribution text: to be
verified in step 1.
