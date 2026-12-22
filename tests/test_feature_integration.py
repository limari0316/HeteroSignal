"""Tests for country-month integration of numeric and text features."""

import pandas as pd
import pytest

from heterosignal.feature_integration import build_integrated_features


def test_build_integrated_features_joins_on_country_and_month() -> None:
    observations = pd.DataFrame(
        {
            "country": ["Alandia", "Alandia", "Alandia", "Borealia"],
            "indicator": ["inflation_rate", "unemployment_rate", "inflation_rate", "inflation_rate"],
            "date": ["2024-01-01", "2024-01-01", "2024-02-01", "2024-01-01"],
            "value": [3.2, 5.1, 3.4, 2.7],
        }
    )
    documents = pd.DataFrame(
        {
            "country": ["Alandia", "Alandia", "Borealia"],
            "published_at": ["2024-01-15", "2024-01-20", "2024-01-20"],
            "document_id": ["a1", "a2", "b1"],
            "text": [
                "Inflation remains elevated.",
                "Job losses increased.",
                "Employment growth continues.",
            ],
        }
    )

    result = build_integrated_features(observations, documents)
    alandia = result.query("country == 'Alandia' and period == '2024-01'").iloc[0]

    assert len(result) == 3
    assert alandia["inflation_rate"] == pytest.approx(3.2)
    assert alandia["unemployment_rate"] == pytest.approx(5.1)
    assert alandia["inflation_pressure"] == pytest.approx(0.5)
    assert alandia["labour_weakness"] == pytest.approx(0.5)
    assert alandia["document_count"] == 2
    assert alandia["source_coverage"] == "both"


def test_build_integrated_features_preserves_unmatched_months() -> None:
    observations = pd.DataFrame(
        {"country": ["Alandia"], "indicator": ["inflation_rate"],
         "date": ["2024-01-01"], "value": [3.2]}
    )
    documents = pd.DataFrame(
        {"country": ["Borealia"], "published_at": ["2024-02-01"],
         "document_id": ["b1"], "text": ["Economic growth continues."]}
    )

    result = build_integrated_features(observations, documents)

    assert len(result) == 2
    assert set(result["source_coverage"]) == {"left_only", "right_only"}


def test_build_integrated_features_requires_geographic_keys() -> None:
    observations = pd.DataFrame(
        {"country": ["Alandia"], "indicator": ["inflation_rate"],
         "date": ["2024-01-01"], "value": [3.2]}
    )
    documents = pd.DataFrame(
        {"published_at": ["2024-01-01"], "document_id": ["a1"], "text": ["Inflation rises."]}
    )

    with pytest.raises(ValueError, match="Documents missing columns"):
        build_integrated_features(observations, documents)


def test_synthetic_sample_files_can_be_integrated() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    observations = pd.read_csv(root / "data/sample/economic_indicators.csv")
    documents = pd.read_csv(root / "data/sample/economic_news_aligned_sample.csv")

    result = build_integrated_features(observations, documents)

    assert not result.empty
    assert "inflation_rate" in result.columns
    assert "inflation_pressure" in result.columns
    assert set(result["source_coverage"]).issubset({"both", "left_only", "right_only"})


def test_annual_frequency_aligns_annual_data_with_all_documents_in_year() -> None:
    observations = pd.DataFrame(
        {
            "country": ["Alandia", "Alandia"],
            "indicator": ["gdp", "gdp"],
            "date": ["2023-01-01", "2024-01-01"],
            "value": [100.0, 110.0],
        }
    )
    documents = pd.DataFrame(
        {
            "country": ["Alandia", "Alandia", "Alandia"],
            "published_at": ["2023-02-01", "2023-11-15", "2024-04-10"],
            "document_id": ["d1", "d2", "d3"],
            "text": ["Economic growth is strong.", "Inflation remains high.", "Jobs are weakening."],
        }
    )

    result = build_integrated_features(observations, documents, frequency="annual")

    assert list(result["period"]) == ["2023", "2024"]
    assert result.loc[0, "document_count"] == 2
    assert result.loc[1, "document_count"] == 1
    assert set(result["source_coverage"]) == {"both"}


def test_feature_integration_rejects_unknown_frequency() -> None:
    observations = pd.DataFrame(
        {"country": ["Alandia"], "indicator": ["gdp"], "date": ["2024-01-01"], "value": [1]}
    )
    documents = pd.DataFrame(
        {"country": ["Alandia"], "published_at": ["2024-01-01"],
         "document_id": ["d1"], "text": ["Economic growth."]}
    )

    with pytest.raises(ValueError, match="frequency"):
        build_integrated_features(observations, documents, frequency="quarterly")

def test_precomputed_official_text_signals_integrate_without_raw_text() -> None:
    observations = pd.DataFrame(
        {
            "country": ["CAN"],
            "indicator": ["inflation"],
            "date": ["2026-01-01"],
            "value": [2.4],
        }
    )
    documents = pd.DataFrame(
        {
            "country": ["CAN", "CAN"],
            "published_at": ["2026-03-01", "2026-08-01"],
            "document_id": ["release-1", "release-2"],
            "inflation_pressure": [1, 0],
            "labour_weakness": [0, 1],
            "economic_slowdown": [0, 0],
        }
    )

    result = build_integrated_features(observations, documents, frequency="annual")
    row = result.iloc[0]

    assert row["source_coverage"] == "both"
    assert row["inflation"] == pytest.approx(2.4)
    assert row["inflation_pressure"] == pytest.approx(0.5)
    assert row["labour_weakness"] == pytest.approx(0.5)
    assert row["document_count"] == 2

