"""Tests for the rule-based text signal prototype."""

import pandas as pd
import pytest

from heterosignal.text_signals import extract_text_signals


def test_extract_text_signals_detects_documented_phrases() -> None:
    documents = pd.DataFrame(
        {
            "document_id": ["doc-1", "doc-2"],
            "text": [
                "Inflation and job losses increased.",
                "Disinflation accompanied economic growth.",
            ],
        }
    )

    result = extract_text_signals(documents).set_index("document_id")

    assert result.loc["doc-1", "inflation_pressure"] == 1
    assert result.loc["doc-1", "labour_weakness"] == 1
    assert result.loc["doc-2", "inflation_pressure"] == -1
    assert result.loc["doc-2", "economic_slowdown"] == -1
    assert result.loc["doc-1", "matched_terms_by_category"]["inflation_pressure"] == ["inflation"]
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
