# ADR 0010 — Experiment logging: results file, MLflow-compatible interface

- **Status:** Accepted (2026-12-09)

## Context
Part 1 starts experiments. Extension 1 (ML Engineer) will use MLflow.

## Options
| | A. MLflow from the start | B. Results file now, MLflow later |
|---|---|---|
| Pro | Standard tool; full history | Simple; readable in git; nothing new to learn now |
| Con | Extra tool during Part 1; store not in git | Migration needed in extension 1 |

## Decision
**B**, with a constraint: all results go through one function,
`log_result(params, metrics, artifacts)` in `src/evaluation/`. It appends one row to
`reports/results.csv`. The three argument groups match MLflow's concepts.

## Consequences
- Extension 1 replaces only the body of `log_result()` with MLflow calls (option A is kept for then).
