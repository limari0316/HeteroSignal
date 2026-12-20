from __future__ import annotations

import pandas as pd
import pytest

from heterosignal.modeling import run_rolling_origin_random_forest


def _panel() -> pd.DataFrame:
    rows = []
    for year in range(2015, 2023):
        for country_number in range(4):
            rows.append(
                {
                    "year": f"{year}-01-01",
                    "country_feature": float(country_number),
                    "lagged_growth": float(year - 2014) * 0.3 + country_number * 0.1,
                    "target_growth": float(year - 2014) * 0.5 + country_number * 0.2,
                }
            )
    return pd.DataFrame(rows)


def test_rolling_origin_random_forest_uses_expanding_temporal_folds():
    result = run_rolling_origin_random_forest(
        _panel(),
        target="target_growth",
        date_column="year",
        feature_columns=["country_feature", "lagged_growth"],
        min_train_dates=4,
        horizon_dates=1,
        step_dates=1,
        n_estimators=10,
    )

    assert len(result.fold_metrics) == 4
    assert result.fold_metrics["train_rows"].tolist() == [16, 20, 24, 28]
    assert result.fold_metrics["test_rows"].tolist() == [4, 4, 4, 4]
    assert result.predictions["fold"].nunique() == 4
    assert result.predictions.groupby("fold")["year"].nunique().eq(1).all()


def test_rolling_origin_random_forest_rejects_future_feature_columns():
    frame = _panel()
    with pytest.raises(ValueError, match="cannot be model features"):
        run_rolling_origin_random_forest(
            frame,
            target="target_growth",
            date_column="year",
            feature_columns=["target_growth"],
        )


def test_rolling_origin_random_forest_requires_enough_dates():
    with pytest.raises(ValueError, match="not enough distinct dates"):
        run_rolling_origin_random_forest(
            _panel().iloc[:8],
            target="target_growth",
            date_column="year",
            feature_columns=["country_feature", "lagged_growth"],
            min_train_dates=7,
            horizon_dates=2,
        )
