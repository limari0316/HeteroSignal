"""Tests for the World Bank command-line retrieval workflow."""

import json

import pandas as pd
import pytest

from heterosignal import cli


def test_fetch_world_bank_writes_csv_and_provenance(tmp_path, monkeypatch) -> None:
    def fake_download(country, indicators, start_year, end_year):
        assert (country, indicators, start_year, end_year) == (
            "USA", ["NY.GDP.MKTP.CD"], 2000, 2020
        )
        return pd.DataFrame(
            [{
                "country": "USA",
                "indicator": "NY.GDP.MKTP.CD",
                "date": "2020-01-01",
                "value": 2.5,
                "unit": "current US$",
                "source": "World Bank: World Development Indicators",
            }]
        )

    monkeypatch.setattr(cli, "download_world_bank_indicators", fake_download)
    output = tmp_path / "extract" / "usa_gdp.csv"

    result = cli.fetch_world_bank(
        country="USA",
        indicators=["NY.GDP.MKTP.CD"],
        start_year=2000,
        end_year=2020,
        output=output,
    )

    assert result.exists()
    assert len(pd.read_csv(result)) == 1
    metadata = json.loads(output.with_suffix(".metadata.json").read_text())
    assert metadata["source"] == "The World Bank Indicators API v2"
    assert metadata["world_bank_dataset"] == "World Development Indicators (WDI)"
    assert metadata["world_bank_source_id"] == 2
    assert metadata["row_count"] == 1
    assert metadata["indicator_codes"] == ["NY.GDP.MKTP.CD"]
    assert metadata["retrieved_at_utc"].endswith("+00:00")


def test_fetch_world_bank_requires_csv_output(tmp_path) -> None:
    with pytest.raises(ValueError, match=".csv"):
        cli.fetch_world_bank(
            country="USA",
            indicators=["NY.GDP.MKTP.CD"],
            start_year=2000,
            end_year=2020,
            output=tmp_path / "data.json",
        )



def test_fetch_world_bank_supports_multiple_countries(tmp_path, monkeypatch) -> None:
    requested = {}

    def fake_download(countries, indicators, start_year, end_year):
        requested["args"] = (countries, indicators, start_year, end_year)
        return pd.DataFrame(
            [{
                "country": code,
                "indicator": "NY.GDP.MKTP.CD",
                "date": "2020-01-01",
                "value": 1.0,
                "unit": "current US$",
                "source": "World Bank: World Development Indicators",
            } for code in countries]
        )

    monkeypatch.setattr(cli, "download_world_bank_countries", fake_download)
    countries = ["GBR", "ITA", "ESP", "BEL", "AUT", "FRA", "USA", "AUS", "RUS", "LUX", "DEU", "NLD", "SWE", "CHE", "CAN", "JPN", "KOR", "IND", "BRA", "SGP"]
    output = tmp_path / "multi_country.csv"

    cli.fetch_world_bank(
        countries=countries,
        indicators=["NY.GDP.MKTP.CD"],
        start_year=2000,
        end_year=2023,
        output=output,
    )

    assert requested["args"] == (
        countries, ["NY.GDP.MKTP.CD"], 2000, 2023
    )
    metadata = json.loads(output.with_suffix(".metadata.json").read_text())
    assert metadata["country_codes"] == countries
    assert len(pd.read_csv(output)) == len(countries)


def test_cli_loads_country_and_indicator_configuration(tmp_path, monkeypatch) -> None:
    config = {
        "country_codes_iso3": ["GBR", "SGP"],
        "indicators": [{"code": "NY.GDP.MKTP.KD.ZG", "name": "GDP growth", "unit": "%"}],
        "start_year": 2000,
        "end_year": 2023,
    }
    config_path = tmp_path / "comparison.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    output = tmp_path / "comparison.csv"
    requested = {}

    def fake_download(countries, indicators, start_year, end_year):
        requested["values"] = (countries, indicators, start_year, end_year)
        return pd.DataFrame(
            [{
                "country": country,
                "indicator": indicators[0],
                "date": "2023-01-01",
                "value": 2.0,
                "unit": "%",
                "source": "World Bank: Indicators API",
            } for country in countries]
        )

    monkeypatch.setattr(cli, "download_world_bank_countries", fake_download)
    monkeypatch.setattr(
        "sys.argv",
        ["heterosignal", "fetch-world-bank", "--config", str(config_path),
         "--output", str(output)],
    )

    cli.main()

    assert requested["values"] == (
        ["GBR", "SGP"], ["NY.GDP.MKTP.KD.ZG"], 2000, 2023
    )
    metadata = json.loads(output.with_suffix(".metadata.json").read_text())
    assert metadata["country_codes"] == ["GBR", "SGP"]
    assert metadata["indicator_metadata"][0]["unit"] == "%"
    assert set(pd.read_csv(output)["unit"]) == {"%"}
