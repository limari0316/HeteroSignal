from __future__ import annotations

import json

import pandas as pd
import pytest

from scripts.validate_world_bank_extract import build_coverage_report


def test_build_coverage_report_preserves_missing_years(tmp_path) -> None:
    config = {
        "country_codes_iso3": ["GBR", "SGP"],
        "start_year": 2020,
        "end_year": 2022,
        "indicators": [{"code": "GDP"}, {"code": "CPI"}],
    }
    config_path = tmp_path / "config.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    input_path = tmp_path / "data.csv"
    pd.DataFrame(
        [
            {"country": "GBR", "indicator": "GDP", "date": "2020-01-01", "value": 1},
            {"country": "GBR", "indicator": "GDP", "date": "2022-01-01", "value": 2},
            {"country": "SGP", "indicator": "GDP", "date": "2021-01-01", "value": 3},
            {"country": "GBR", "indicator": "CPI", "date": "2020-01-01", "value": 4},
            {"country": "SGP", "indicator": "CPI", "date": "2022-01-01", "value": 5},
        ]
    ).to_csv(input_path, index=False)

    report = build_coverage_report(config_path, input_path)

    gbr_gdp = report.loc[
        (report["country"] == "GBR") & (report["indicator"] == "GDP")
    ].iloc[0]
    assert gbr_gdp["observed_years"] == 2
    assert gbr_gdp["missing_years"] == "2021"
    assert gbr_gdp["completeness_pct"] == pytest.approx(66.67)


def test_build_coverage_report_rejects_duplicate_observations(tmp_path) -> None:
    config = {
        "country_codes_iso3": ["GBR"],
        "start_year": 2020,
        "end_year": 2020,
        "indicators": [{"code": "GDP"}],
    }
    config_path = tmp_path / "config.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    input_path = tmp_path / "data.csv"
    pd.DataFrame(
        [
            {"country": "GBR", "indicator": "GDP", "date": "2020-01-01", "value": 1},
            {"country": "GBR", "indicator": "GDP", "date": "2020-01-01", "value": 2},
        ]
    ).to_csv(input_path, index=False)

    with pytest.raises(ValueError, match="Duplicate"):
        build_coverage_report(config_path, input_path)
