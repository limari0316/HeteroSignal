"""Tests for simple forecasting baselines."""

import pandas as pd
import pytest

from heterosignal.forecasting import (
    evaluate_forecast,
    moving_average_forecast,
    naive_forecast,
)


def test_naive_forecast_repeats_last_observation() -> None:
    result = naive_forecast(pd.Series([2.0, 3.0, 4.5]), horizon=2)
    assert result.tolist() == [4.5, 4.5]


def test_moving_average_forecast_uses_last_window() -> None:
    result = moving_average_forecast(
        pd.Series([1.0, 2.0, 3.0, 8.0]), horizon=2, window=2
    )
    assert result.tolist() == [5.5, 5.5]


def test_forecast_rejects_empty_series() -> None:
    with pytest.raises(ValueError, match="at least one"):
        naive_forecast(pd.Series(dtype=float))


def test_evaluate_forecast_returns_mae_and_rmse() -> None:
    metrics = evaluate_forecast(
        pd.Series([2.0, 4.0]),
        pd.Series([1.0, 6.0]),
    )
    assert metrics["mae"] == 1.5
    assert metrics["rmse"] == pytest.approx(2.5 ** 0.5)


def test_evaluate_forecast_rejects_different_lengths() -> None:
    with pytest.raises(ValueError, match="same length"):
        evaluate_forecast(pd.Series([1.0]), pd.Series([1.0, 2.0]))


def test_rolling_origin_evaluation_uses_expanding_history() -> None:
    from heterosignal.forecasting import rolling_origin_evaluation

    values = pd.Series([10.0, 12.0, 14.0, 16.0, 18.0])
    result = rolling_origin_evaluation(values, min_train_size=3, moving_average_window=2)

    assert len(result) == 4
    assert set(result["model"]) == {"naive", "moving_average"}
    first_origin = result.loc[result["origin_index"] == 3].set_index("model")
    assert first_origin.loc["naive", "prediction"] == pytest.approx(14.0)
    assert first_origin.loc["moving_average", "prediction"] == pytest.approx(13.0)
    assert (result["actual"] == 16.0).sum() == 2


def test_rolling_origin_evaluation_requires_enough_history() -> None:
    from heterosignal.forecasting import rolling_origin_evaluation

    with pytest.raises(ValueError, match="less than series length"):
        rolling_origin_evaluation(pd.Series([1.0, 2.0]), min_train_size=2)
