"""Simple, reproducible forecasting baselines for economic time series."""

from __future__ import annotations

import math

import pandas as pd


def _validate_series(values: pd.Series) -> pd.Series:
    if not isinstance(values, pd.Series):
        raise TypeError("values must be a pandas Series")
    numeric = pd.to_numeric(values, errors="raise").astype(float)
    if numeric.empty:
        raise ValueError("values must contain at least one observation")
    if numeric.isna().any() or not numeric.map(math.isfinite).all():
        raise ValueError("values must be finite and contain no missing values")
    return numeric


def naive_forecast(values: pd.Series, horizon: int = 1) -> pd.Series:
    """Forecast each future period using the last observed value."""
    series = _validate_series(values)
    if horizon < 1:
        raise ValueError("horizon must be at least 1")
    return pd.Series([float(series.iloc[-1])] * horizon, name="forecast")


def moving_average_forecast(
    values: pd.Series,
    horizon: int = 1,
    window: int = 3,
) -> pd.Series:
    """Forecast future periods using the mean of the last window values."""
    series = _validate_series(values)
    if horizon < 1:
        raise ValueError("horizon must be at least 1")
    if window < 1:
        raise ValueError("window must be at least 1")
    level = float(series.tail(window).mean())
    return pd.Series([level] * horizon, name="forecast")


def evaluate_forecast(actual: pd.Series, predicted: pd.Series) -> dict[str, float]:
    """Calculate MAE and RMSE for aligned actual and predicted values."""
    actual_values = _validate_series(actual).reset_index(drop=True)
    predicted_values = _validate_series(predicted).reset_index(drop=True)
    if len(actual_values) != len(predicted_values):
        raise ValueError("actual and predicted must have the same length")

    errors = actual_values - predicted_values
    return {
        "mae": float(errors.abs().mean()),
        "rmse": float((errors.pow(2).mean()) ** 0.5),
    }
