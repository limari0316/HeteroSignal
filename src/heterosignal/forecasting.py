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



def rolling_origin_evaluation(
    values: pd.Series,
    *,
    min_train_size: int = 3,
    moving_average_window: int = 3,
) -> pd.DataFrame:
    """Compare naive and moving-average one-step forecasts over expanding origins.

    At each origin, only observations strictly before the target index are used.
    The returned long-form table supports model-wise MAE/RMSE aggregation.
    """
    series = _validate_series(values).reset_index(drop=True)
    if min_train_size < 2 or min_train_size >= len(series):
        raise ValueError("min_train_size must be at least 2 and less than series length")
    if moving_average_window < 1:
        raise ValueError("moving_average_window must be at least 1")

    rows: list[dict[str, float | int | str]] = []
    for origin in range(min_train_size, len(series)):
        history = series.iloc[:origin]
        actual = float(series.iloc[origin])
        forecasts = {
            "naive": float(naive_forecast(history).iloc[0]),
            "moving_average": float(
                moving_average_forecast(history, window=moving_average_window).iloc[0]
            ),
        }
        for model_name, prediction in forecasts.items():
            rows.append(
                {
                    "origin_index": origin,
                    "model": model_name,
                    "actual": actual,
                    "prediction": prediction,
                    "absolute_error": abs(actual - prediction),
                    "squared_error": (actual - prediction) ** 2,
                }
            )
    return pd.DataFrame(rows)
