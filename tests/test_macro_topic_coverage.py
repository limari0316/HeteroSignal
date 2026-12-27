from __future__ import annotations

import pandas as pd
import pytest

from heterosignal.macro_topic_coverage import extract_macro_topic_coverage


def test_macro_topic_coverage_detects_topics_without_directional_classification() -> None:
    documents = pd.DataFrame([
        {"document_id": "en", "language": "en", "text": "The report covers inflation, unemployment, GDP, exports, investment and retail sales."},
        {"document_id": "fr", "language": "fr", "text": "Le rapport traite de l'inflation, de l'emploi, du PIB, des exportations et de l'investissement."},
        {"document_id": "es", "language": "es", "text": "El informe analiza inflación, empleo, PIB, exportaciones e inversión."},
        {"document_id": "it", "language": "it", "text": "Il rapporto analizza inflazione, occupazione, PIL, esportazioni e investimenti."},
        {"document_id": "de", "language": "de", "text": "Der Bericht behandelt Inflation, Beschäftigung, BIP, Exporte und Investitionen."},
        {"document_id": "sv", "language": "sv", "text": "Rapporten behandlar inflation, sysselsättning, BNP, export och investeringar."},
    ])

    result = extract_macro_topic_coverage(documents).set_index("document_id")

    assert result["has_macro_topic"].eq(1).all()
    assert result.loc["en", "topic_inflation_prices"] == 1
    assert result.loc["en", "topic_labour_employment"] == 1
    assert result.loc["en", "topic_output_activity"] == 1
    assert result.loc["en", "topic_trade_external"] == 1
    assert result.loc["en", "topic_investment_business"] == 1
    assert result.loc["en", "topic_household_demand"] == 1
    assert "macro_topic_count" in result.columns


def test_macro_topic_coverage_is_not_directional() -> None:
    documents = pd.DataFrame([{
        "document_id": "neutral",
        "language": "en",
        "text": "The publication discusses inflation, employment and economic growth.",
    }])

    result = extract_macro_topic_coverage(documents)

    assert result.loc[0, "has_macro_topic"] == 1
    assert result.loc[0, "macro_topic_count"] >= 3


def test_macro_topic_coverage_rejects_unsupported_language() -> None:
    documents = pd.DataFrame([{
        "document_id": "jp", "language": "ja", "text": "経済"
    }])

    with pytest.raises(ValueError, match="Unsupported language"):
        extract_macro_topic_coverage(documents)
