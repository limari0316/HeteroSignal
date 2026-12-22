from __future__ import annotations

import pandas as pd
import pytest

from scripts.run_world_bank_ml_experiment import INDICATORS, run_world_bank_ml_experiment


def _panel() -> pd.DataFrame:
    rows = []
    for country_index, country in enumerate(["CAN", "GBR", "USA"]):
        for year_index, year in enumerate(range(2012, 2024)):
            values = {
                INDICATORS[0]: 2.0 + year_index * 0.1 + country_index * 0.2,
                INDICATORS[1]: 1.5 + year_index * 0.05 + country_index * 0.1,
                INDICATORS[2]: 5.0 - year_index * 0.1 + country_index * 0.2,
                INDICATORS[3]: 1_000_000 + year_index * 10_000 + country_index * 50_000,
                INDICATORS[4]: 50.0 + year_index * 0.3 + country_index,
                INDICATORS[5]: 3.0 + year_index * 0.02 + country_index * 0.1,
            }
            for indicator, value in values.items():
                rows.append({
                    "country": country,
                    "indicator": indicator,
                    "date": f"{year}-01-01",
                    "value": value,
                })
    return pd.DataFrame(rows)


def test_run_world_bank_ml_experiment_uses_lagged_features_and_baselines(tmp_path) -> None:
    source = tmp_path / "wdi.csv"
    _panel().to_csv(source, index=False)

    metrics, predictions, metadata = run_world_bank_ml_experiment(
        source,
        tmp_path / "metrics.csv",
        tmp_path / "predictions.csv",
        tmp_path / "metadata.json",
        tmp_path / "diagnostics.csv",
        tmp_path / "temporal.csv",
        tmp_path / "importance.csv",
        n_estimators=20,
    )

    assert set(metrics["model"]) == {"random_forest", "extra_trees", "gradient_boosting", "naive", "moving_average"}
    assert len(metrics) == 5
    assert len(predictions) == 45
    assert (tmp_path / "diagnostics.csv").exists()
    assert (tmp_path / "temporal.csv").exists()
    assert (tmp_path / "importance.csv").exists()
    assert set(pd.read_csv(tmp_path / "temporal.csv")["model"]) == set(metrics["model"])
    assert metadata["rows_before_complete_case_filter"] == 36
    assert metadata["rows_used"] == 27
    assert metadata["n_train"] == 18
    assert metadata["n_test"] == 9
    assert metadata["split_date"] == "2021-01-01"
    assert (tmp_path / "metadata.json").exists()


def test_run_world_bank_ml_experiment_rejects_duplicate_observations(tmp_path) -> None:
    source = tmp_path / "wdi.csv"
    data = _panel()
    data = pd.concat([data, data.iloc[[0]]], ignore_index=True)
    data.to_csv(source, index=False)

    with pytest.raises(ValueError, match="Duplicate"):
        run_world_bank_ml_experiment(
            source,
            tmp_path / "metrics.csv",
            tmp_path / "predictions.csv",
            tmp_path / "metadata.json",
        )
