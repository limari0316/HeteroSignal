"""Tests for the chronological supervised-learning baseline."""

import pandas as pd
import pytest

from heterosignal.modeling import run_random_forest_experiment


def test_random_forest_uses_chronological_holdout() -> None:
    data = pd.DataFrame(
        {
            "date": pd.date_range("2020-01-01", periods=20, freq="MS"),
            "inflation_rate": [2 + i * 0.1 for i in range(20)],
            "unemployment_rate": [8 - i * 0.05 for i in range(20)],
            "target": [10 + i * 0.2 for i in range(20)],
        }
    )

    result = run_random_forest_experiment(
        data,
        target="target",
        date_column="date",
        feature_columns=["inflation_rate", "unemployment_rate"],
        n_estimators=20,
    )

    assert len(result.train_index) == 15
    assert len(result.test_index) == 5
    assert result.split_date == pd.Timestamp("2021-04-01")
    assert result.train_index.max() < result.test_index.min()
    assert set(result.metrics) == {"mae", "rmse", "r2"}
    assert result.predictions.notna().all()


def test_random_forest_rejects_missing_values() -> None:
    data = pd.DataFrame(
        {"date": pd.date_range("2020-01-01", periods=6, freq="MS"),
         "feature": [1, 2, None, 4, 5, 6], "target": [2, 3, 4, 5, 6, 7]}
    )

    with pytest.raises(ValueError, match="cannot contain missing values"):
        run_random_forest_experiment(
            data, target="target", date_column="date", feature_columns=["feature"]
        )


def test_random_forest_rejects_target_as_feature() -> None:
    data = pd.DataFrame(
        {"date": pd.date_range("2020-01-01", periods=6, freq="MS"),
         "feature": [1, 2, 3, 4, 5, 6], "target": [2, 3, 4, 5, 6, 7]}
    )

    with pytest.raises(ValueError, match="cannot be model features"):
        run_random_forest_experiment(
            data, target="target", date_column="date",
            feature_columns=["feature", "target"]
        )
