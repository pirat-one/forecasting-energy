# Glossary

One term, one meaning. Use these terms with exactly this meaning in code, docs and explanations.

| Term | Definition | Example in this project |
|---|---|---|
| **ACF** (autocorrelation function) | The correlation of a series with itself shifted by *k* steps (lag *k*), for each *k*. | ACF of the daily mean residual: 0.52 at lag 1 day (step 7). |
| **ADR** (Architecture Decision Record) | A short document that records one design decision, its options and its reason. | `docs/adr/0004-timestamps-in-utc.md` |
| **Availability rule** | The time at which a value of one series is published, so it can be used as a feature. Each series has its own rule (ADR 0014). | Load of hour *t* is known at *t* + 4 h; prices of day D at 13:00 on D−1. |
| **Backtest** | A test that simulates forecasts in the past, with only the data that was available at each forecast time. | Forecast each day of 2024 from data before 12:00 of the day before. |
| **Baseline** | The simplest reasonable model. Every other model must beat it. | Similar-day naive (ADR 0015). |
| **Bias** (mean error) | Mean of forecast minus actual. Positive means the model forecasts too high. | Linear model, level variant: +400 MW on 2023–2024. |
| **Differencing** (d) | Modelling the change from one period to the next instead of the value. It removes a level shift from the series. | SARIMAX with d = 1 models the day-to-day change of each hour's load (ADR 0020). |
| **Diebold–Mariano test** (DM test) | A statistical test of whether two forecasts have the same expected loss, on the series of their loss differences. | Is similar-day really better than 168 h on 2023–2024? (step 6) |
| **HAC variance** (heteroskedasticity- and autocorrelation-consistent, Newey–West) | A variance of a mean that adds weighted autocovariances, so autocorrelated data do not give a too small variance. Lag L = floor(4 (N/100)^(2/9)). | Why does the DM p-value of SARIMAX vs the chosen model grow from 0.032 to 0.076? (step 8a) |
| **Holm correction** | A step-down correction for many tests: sort the p-values, multiply the k-th smallest by (m − k + 1), keep them monotone. It controls the family-wise error rate. | Which of the ten reported DM claims stay significant together? (step 8a) |
| **Bidding zone** | An area with one wholesale electricity price. | DE-LU (Germany and Luxembourg). |
| **Bridge day** | A working day between a holiday and a weekend. Many people take it off, so load is low. | Friday after Ascension Day. |
| **Checksum** | A short fingerprint computed from the bytes of a file (here SHA-256). If one byte changes, the checksum changes. | A row in `data/raw/smard/manifest.csv`. |
| **Contextual outlier** | A value that is unusual only for its context (hour, weekday, season), not in absolute terms. | 45 GW is normal on Sunday night but unusual on Wednesday noon. |
| **Cut-off** | The last time at which data can be used for a forecast. | 12:00 Europe/Berlin on day D−1. |
| **Data snapshot** | A fixed copy of the raw files, packed as one archive, that replaces a long download. | `smard_raw.tar.gz` in the release `data-smard-v1`. |
| **Day-ahead** | A forecast, or an auction, for each hour of the next day. | Forecast for 00:00–23:00 of day D, made on D−1. |
| **Dev Container** | A container definition (`.devcontainer/devcontainer.json`) that an editor opens as a ready development workspace. | VS Code opens the project with Python, uv and the libraries installed. |
| **DST** (daylight saving time) | The clock change in spring and autumn. It makes one 23-hour day and one 25-hour day in local time. | 2024-03-31 has 23 local hours. |
| **Early stopping** | Stop adding trees when the error on the validation slice has not improved for a fixed number of rounds (patience). It picks the number of trees. | 42 to 280 trees, patience 100 (ADR 0017). |
| **Expanding window** | A training window that keeps its first row fixed and grows at each refit. Opposite of a sliding window of fixed length. | Training from 2019 at every monthly refit (ADR 0018). |
| **Flat naive** | A forecast that repeats the newest value known at the cut-off for all hours of D. A sanity floor, not a serious bar. | Load of 08:00 on D−1 for all 24 hours of D. |
| **Exogenous feature** | An input that is not a past value of the target. | Published wind generation forecast. |
| **Global model** | One model for all hours (or all series), with the hour as a feature. Opposite of a per-hour model. | LightGBM (ADR 0017). |
| **Global model** | One model trained on many related series. | One LightGBM for ~15 bidding zones. |
| **Grid search** | Try every combination of a small set of hyperparameter values and keep the best one on the validation slice. | 12 combinations (ADR 0017). |
| **Holiday population share** | The share of the German population with a public holiday on a day, from the holidays of the 16 states weighted by population. | Corpus Christi 2024: 0.645. |
| **Hyperparameter** | A setting of the model that we choose; the model does not learn it from the data. | `num_leaves`, `min_child_samples`, `learning_rate`. |
| **Idempotent** | An operation that gives the same result if you run it once or many times. | A second download run fetches 0 files. |
| **IQR** (interquartile range) | Q3 − Q1, the spread of the middle 50% of the values. Tukey fences flag values below Q1 − k·IQR or above Q3 + k·IQR. | k = 3.0 on the seasonal residual (ADR 0012). |
| **AIC** (Akaike information criterion) | A score of the in-sample fit of a model with a penalty per parameter; lower is better. It measures the 1-step-ahead fit. | AIC chose ARIMA(2,1,2), the 2022 MAE at 16–39 h chose (2,1,1) (ADR 0020). |
| **Kalman filter** | The algorithm that updates the state of a state-space model (such as SARIMAX) one observation at a time. Its predicted state at *t* uses only data before *t*. | One filter pass gives every 1- and 2-day-ahead SARIMAX forecast of a month (ADR 0020). |
| **Lag** | A past value of the target, used as a feature. | Load 168 hours before. |
| **Leakage** | Use of information that is not available at the cut-off. It gives test results that are too good. | Use of actual wind generation of day D. |
| **Selection leakage** | Leakage through a choice: picking a model or setting because it scores best on the test set. The test score is then optimistic. | Switching to LightGBM tuned because it wins on 2025 (ADR 0021 forbids it). |
| **Test set** (hold-out) | Data used once, after the model is chosen, to estimate the error on new data. Never used to choose or tune. | Calendar year 2025 (ADR 0021). |
| **Level feature** | Mean load of the last 168 hours known at the cut-off (up to 08:00 on D−1). It tells the model the current level of the series. | `load_mw_mean_168h` (ADR 0016). |
| **Level shift** | A lasting change in the mean of a series (a regime change). It is not an outlier. | Load is about 7% lower from the 2022 energy crisis on. |
| **Level error / shape error** | The daily mean of the forecast errors (level) and the errors minus that mean (shape). | MSTL + ARIMA, normal days: level 1,969 MW, shape 1,137 MW (ADR 0020). |
| **Level-difference target** | The target minus the current level feature. The model learns the shape; the forecast adds the level back. | `load_mw − load_mw_mean_168h` (ADR 0017). |
| **Ljung–Box test** | A test of whether the first *k* autocorrelations of a series are all zero (white noise). A small p-value means the residuals still hold structure. | Lag 7 on the daily mean residual: p < 0.001 (step 7). |
| **Lock file** | A file with the exact version of every library. | `uv.lock` |
| **Loss differential** | For one day (or hour): the loss of forecast 1 minus the loss of forecast 2. The DM test checks whether its mean differs from 0. | L1: \|e1\| − \|e2\|; L2: e1² − e2² (ADR 0018). |
| **MAD** (median absolute deviation) | The median of the absolute distances from the median. A robust measure of spread; 1.4826 × MAD estimates the std of normal data. | Residual robust std 1.35 GW vs std 3.19 GW. |
| **Validation year** | A period before the backtest window, used only to choose a setting, so the backtest score stays out of sample. | 2022, to choose the ARIMA order of MSTL + ARIMA (ADR 0020). |
| **MAE** (mean absolute error) | The mean of the absolute forecast errors, in the unit of the target. | 800 MW. |
| **Manifest** | A file that lists each downloaded raw file with its source URL, checksum, size and download time. | `data/raw/smard/manifest.csv` |
| **MSTL** (multiple seasonal-trend decomposition by Loess) | Splits a series into a trend, one seasonal part per period, and a remainder. | Periods 24 h and 168 h on hourly load; an ARIMA models trend + remainder (ADR 0020). |
| **MASE** (mean absolute scaled error) | MAE divided by the MAE of the reference forecast on the in-sample (training) period. Below 1 means better than the reference was in-sample. | MASE 1.044 of similar-day on 2023–2024 (scale from 2019–2022). |
| **Monthly refit** | In the backtest, the model is fitted again on the first day of each month and forecasts that whole month. | 24 refits for 2023–2024 (ADR 0018). |
| **OLS** (ordinary least squares) | Linear regression that minimises the sum of squared errors. | One OLS per local hour in `src/models/linear.py`. |
| **Oracle baseline** | A baseline that uses data not known at the cut-off. Not deployable; it only shows what leakage would give. | Lag 24 h: leaks for 09:00–23:00 of D. |
| **p-value** | The probability of a result at least this extreme if H0 (no difference) is true. Small (< 0.05) means the difference is unlikely to be chance. | DM p-value of LightGBM against linear. |
| **Parquet** | A column file format that keeps data types and timezones. | `data/processed/load.parquet` |
| **Parsimony** | Between models that are not significantly different, choose the simpler one. | LightGBM diff default instead of tuned (ADR 0019). |
| **Per-hour model** | A separate model for each hour of the day, fitted only on rows of that hour. | 24 OLS models (ADR 0016). |
| **Release asset** | A file attached to a GitHub Release. Anyone can download it from a fixed URL when the repository is public. | `.../releases/download/data-smard-v1/smard_raw.tar.gz` |
| **Residual load** | Load minus wind and solar generation. A strong driver of price. | — |
| **rMAE** (relative MAE) | MAE divided by the MAE of the reference forecast on the same period. Below 1 means better than the reference on the same days (as in `epftoolbox`). | rMAE 1.024 of seasonal naive 168 h on 2023–2024. |
| **RMSE** (root mean squared error) | The square root of the mean squared error. It penalises large errors more than MAE. | — |
| **Rolling-origin** | A backtest in which the forecast start point moves forward step by step. | One origin per day. |
| **SARIMAX** | Seasonal ARIMA with exogenous variables: the value depends on its own past values (AR), past errors (MA), a seasonal version of both, and regressors. | SARIMAX(1,1,1)x(1,0,1,7) per local hour, with holiday features (ADR 0020). |
| **Seasonal naive** | A forecast that repeats the value of one season before. | Load at the same hour 168 h before. |
| **Seasonal residual** | The value minus its expected seasonal value. Here: load minus the median of the same year, month and hour of week. | −30 GW on 25 December. |
| **Selection bias** | An error estimate that is too optimistic because the same data chose the model and scored it. A form of leakage. | Never tune on 2023–2024. |
| **Similar-day naive** | Copies the newest similar day known at the cut-off: D−2 for Wed–Fri, D−7 otherwise. The standard EPF naive (D−1 / D−7) moved to D−2. Reference of rMAE and MASE. | MAE 2,439 MW on 2023–2024. |
| **TSO forecast** (transmission system operator) | The day-ahead total load forecast that the four German grid operators publish on ENTSO-E (document A65). Our professional benchmark. | SMARD filter 411; rMAE 0.80 on 2023–2024 (ADR 0024). |
| **UTC** | Coordinated Universal Time. It has no clock changes. | All stored timestamps. |
| **Validation slice** | The last part of the training rows, kept out of the fit and used only for choices (trees, hyperparameters). Always temporal. | 2022 for scored year 2023 (ADR 0017). |
| **Vintage** | The version of a data value at one publication time. A revised value is a new vintage. | We use the latest vintage of load, not the first one published (ADR 0014). |
| **Yearly refit** | The model for year Y is fitted again on all data known at the cut-off of 1 January of Y. | 2023 from data to 31 Dec 2022 08:00 (ADR 0016). |
