from __future__ import annotations

import pandas as pd
import pytest

from scripts.evaluate_world_bank_baselines import evaluate_world_bank_baselines


def test_evaluate_world_bank_baselines_writes_metrics_and_predictions(tmp_path) -> None:
    source = tmp_path / "observations.csv"
    pd.DataFrame(
        [
            {"country": "USA", "indicator": "GDP", "date": f"{year}-01-01", "value": year - 2010}
            for year in range(2010, 2015)
        ]
        + [
            {"country": "GBR", "indicator": "GDP", "date": f"{year}-01-01", "value": year - 2000}
            for year in (2011, 2013, 2014, 2015)
        ]
    ).to_csv(source, index=False)

    metrics_path = tmp_path / "metrics.csv"
    predictions_path = tmp_path / "predictions.csv"
    metrics, predictions = evaluate_world_bank_baselines(
        source, metrics_path, predictions_path, min_train_size=2, moving_average_window=2
    )

    assert metrics_path.exists()
    assert predictions_path.exists()
    assert len(metrics) == 4
    assert set(metrics["model"]) == {"naive", "moving_average"}
    assert len(predictions) == 10
    gbr = metrics.loc[metrics["country"] == "GBR"]
    assert set(gbr["first_forecast_date"]) == {"2014-01-01"}
    assert set(gbr["n_observations"]) == {4}


def test_evaluate_world_bank_baselines_rejects_duplicate_keys(tmp_path) -> None:
    source = tmp_path / "observations.csv"
    pd.DataFrame(
        [
            {"country": "USA", "indicator": "GDP", "date": "2020-01-01", "value": 1},
            {"country": "USA", "indicator": "GDP", "date": "2020-01-01", "value": 2},
        ]
    ).to_csv(source, index=False)

    with pytest.raises(ValueError, match="Duplicate"):
        evaluate_world_bank_baselines(
            source,
            tmp_path / "metrics.csv",
            tmp_path / "predictions.csv",
            min_train_size=1,
        )
