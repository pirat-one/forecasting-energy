# ADR 0002 — Target: two linked parts (load, then price)

- **Status:** Accepted (2026-12-09)

## Context
Load has strong daily, weekly and yearly seasonality and is easy to explain. The day-ahead price
is volatile (spikes, negative prices) and more interesting, but without its drivers a model
barely beats the seasonal naive baseline.

## Options
| | A. Two independent parts | B. Two linked parts |
|---|---|---|
| How | Same pipeline, two separate targets | Part 2 (price) uses the *forecasts* of wind and solar and the Part 1 *load forecast* as exogenous features |
| Pro | Simple, low risk of errors | Strong story: price depends on residual load (load minus renewables). Teaches exogenous features and leakage control |
| Con | Price model without drivers is weak | More complex. Risk of leakage if actual values replace forecasts. Load error propagates to price |

## Decision
**B, executed in sequence.** Part 2 starts only when Part 1 is closed with its metrics.

## Consequences
- **Forecast cut-off:** 12:00 Europe/Berlin on day D−1 (day-ahead auction gate closure).
  A feature is valid only if its value is known at the cut-off.
- Actual generation values are never features for day D. Only published forecasts are.
- Lags must respect the cut-off: for hour h of day D the newest known value is about 11:00 on D−1,
  so the minimum safe lag depends on the hour (up to 36 h).
  *Amended by ADR 0014:* each series has its own availability rule. For load the newest known
  value is 08:00 on D−1 (SMARD publishes with a 3 h delay), so the minimum safe lag is 40 h.
- A test checks the "available at" time of each feature.
- Part 3 (ENTSO-E, Italy) reuses the pipeline; see `docs/ROADMAP.md`.
