# Glossary

One term, one meaning. Use these terms with exactly this meaning in code, docs and explanations.

| Term | Definition | Example in this project |
|---|---|---|
| **ADR** (Architecture Decision Record) | A short document that records one design decision, its options and its reason. | `docs/adr/0004-timestamps-in-utc.md` |
| **Backtest** | A test that simulates forecasts in the past, with only the data that was available at each forecast time. | Forecast each day of 2024 from data before 12:00 of the day before. |
| **Baseline** | The simplest reasonable model. Every other model must beat it. | Seasonal naive 168 h. |
| **Bidding zone** | An area with one wholesale electricity price. | DE-LU (Germany and Luxembourg). |
| **Checksum** | A short fingerprint computed from the bytes of a file (here SHA-256). If one byte changes, the checksum changes. | A row in `data/raw/smard/manifest.csv`. |
| **Cut-off** | The last time at which data can be used for a forecast. | 12:00 Europe/Berlin on day D−1. |
| **Day-ahead** | A forecast, or an auction, for each hour of the next day. | Forecast for 00:00–23:00 of day D, made on D−1. |
| **DST** (daylight saving time) | The clock change in spring and autumn. It makes one 23-hour day and one 25-hour day in local time. | 2024-03-31 has 23 local hours. |
| **Exogenous feature** | An input that is not a past value of the target. | Published wind generation forecast. |
| **Global model** | One model trained on many related series. | One LightGBM for ~15 bidding zones. |
| **Idempotent** | An operation that gives the same result if you run it once or many times. | A second download run fetches 0 files. |
| **Lag** | A past value of the target, used as a feature. | Load 168 hours before. |
| **Leakage** | Use of information that is not available at the cut-off. It gives test results that are too good. | Use of actual wind generation of day D. |
| **Lock file** | A file with the exact version of every library. | `uv.lock` |
| **MAE** (mean absolute error) | The mean of the absolute forecast errors, in the unit of the target. | 800 MW. |
| **Manifest** | A file that lists each downloaded raw file with its source URL, checksum, size and download time. | `data/raw/smard/manifest.csv` |
| **MASE** (mean absolute scaled error) | MAE divided by the MAE of a naive reference. Below 1 means better than the reference. | MASE 0.6 against seasonal naive 168 h. |
| **Parquet** | A column file format that keeps data types and timezones. | `data/processed/load.parquet` |
| **Residual load** | Load minus wind and solar generation. A strong driver of price. | — |
| **RMSE** (root mean squared error) | The square root of the mean squared error. It penalises large errors more than MAE. | — |
| **Rolling-origin** | A backtest in which the forecast start point moves forward step by step. | One origin per day. |
| **Seasonal naive** | A forecast that repeats the value of one season before. | Load at the same hour 168 h before. |
| **UTC** | Coordinated Universal Time. It has no clock changes. | All stored timestamps. |
