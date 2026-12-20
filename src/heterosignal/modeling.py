"""Leakage-aware supervised regression experiment utilities.

This module provides an experimental Random Forest baseline. It is not a
validated economic forecasting model; evaluation must use chronologically
ordered observations and genuinely out-of-sample data.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


@dataclass
class RegressionExperiment:
    """Fitted model and its time-ordered evaluation outputs."""

    model: RandomForestRegressor
    feature_columns: list[str]
    train_index: pd.Index
    test_index: pd.Index
    predictions: pd.Series
    metrics: dict[str, float]
    split_date: pd.Timestamp


def run_random_forest_experiment(
    data: pd.DataFrame,
    *,
    target: str,
    date_column: str,
    feature_columns: list[str],
    test_fraction: float = 0.25,
    random_state: int = 42,
    n_estimators: int = 200,
) -> RegressionExperiment:
    """Fit a Random Forest using an ordered holdout split (never shuffled).

    Rows are sorted by date; the final fraction is held out for testing.
    Missing/non-finite features and targets are rejected rather than silently
    imputed. Callers remain responsible for ensuring features are available
    at prediction time and do not contain future information.
    """
    if not isinstance(data, pd.DataFrame):
        raise TypeError("data must be a pandas DataFrame")
    if target not in data or date_column not in data:
        raise ValueError("target and date columns must exist")
    if not feature_columns or len(set(feature_columns)) != len(feature_columns):
        raise ValueError("feature_columns must be a non-empty unique list")
    missing = set(feature_columns) - set(data.columns)
    if missing:
        raise ValueError(f"Missing feature columns: {sorted(missing)}")
    if target in feature_columns or date_column in feature_columns:
        raise ValueError("target and date columns cannot be model features")
    if not 0.1 <= test_fraction <= 0.5:
        raise ValueError("test_fraction must be between 0.1 and 0.5")
    if n_estimators < 1:
        raise ValueError("n_estimators must be positive")

    frame = data[[date_column, target, *feature_columns]].copy()
    frame[date_column] = pd.to_datetime(frame[date_column], errors="raise")
    frame[target] = pd.to_numeric(frame[target], errors="raise")
    for column in feature_columns:
        frame[column] = pd.to_numeric(frame[column], errors="raise")
    if frame.isna().any().any():
        raise ValueError("model data cannot contain missing values")
    if not frame.select_dtypes(include="number").map(
        lambda value: pd.notna(value) and abs(value) != float("inf")
    ).all().all():
        raise ValueError("model data must contain finite numeric values")
    frame = frame.sort_values(date_column, kind="stable").reset_index(drop=True)

    unique_dates = frame[date_column].drop_duplicates().sort_values().reset_index(drop=True)
    split_at = int(len(unique_dates) * (1 - test_fraction))
    if split_at < 3 or len(unique_dates) - split_at < 2:
        raise ValueError("need at least 3 training dates and 2 test dates")
    split_date = pd.Timestamp(unique_dates.iloc[split_at])
    train = frame.loc[frame[date_column] < split_date]
    test = frame.loc[frame[date_column] >= split_date]
    if len(train) < 3 or len(test) < 2:
        raise ValueError("chronological split must contain at least 3 train rows and 2 test rows")

    model = RandomForestRegressor(
        n_estimators=n_estimators,
        random_state=random_state,
        n_jobs=1,
    )
    model.fit(train[feature_columns], train[target])
    predicted = model.predict(test[feature_columns])
    predictions = pd.Series(predicted, index=test.index, name="prediction")
    actual = test[target]
    metrics = {
        "mae": float(mean_absolute_error(actual, predicted)),
        "rmse": float(mean_squared_error(actual, predicted) ** 0.5),
        "r2": float(r2_score(actual, predicted)),
    }
    return RegressionExperiment(
        model=model,
        feature_columns=feature_columns,
        train_index=train.index,
        test_index=test.index,
        predictions=predictions,
        metrics=metrics,
        split_date=split_date,
    )



@dataclass
class RollingOriginRegressionExperiment:
    """Fold-level metrics and out-of-sample predictions for temporal evaluation."""

    fold_metrics: pd.DataFrame
    predictions: pd.DataFrame


def run_rolling_origin_random_forest(
    data: pd.DataFrame,
    *,
    target: str,
    date_column: str,
    feature_columns: list[str],
    min_train_dates: int = 5,
    horizon_dates: int = 1,
    step_dates: int = 1,
    random_state: int = 42,
    n_estimators: int = 200,
) -> RollingOriginRegressionExperiment:
    """Evaluate a Random Forest with expanding-window temporal folds.

    Every fold trains only on dates strictly earlier than its test window.
    The input must already contain features that would have been available at
    each prediction date; this function cannot reconstruct publication vintages.
    """
    if not isinstance(data, pd.DataFrame):
        raise TypeError("data must be a pandas DataFrame")
    if target not in data or date_column not in data:
        raise ValueError("target and date columns must exist")
    if not feature_columns or len(set(feature_columns)) != len(feature_columns):
        raise ValueError("feature_columns must be a non-empty unique list")
    missing = set(feature_columns) - set(data.columns)
    if missing:
        raise ValueError(f"Missing feature columns: {sorted(missing)}")
    if target in feature_columns or date_column in feature_columns:
        raise ValueError("target and date columns cannot be model features")
    if min_train_dates < 3 or horizon_dates < 1 or step_dates < 1:
        raise ValueError("min_train_dates must be >=3; horizon_dates and step_dates must be positive")
    if n_estimators < 1:
        raise ValueError("n_estimators must be positive")

    frame = data[[date_column, target, *feature_columns]].copy()
    frame[date_column] = pd.to_datetime(frame[date_column], errors="raise")
    frame[target] = pd.to_numeric(frame[target], errors="raise")
    for column in feature_columns:
        frame[column] = pd.to_numeric(frame[column], errors="raise")
    if frame.isna().any().any():
        raise ValueError("model data cannot contain missing values")
    numeric = frame[[target, *feature_columns]]
    if not numeric.map(lambda value: abs(float(value)) != float("inf")).all().all():
        raise ValueError("model data must contain finite numeric values")

    dates = sorted(frame[date_column].drop_duplicates())
    if len(dates) < min_train_dates + horizon_dates:
        raise ValueError("not enough distinct dates for one temporal evaluation fold")

    metric_rows: list[dict[str, float | int | str]] = []
    prediction_frames: list[pd.DataFrame] = []
    fold = 0
    for test_start in range(min_train_dates, len(dates) - horizon_dates + 1, step_dates):
        train_dates = dates[:test_start]
        test_dates = dates[test_start : test_start + horizon_dates]
        train = frame.loc[frame[date_column].isin(train_dates)]
        test = frame.loc[frame[date_column].isin(test_dates)]
        if len(train) < 3 or len(test) < 2:
            continue

        model = RandomForestRegressor(
            n_estimators=n_estimators,
            random_state=random_state,
            n_jobs=1,
        )
        model.fit(train[feature_columns], train[target])
        predicted = model.predict(test[feature_columns])
        actual = test[target]
        fold += 1
        metric_rows.append(
            {
                "fold": fold,
                "train_end": str(pd.Timestamp(train_dates[-1]).date()),
                "test_start": str(pd.Timestamp(test_dates[0]).date()),
                "test_end": str(pd.Timestamp(test_dates[-1]).date()),
                "train_rows": len(train),
                "test_rows": len(test),
                "mae": float(mean_absolute_error(actual, predicted)),
                "rmse": float(mean_squared_error(actual, predicted) ** 0.5),
                "r2": float(r2_score(actual, predicted)),
            }
        )
        prediction_frames.append(
            pd.DataFrame(
                {
                    date_column: test[date_column].to_numpy(),
                    "actual": actual.to_numpy(),
                    "prediction": predicted,
                    "fold": fold,
                }
            )
        )

    if not metric_rows:
        raise ValueError("no valid temporal folds could be evaluated")
    return RollingOriginRegressionExperiment(
        fold_metrics=pd.DataFrame(metric_rows),
        predictions=pd.concat(prediction_frames, ignore_index=True),
    )
