from __future__ import annotations

import pandas as pd
import pytest

from heterosignal.swiss_fso import load_swiss_fso_cpi


def _source_frame() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "country": "CHE",
                "provider": "Swiss Federal Statistical Office",
                "source_url": "https://example.test/fso.xlsx",
                "frequency": "monthly",
                "period": "2021-01-01",
                "index_base": "2020-12-01",
                "index_value": 100.2,
                "unit": "index_points",
            },
            {
                "country": "CHE",
                "provider": "Swiss Federal Statistical Office",
                "source_url": "https://example.test/fso.xlsx",
                "frequency": "monthly",
                "period": "2021-01-01",
                "index_base": "2015-12-01",
                "index_value": 101.1,
                "unit": "index_points",
            },
            {
                "country": "CHE",
                "provider": "Swiss Federal Statistical Office",
                "source_url": "https://example.test/fso.xlsx",
                "frequency": "annual",
                "period": "2021",
                "index_base": "2020-12-01",
                "index_value": 100.5,
                "unit": "index_points",
            },
        ]
    )


def test_loader_selects_one_monthly_base_and_maps_common_observation_fields(tmp_path):
    path = tmp_path / "swiss.csv"
    _source_frame().to_csv(path, index=False)

    result = load_swiss_fso_cpi(path, index_base="2020-12-01")

    assert len(result) == 1
    row = result.iloc[0]
    assert row["country"] == "CHE"
    assert row["indicator"] == "cpi_index_2020_12"
    assert row["date"] == pd.Timestamp("2021-01-01")
    assert row["value"] == pytest.approx(100.2)
    assert row["unit"] == "index_points"
    assert row["frequency"] == "monthly"
    assert row["index_base"] == "2020-12-01"


def test_loader_rejects_missing_index_base(tmp_path):
    path = tmp_path / "swiss.csv"
    _source_frame().to_csv(path, index=False)

    with pytest.raises(ValueError, match="No monthly observations"):
        load_swiss_fso_cpi(path, index_base="1990-01-01")


def test_loader_rejects_duplicate_selected_series(tmp_path):
    path = tmp_path / "swiss.csv"
    frame = pd.concat([_source_frame().iloc[[0]], _source_frame().iloc[[0]]], ignore_index=True)
    frame.to_csv(path, index=False)

    with pytest.raises(ValueError, match="Duplicate Swiss FSO CPI"):
        load_swiss_fso_cpi(path, index_base="2020-12-01")
