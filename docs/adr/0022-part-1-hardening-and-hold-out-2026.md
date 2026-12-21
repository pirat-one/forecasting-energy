# ADR 0022 — Part 1 hardening (steps 8–9), new hold-out 2026, imbalance-cost metric

- **Status:** Accepted (2026-12-21)
- **Builds on:** ADR 0003 (data period), ADR 0018 (backtest, DM test), ADR 0021 (test year 2025)

## Context
An expert review of Part 1 found gaps: no weather features, no official benchmark, DM p-values
without autocorrelation or multiple-comparison correction, point forecasts only, no business
metric, no model explanation, a thinner 2025 analysis, and undocumented data limitations.
After ADR 0021, 2025 is used: any model or feature judged on it is selection leakage.

## Options — D1: structure
| | A. Steps 8 (measurement) and 9 (new information, final test) | B. One short step (DM fix, intervals) |
|---|---|---|
| Pro | Fills every gap; measurement is fixed before new features are judged | Fast; Part 2 starts sooner |
| Con | Longer before Part 2 | Leaves the critical gaps (weather, benchmark) open |

## Options — D2: new hold-out window
| | A. 2026-01-01 to 2026-11-30 | B. Full year 2026 |
|---|---|---|
| Pro | Available now | Full seasonal cycle, December holidays included |
| Con | No December (Christmas period not tested) | Wait until January 2027 |

## Options — D3: business metric
| | A. Imbalance cost with the German imbalance price (reBAP) | B. Peak-hour and worst-hour error |
|---|---|---|
| Pro | Error in EUR: a real business meaning | No new data source |
| Con | New source; the cost model is a simplification | Still in MW, less business meaning |

## Decision
**D1 = A, D2 = A, D3 = A** (owner's choices). D3 falls back to B if reBAP data is not usable
(source, licence or history); step 8d checks this first.
- Development window becomes 2023–2025; 2026-01-01 to 2026-11-30 is the new hold-out,
  scored once at the end of step 9 with rules written before the run.

## Consequences
- ROADMAP steps 8a–8g and 9a–9f. Part 2 starts after step 9.
- The Christmas period is not in the hold-out; its error is reported on 2023–2025 only.
- The Christmas period of December 2026 is scored later, as an addendum, when its data is available.
- New network hosts and the ENTSO-E token are needed (owner approves each one).
