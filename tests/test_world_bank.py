"""Tests for the World Bank Indicators API client without network access."""

import json
from io import BytesIO
from urllib.parse import parse_qs, urlparse

import pytest

from heterosignal import world_bank


def test_download_world_bank_indicators_paginates_and_normalises(monkeypatch) -> None:
    requests = []

    pages = {
        1: [
            {"page": 1, "pages": 2},
            [
                {
                    "countryiso3code": "USA",
                    "country": {"id": "US"},
                    "indicator": {"id": "NY.GDP.MKTP.CD"},
                    "date": "2022",
                    "value": 100.5,
                    "unit": "",
                    "source": {"value": "World Development Indicators"},
                }
            ],
        ],
        2: [
            {"page": 2, "pages": 2},
            [
                {
                    "countryiso3code": "USA",
                    "country": {"id": "US"},
                    "indicator": {"id": "NY.GDP.MKTP.CD"},
                    "date": "2023",
                    "value": None,
                    "unit": "",
                    "source": {"value": "World Development Indicators"},
                }
            ],
        ],
    }

    def fake_urlopen(url, timeout):
        requests.append((url, timeout))
        page = int(parse_qs(urlparse(url).query)["page"][0])
        return BytesIO(json.dumps(pages[page]).encode("utf-8"))

    monkeypatch.setattr(world_bank, "urlopen", fake_urlopen)

    result = world_bank.download_world_bank_indicators(
        "usa", ["NY.GDP.MKTP.CD"], 2022, 2023
    )

    assert len(requests) == 2
    assert "date=2022:2023" in requests[0][0]
    assert parse_qs(urlparse(requests[0][0]).query)["source"] == ["2"]
    assert result.to_dict("records") == [
        {
            "country": "USA",
            "indicator": "NY.GDP.MKTP.CD",
            "date": "2022-01-01",
            "value": 100.5,
            "unit": "",
            "source": "World Bank: World Development Indicators",
        }
    ]


def test_download_world_bank_indicators_validates_country_code() -> None:
    with pytest.raises(ValueError, match="ISO3"):
        world_bank.download_world_bank_indicators("US", ["NY.GDP.MKTP.CD"], 2020, 2023)


def test_download_world_bank_indicators_validates_year_range() -> None:
    with pytest.raises(ValueError, match="year range"):
        world_bank.download_world_bank_indicators("USA", ["NY.GDP.MKTP.CD"], 2025, 2020)



def test_download_world_bank_countries_combines_and_sorts(monkeypatch) -> None:
    requested = []

    def fake_download(country, indicators, start_year, end_year, *, timeout=30):
        requested.append(country)
        return __import__("pandas").DataFrame(
            [{
                "country": country,
                "indicator": "NY.GDP.MKTP.CD",
                "date": "2020-01-01",
                "value": 10.0,
                "unit": "",
                "source": "World Bank: Indicators API",
            }]
        )

    monkeypatch.setattr(world_bank, "download_world_bank_indicators", fake_download)
    result = world_bank.download_world_bank_countries(
        ["usa", "gbr"], ["NY.GDP.MKTP.CD"], 2000, 2023
    )

    assert requested == ["USA", "GBR"]
    assert result["country"].tolist() == ["GBR", "USA"]


def test_download_world_bank_countries_rejects_duplicate_codes() -> None:
    with pytest.raises(ValueError, match="duplicates"):
        world_bank.download_world_bank_countries(
            ["USA", "usa"], ["NY.GDP.MKTP.CD"], 2000, 2023
        )

def test_download_world_bank_countries_isolates_each_indicator(monkeypatch) -> None:
    requested = []

    def fake_download(country, indicators, start_year, end_year, *, timeout=30):
        requested.append((country, indicators))
        return __import__("pandas").DataFrame(
            columns=world_bank.OUTPUT_COLUMNS
        )

    monkeypatch.setattr(world_bank, "download_world_bank_indicators", fake_download)
    world_bank.download_world_bank_countries(
        ["USA", "GBR"], ["GDP", "CPI"], 2000, 2023
    )

    assert requested == [
        ("USA", ["GDP", "CPI"]),
        ("GBR", ["GDP", "CPI"]),
    ]


def test_download_world_bank_countries_adds_context_to_api_errors(monkeypatch) -> None:
    def fake_download(country, indicators, start_year, end_year, *, timeout=30):
        raise ValueError("invalid API parameter")

    monkeypatch.setattr(world_bank, "download_world_bank_indicators", fake_download)
    with pytest.raises(ValueError, match="country USA and indicator GDP"):
        world_bank.download_world_bank_countries(
            ["USA"], ["GDP", "CPI"], 2000, 2023
        )

def test_download_world_bank_countries_falls_back_to_individual_indicators(monkeypatch) -> None:
    requested = []

    def fake_download(country, indicators, start_year, end_year, *, timeout=30):
        requested.append(indicators)
        if len(indicators) > 1:
            raise ValueError("combined request rejected")
        return __import__("pandas").DataFrame(
            [{
                "country": country,
                "indicator": indicators[0],
                "date": "2020-01-01",
                "value": 1.0,
                "unit": "",
                "source": "World Bank: Indicators API",
            }]
        )

    monkeypatch.setattr(world_bank, "download_world_bank_indicators", fake_download)
    result = world_bank.download_world_bank_countries(
        ["USA"], ["GDP", "CPI"], 2020, 2020
    )

    assert requested == [["GDP", "CPI"], ["GDP"], ["CPI"]]
    assert set(result["indicator"]) == {"GDP", "CPI"}

