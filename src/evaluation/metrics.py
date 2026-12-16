"""Point forecast metrics: MAE, RMSE and scaled MAE (ADR 0015).

`scaled_mae` divides the MAE by the MAE of a reference forecast. The scale decides the name,
as in epftoolbox (Lago et al. 2021), with the similar-day naive as the reference:
- rMAE (main): scale = MAE of the reference on the same scored window.
- MASE (check): scale = MAE of the reference on the in-sample (training) years before the window.
"""

import numpy as np
import pandas as pd


def mae(actual: pd.Series, forecast: pd.Series) -> float:
    """Mean absolute error, in the unit of the target."""
    return float(np.mean(np.abs(np.asarray(actual) - np.asarray(forecast))))


def rmse(actual: pd.Series, forecast: pd.Series) -> float:
    """Root mean squared error, in the unit of the target."""
    return float(np.sqrt(np.mean((np.asarray(actual) - np.asarray(forecast)) ** 2)))


def scaled_mae(actual: pd.Series, forecast: pd.Series, scale: float) -> float:
    """MAE divided by `scale`, the MAE of a reference forecast. Below 1 beats the reference."""
    return mae(actual, forecast) / scale
