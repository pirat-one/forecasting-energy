# Glossary

One term, one meaning. Use these terms with exactly this meaning in code, docs and explanations.

| Term | Definition | Example in this project |
|---|---|---|
| **ADR** (Architecture Decision Record) | A short document that records one design decision, its options and its reason. | `docs/adr/0004-timestamps-in-utc.md` |
| **Availability rule** | The time at which a value of one series is published, so it can be used as a feature. Each series has its own rule (ADR 0014). | Load of hour *t* is known at *t* + 4 h; prices of day D at 13:00 on D−1. |
| **Backtest** | A test that simulates forecasts in the past, with only the data that was available at each forecast time. | Forecast each day of 2024 from data before 12:00 of the day before. |
| **Baseline** | The simplest reasonable model. Every other model must beat it. | Seasonal naive 168 h. |
| **Bidding zone** | An area with one wholesale electricity price. | DE-LU (Germany and Luxembourg). |
| **Bridge day** | A working day between a holiday and a weekend. Many people take it off, so load is low. | Friday after Ascension Day. |
| **Checksum** | A short fingerprint computed from the bytes of a file (here SHA-256). If one byte changes, the checksum changes. | A row in `data/raw/smard/manifest.csv`. |
| **Contextual outlier** | A value that is unusual only for its context (hour, weekday, season), not in absolute terms. | 45 GW is normal on Sunday night but unusual on Wednesday noon. |
| **Cut-off** | The last time at which data can be used for a forecast. | 12:00 Europe/Berlin on day D−1. |
| **Data snapshot** | A fixed copy of the raw files, packed as one archive, that replaces a long download. | `smard_raw.tar.gz` in the release `data-smard-v1`. |
| **Day-ahead** | A forecast, or an auction, for each hour of the next day. | Forecast for 00:00–23:00 of day D, made on D−1. |
| **Dev Container** | A container definition (`.devcontainer/devcontainer.json`) that an editor opens as a ready development workspace. | VS Code opens the project with Python, uv and the libraries installed. |
| **DST** (daylight saving time) | The clock change in spring and autumn. It makes one 23-hour day and one 25-hour day in local time. | 2024-03-31 has 23 local hours. |
| **Exogenous feature** | An input that is not a past value of the target. | Published wind generation forecast. |
| **Global model** | One model trained on many related series. | One LightGBM for ~15 bidding zones. |
| **Holiday population share** | The share of the German population with a public holiday on a day, from the holidays of the 16 states weighted by population. | Corpus Christi 2024: 0.645. |
| **Idempotent** | An operation that gives the same result if you run it once or many times. | A second download run fetches 0 files. |
| **IQR** (interquartile range) | Q3 − Q1, the spread of the middle 50% of the values. Tukey fences flag values below Q1 − k·IQR or above Q3 + k·IQR. | k = 3.0 on the seasonal residual (ADR 0012). |
| **Lag** | A past value of the target, used as a feature. | Load 168 hours before. |
| **Leakage** | Use of information that is not available at the cut-off. It gives test results that are too good. | Use of actual wind generation of day D. |
| **Level shift** | A lasting change in the mean of a series (a regime change). It is not an outlier. | Load is about 7% lower from the 2022 energy crisis on. |
| **Lock file** | A file with the exact version of every library. | `uv.lock` |
| **MAD** (median absolute deviation) | The median of the absolute distances from the median. A robust measure of spread; 1.4826 × MAD estimates the std of normal data. | Residual robust std 1.35 GW vs std 3.19 GW. |
| **MAE** (mean absolute error) | The mean of the absolute forecast errors, in the unit of the target. | 800 MW. |
| **Manifest** | A file that lists each downloaded raw file with its source URL, checksum, size and download time. | `data/raw/smard/manifest.csv` |
| **MASE** (mean absolute scaled error) | MAE divided by the MAE of a naive reference. Below 1 means better than the reference. | MASE 0.6 against seasonal naive 168 h. |
| **Parquet** | A column file format that keeps data types and timezones. | `data/processed/load.parquet` |
| **Release asset** | A file attached to a GitHub Release. Anyone can download it from a fixed URL when the repository is public. | `.../releases/download/data-smard-v1/smard_raw.tar.gz` |
| **Residual load** | Load minus wind and solar generation. A strong driver of price. | — |
| **RMSE** (root mean squared error) | The square root of the mean squared error. It penalises large errors more than MAE. | — |
| **Rolling-origin** | A backtest in which the forecast start point moves forward step by step. | One origin per day. |
| **Seasonal naive** | A forecast that repeats the value of one season before. | Load at the same hour 168 h before. |
| **Seasonal residual** | The value minus its expected seasonal value. Here: load minus the median of the same year, month and hour of week. | −30 GW on 25 December. |
| **UTC** | Coordinated Universal Time. It has no clock changes. | All stored timestamps. |
| **Vintage** | The version of a data value at one publication time. A revised value is a new vintage. | We use the latest vintage of load, not the first one published (ADR 0014). |
