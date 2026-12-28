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


def test_context_cues_are_flagged_without_silently_changing_signal_scores() -> None:
    documents = pd.DataFrame({
        "document_id": ["scoped_forecast", "negated", "plain"],
        "text": [
            "The model forecasts inflationary pressures in 2028 among youth in selected provinces.",
            "The report did not say consumer prices rose during the month.",
            "Consumer prices rose during the month.",
        ],
    })
    result = extract_text_signals(documents).set_index("document_id")

    assert result.loc["scoped_forecast", "inflation_pressure"] == 1
    flags = result.loc["scoped_forecast", "context_flags_by_category"]["inflation_pressure"][0]
    assert "conditional_or_forecast" in flags
    assert "historical_or_prior_period" not in flags
    assert "limited_population_or_sector" in flags
    assert "methodological_or_framework" in flags
    assert bool(result.loc["scoped_forecast", "context_review_required"])

    assert result.loc["negated", "inflation_pressure"] == 1
    assert "negation" in result.loc["negated", "context_flags_by_category"]["inflation_pressure"][0]
    assert not bool(result.loc["plain", "context_review_required"])



def test_context_flags_do_not_leak_across_sentences_or_treat_years_as_history() -> None:
    documents = pd.DataFrame({
        "document_id": ["separate_sentences", "future_year", "explicit_history"],
        "text": [
            "Inflationary pressures remain elevated. Earlier, the report said prices did not rise.",
            "The model forecasts inflationary pressures in 2028.",
            "Inflationary pressures were elevated in the previous period.",
        ],
    })
    result = extract_text_signals(documents).set_index("document_id")

    separate_flags = result.loc[
        "separate_sentences", "context_flags_by_category"
    ]["inflation_pressure"]
    assert separate_flags == []

    future_flags = result.loc[
        "future_year", "context_flags_by_category"
    ]["inflation_pressure"][0]
    assert "conditional_or_forecast" in future_flags
    assert "historical_or_prior_period" not in future_flags

    history_flags = result.loc[
        "explicit_history", "context_flags_by_category"
    ]["inflation_pressure"][0]
    assert "historical_or_prior_period" in history_flags


def test_context_flags_union_distinct_occurrence_contexts() -> None:
    documents = pd.DataFrame({
        "document_id": ["two_occurrences"],
        "text": [
            "Inflationary pressures remain elevated. "
            "The report says inflationary pressures were absent in the previous period."
        ],
    })
    result = extract_text_signals(documents).iloc[0]
    flags = result["context_flags_by_category"]["inflation_pressure"][0]

    assert "historical_or_prior_period" in flags


def test_document_title_context_is_flagged_without_title_signal_leakage() -> None:
    documents = pd.DataFrame({
        "document_id": ["small-business", "research"],
        "title": [
            "Recent Developments in Small Business Economic Conditions",
            "A Neural Network Model for Forecasting Inflation",
        ],
        "text": [
            "Weak demand and business confidence deteriorated.",
            "Inflationary pressures remain elevated.",
        ],
        "language": ["en", "en"],
    })

    from heterosignal.multilingual_signals import extract_multilingual_text_signals

    result = extract_multilingual_text_signals(documents).set_index("document_id")

    small_business = result.loc["small-business"]
    assert small_business["economic_slowdown"] == 2
    assert "limited_population_or_sector" in small_business["document_context_flags"]
    assert "weak demand" in small_business["matched_terms_by_category"]["economic_slowdown"]

    research = result.loc["research"]
    assert research["inflation_pressure"] == 1
    assert "methodological_or_framework" in research["document_context_flags"]
    assert "conditional_or_forecast" in research["document_context_flags"]
    assert "forecasting" not in research["matched_terms"]
    assert research["context_review_required"]


def test_document_title_context_is_optional_for_direct_extractor() -> None:
    documents = pd.DataFrame({
        "document_id": ["plain"],
        "text": ["Inflationary pressures remain elevated."],
    })
    result = extract_text_signals(documents).iloc[0]
    assert result["document_context_flags"] == []
    assert not bool(result["context_review_required"])

def test_as_expected_observation_is_not_misclassified_as_a_forecast() -> None:
    documents = pd.DataFrame({
        "document_id": ["observed", "prospective"],
        "text": [
            "As expected, economic activity strengthened in the second quarter.",
            "Inflationary pressures are expected to rise in the next quarter.",
        ],
    })
    result = extract_text_signals(documents).set_index("document_id")

    observed_flags = result.loc[
        "observed", "context_flags_by_category"
    ]["economic_slowdown"]
    prospective_flags = result.loc[
        "prospective", "context_flags_by_category"
    ]["inflation_pressure"]

    assert observed_flags == []
    assert prospective_flags
    assert "conditional_or_forecast" in prospective_flags[0]



def test_generic_job_creation_does_not_imply_observed_labour_resilience() -> None:
    documents = pd.DataFrame({
        "document_id": ["framework", "observed"],
        "text": [
            "The policy framework aims to support job creation over the medium term.",
            "Job creation remained strong during the quarter.",
        ],
    })
    result = extract_text_signals(documents).set_index("document_id")

    assert result.loc["framework", "labour_weakness"] == 0
    assert result.loc["framework", "signal_count"] == 0
    assert result.loc["observed", "labour_weakness"] == -1
    assert result.loc["observed", "resilience_terms_by_category"]["labour_weakness"] == [
        "job creation remained strong"
    ]
