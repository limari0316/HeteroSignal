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
                "Inflation remains high.",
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
    assert alandia["inflation_pressure"] == pytest.approx(1.0)
    assert alandia["labour_weakness"] == pytest.approx(1.0)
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
