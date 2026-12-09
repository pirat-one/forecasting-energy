# ADR 0006 — Environment: uv with lock file

- **Status:** Accepted (2026-12-09)

## Context
Every number in the README must be reproducible. Library versions affect results.

## Options
| | A. `uv` with `uv.lock` | B. `pip` with `pyproject.toml` only |
|---|---|---|
| Pro | Exact versions for every library; fast; current standard | Universal; no extra tool |
| Con | One more tool to explain | Versions can drift, so results can change |

## Decision
**A.** `uv sync` creates the exact environment from `uv.lock`. Python version: `.python-version` (3.13).

## Consequences
- Run all commands with `uv run ...`. CI uses `uv sync --locked`.
