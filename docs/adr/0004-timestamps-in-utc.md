# ADR 0004 — Store timestamps in UTC

- **Status:** Accepted (2026-12-09)

## Context
Germany changes clock time twice a year (DST). Local time has one day with 23 hours and one with 25.

## Options
| | A. Store in UTC | B. Store in local time (Europe/Berlin) |
|---|---|---|
| Pro | No gaps or duplicates at clock changes; market data standard | Hours match the market day as people read it |
| Con | Calendar features need a conversion to local time | Each year has a 23-hour and a 25-hour day: bug risk |

## Decision
**A.** All stored data uses a UTC index.

## Consequences
- Calendar features (hour of day, weekday, holidays) are computed after conversion to Europe/Berlin.
- The forecast cut-off (12:00 Europe/Berlin, D−1) is converted to UTC per day.
