from __future__ import annotations

import pandas as pd
import pytest

from heterosignal.multilingual_signals import extract_multilingual_text_signals


def test_extract_multilingual_text_signals_uses_explicit_language_lexicons() -> None:
    documents = pd.DataFrame(
        [
            {"document_id": "it", "language": "it-IT", "text": "Il rallentamento economico continua."},
            {"document_id": "fr", "language": "fr-FR", "text": "La hausse des prix reste forte."},
            {"document_id": "es", "language": "es", "text": "Aumento del desempleo."},
            {"document_id": "de", "language": "de-DE", "text": "Der Inflationsdruck bleibt hoch."},
            {"document_id": "en", "language": "en-GB", "text": "Inflation and job losses increased."},
        ]
    )

    result = extract_multilingual_text_signals(documents)

    assert result["document_id"].tolist() == ["it", "fr", "es", "de", "en"]
    by_id = result.set_index("document_id")
    assert by_id.loc["it", "economic_slowdown"] == 1
    assert by_id.loc["fr", "inflation_pressure"] == 1
    assert by_id.loc["es", "labour_weakness"] == 1
    assert by_id.loc["de", "inflation_pressure"] == 1
    assert by_id.loc["en", "inflation_pressure"] == 1


def test_extract_multilingual_text_signals_rejects_unsupported_language() -> None:
    documents = pd.DataFrame(
        [{"document_id": "jp", "language": "ja", "text": "経済"}]
    )
    with pytest.raises(ValueError, match="Unsupported language"):
        extract_multilingual_text_signals(documents)


def test_extract_multilingual_text_signals_requires_language_metadata() -> None:
    documents = pd.DataFrame([{"document_id": "x", "text": "Inflation increased."}])
    with pytest.raises(ValueError, match="language"):
        extract_multilingual_text_signals(documents)
