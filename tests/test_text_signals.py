"""Tests for the rule-based text signal prototype."""

import pandas as pd
import pytest

from heterosignal.text_signals import extract_text_signals


def test_extract_text_signals_detects_documented_phrases() -> None:
    documents = pd.DataFrame(
        {
            "document_id": ["doc-1", "doc-2"],
            "text": [
                "Inflationary pressures and job losses increased.",
                "Disinflation accompanied resilient growth.",
            ],
        }
    )

    result = extract_text_signals(documents).set_index("document_id")

    assert result.loc["doc-1", "inflation_pressure"] == 1
    assert result.loc["doc-1", "labour_weakness"] == 1
    assert result.loc["doc-2", "inflation_pressure"] == -1
    assert result.loc["doc-2", "economic_slowdown"] == -1
    assert result.loc["doc-1", "matched_terms_by_category"]["inflation_pressure"] == ["inflationary pressures"]
    assert result.loc["doc-1", "matched_terms_by_category"]["labour_weakness"] == ["job losses"]


def test_extract_text_signals_is_case_insensitive() -> None:
    documents = pd.DataFrame(
        {"document_id": ["doc-1"], "text": ["ECONOMIC SLOWDOWN"]}
    )

    result = extract_text_signals(documents)

    assert result.loc[0, "economic_slowdown"] == 1


def test_extract_text_signals_requires_document_columns() -> None:
    with pytest.raises(ValueError, match="Missing text column"):
        extract_text_signals(pd.DataFrame({"document_id": ["doc-1"]}))


def test_extract_text_signals_rejects_non_string_text() -> None:
    documents = pd.DataFrame({"document_id": ["doc-1"], "text": [123]})

    with pytest.raises(TypeError, match="must be strings"):
        extract_text_signals(documents)

def test_specific_phrases_override_nested_generic_terms() -> None:
    documents = pd.DataFrame(
        {
            "document_id": ["pressure", "easing"],
            "text": [
                "Inflation remains elevated. Labour market conditions have softened, and economic activity has slowed.",
                "Inflation has eased. The unemployment rate declined as economic growth accelerated.",
            ],
        }
    )

    result = extract_text_signals(documents).set_index("document_id")

    assert result.loc["pressure", "inflation_pressure"] == 1
    assert result.loc["pressure", "labour_weakness"] == 1
    assert result.loc["pressure", "economic_slowdown"] == 1
    assert result.loc["pressure", "matched_terms_by_category"]["inflation_pressure"] == [
        "inflation remains elevated"
    ]
    assert result.loc["easing", "inflation_pressure"] == -1
    assert result.loc["easing", "labour_weakness"] == -1
    assert result.loc["easing", "economic_slowdown"] == -1


def test_neutral_macro_topic_mentions_do_not_create_risk_signals() -> None:
    documents = pd.DataFrame({
        "document_id": ["neutral"],
        "text": ["The report discusses inflation, unemployment, economic growth, consumer prices, inflation expectations, employment growth and price stability."],
    })
    result = extract_text_signals(documents).iloc[0]
    assert result["inflation_pressure"] == 0
    assert result["labour_weakness"] == 0
    assert result["economic_slowdown"] == 0
    assert result["signal_count"] == 0


def test_neutral_consumer_price_topic_does_not_create_inflation_risk() -> None:
    documents = pd.DataFrame({
        "document_id": ["neutral", "rising", "falling"],
        "text": [
            "The report discusses consumer prices and inflation expectations.",
            "Consumer prices rose during the month.",
            "Consumer prices declined during the month.",
        ],
    })

    result = extract_text_signals(documents).set_index("document_id")

    assert result.loc["neutral", "inflation_pressure"] == 0
    assert result.loc["neutral", "signal_count"] == 0
    assert result.loc["rising", "inflation_pressure"] == 1
    assert result.loc["falling", "inflation_pressure"] == -1


def test_generic_monetary_policy_contraction_is_not_economic_slowdown() -> None:
    documents = pd.DataFrame({
        "document_id": ["neutral-policy", "economic"],
        "text": [
            "The central bank discussed contractionary monetary policy.",
            "The economy entered an economic contraction.",
        ],
    })

    result = extract_text_signals(documents).set_index("document_id")

    assert result.loc["neutral-policy", "economic_slowdown"] == 0
    assert result.loc["economic", "economic_slowdown"] == 1


def test_text_signals_preserve_both_directions_when_net_score_cancels() -> None:
    documents = pd.DataFrame({
        "document_id": ["mixed"],
        "text": ["Employment fell, but the unemployment rate declined."],
    })

    result = extract_text_signals(documents).iloc[0]

    assert result["labour_weakness"] == 0
    assert result["labour_weakness_risk_matches"] == 1
    assert result["labour_weakness_resilience_matches"] == 1
    assert result["positive_terms_by_category"]["labour_weakness"] == ["employment fell"]
    assert result["negative_terms_by_category"]["labour_weakness"] == ["unemployment rate declined"]
    assert result["risk_terms_by_category"]["labour_weakness"] == ["employment fell"]
    assert result["resilience_terms_by_category"]["labour_weakness"] == ["unemployment rate declined"]
