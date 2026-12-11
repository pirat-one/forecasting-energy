# Architecture

Status: step 2b (Dev Container and data snapshot done). Update this file at every structure change.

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
             src/features ──► data/processed/*.parquet  (+ data/sample/*.csv)
                                         │
                                         ▼
       src/models + src/evaluation ──► backtest ──► reports/results.csv, reports/figures/
```

## Folders

| Path | Content | In git |
|---|---|---|
| `src/data/` | Download and load modules, one per source (ADR 0005). `smard.py`: download, manifest, loader. `quality.py`: gaps, DST, flat runs, seasonal residual, outlier flags (ADR 0012) | Yes |
| `src/features/` | Cleaning, calendar features, lags, holidays | Yes |
| `src/models/` | Baselines and forecasting models | Yes |
| `src/evaluation/` | Backtest, metrics (MAE, RMSE, MASE), `log_result()` (ADR 0010) | Yes |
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
