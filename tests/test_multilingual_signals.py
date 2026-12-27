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
            {"document_id": "en", "language": "en-GB", "text": "Inflationary pressure and job losses increased."},
            {"document_id": "sv", "language": "sv-SE", "text": "Stigande priser och ökad arbetslöshet."},
        ]
    )

    result = extract_multilingual_text_signals(documents)

    assert result["document_id"].tolist() == ["it", "fr", "es", "de", "en", "sv"]
    by_id = result.set_index("document_id")
    assert by_id.loc["it", "economic_slowdown"] == 1
    assert by_id.loc["fr", "inflation_pressure"] == 1
    assert by_id.loc["es", "labour_weakness"] == 1
    assert by_id.loc["de", "inflation_pressure"] == 1
    assert by_id.loc["en", "inflation_pressure"] == 1
    assert by_id.loc["sv", "inflation_pressure"] == 1
    assert by_id.loc["sv", "labour_weakness"] == 1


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


def test_neutral_macro_mentions_do_not_trigger_multilingual_risk_flags() -> None:
    documents = pd.DataFrame([
        {"document_id": "fr-neutral", "language": "fr", "text": "Le rapport traite de l’inflation, du chômage et de la croissance économique."},
        {"document_id": "es-neutral", "language": "es", "text": "El informe trata sobre inflación, desempleo y crecimiento económico."},
        {"document_id": "it-neutral", "language": "it", "text": "Il rapporto tratta inflazione, disoccupazione e crescita economica."},
        {"document_id": "de-neutral", "language": "de", "text": "Der Bericht behandelt Inflation, Arbeitslosigkeit und Wirtschaftswachstum."},
        {"document_id": "sv-neutral", "language": "sv", "text": "Rapporten behandlar inflation, arbetslöshet och ekonomisk tillväxt."},
    ])
    result = extract_multilingual_text_signals(documents)
    signal_columns = ["inflation_pressure", "labour_weakness", "economic_slowdown"]
    assert (result[signal_columns] == 0).all().all()


def test_multilingual_matching_normalizes_accents_and_punctuation() -> None:
    documents = pd.DataFrame([
        {"document_id": "fr-accent", "language": "fr", "text": "Le recul de l’inflation est confirmé."},
        {"document_id": "fr-decomposed", "language": "fr", "text": "La de\u0301sinflation se poursuit."},
        {"document_id": "en-hyphen", "language": "en", "text": "Labour-market conditions have softened."},
    ])

    result = extract_multilingual_text_signals(documents).set_index("document_id")

    assert result.loc["fr-accent", "inflation_pressure"] == -1
    assert result.loc["fr-decomposed", "inflation_pressure"] == -1
    assert result.loc["en-hyphen", "labour_weakness"] == 1


def test_expanded_macro_lexicon_covers_official_release_phrasing_in_all_feed_languages() -> None:
    documents = pd.DataFrame([
        {"document_id": "en", "language": "en", "text": "Core inflation remained elevated and industrial output declined."},
        {"document_id": "fr", "language": "fr", "text": "La hausse des prix de l'énergie et la baisse de la production industrielle."},
        {"document_id": "es", "language": "es", "text": "Aumento de los precios de la energía y caída de la producción industrial."},
        {"document_id": "de", "language": "de", "text": "Steigende Energiepreise und Rückgang der Industrieproduktion."},
        {"document_id": "sv", "language": "sv", "text": "Stigande energipriser och industriproduktionen minskade."},
    ])

    result = extract_multilingual_text_signals(documents).set_index("document_id")

    assert result.loc["en", "inflation_pressure"] == 1
    assert result.loc["en", "economic_slowdown"] == 1
    assert result.loc["fr", "inflation_pressure"] == 1
    assert result.loc["fr", "economic_slowdown"] == 1
    assert result.loc["es", "inflation_pressure"] == 1
    assert result.loc["es", "economic_slowdown"] == 1
    assert result.loc["de", "inflation_pressure"] == 1
    assert result.loc["de", "economic_slowdown"] == 1
    assert result.loc["sv", "inflation_pressure"] == 1
    assert result.loc["sv", "economic_slowdown"] == 1


def test_expanded_lexicon_does_not_flag_neutral_macro_topic_mentions() -> None:
    documents = pd.DataFrame([
        {"document_id": "en", "language": "en", "text": "The release reports inflation, energy prices, employment, industrial production and GDP."},
        {"document_id": "fr", "language": "fr", "text": "La publication présente l'inflation, les prix de l'énergie, l'emploi et la production industrielle."},
        {"document_id": "es", "language": "es", "text": "La publicación presenta inflación, precios de la energía, empleo y producción industrial."},
        {"document_id": "de", "language": "de", "text": "Der Bericht behandelt Inflation, Energiepreise, Beschäftigung und Industrieproduktion."},
        {"document_id": "sv", "language": "sv", "text": "Rapporten behandlar inflation, energipriser, sysselsättning och industriproduktion."},
    ])

    result = extract_multilingual_text_signals(documents)
    signal_columns = ["inflation_pressure", "labour_weakness", "economic_slowdown"]
    assert (result[signal_columns] == 0).all().all()


def test_ambiguous_generic_phrases_do_not_create_directional_signals() -> None:
    documents = pd.DataFrame([
        {"document_id": "generic-prices", "language": "en", "text": "The report discusses higher prices and a price decline in international merchandise trade."},
        {"document_id": "generic-growth", "language": "en", "text": "Corporate lending growth accelerated and GDP declined in a narrow environmental account."},
        {"document_id": "spanish-topic", "language": "es", "text": "Contabilidad nacional trimestral: crecimiento del PIB."},
    ])

    result = extract_multilingual_text_signals(documents).set_index("document_id")
    signal_columns = ["inflation_pressure", "labour_weakness", "economic_slowdown"]
    assert (result.loc["generic-prices", signal_columns] == 0).all()
    assert (result.loc["generic-growth", signal_columns] == 0).all()
    assert result.loc["spanish-topic", "economic_slowdown"] == 0


def test_specific_price_and_output_direction_phrases_remain_detectable() -> None:
    documents = pd.DataFrame([
        {"document_id": "consumer-price", "language": "en", "text": "Consumer prices rose and real GDP declined."},
        {"document_id": "producer-price", "language": "de", "text": "Steigende Erzeugerpreise und Rückgang der Industrieproduktion."},
    ])

    result = extract_multilingual_text_signals(documents).set_index("document_id")
    assert result.loc["consumer-price", "inflation_pressure"] == 1
    assert result.loc["consumer-price", "economic_slowdown"] == 1
    assert result.loc["producer-price", "inflation_pressure"] == 1
    assert result.loc["producer-price", "economic_slowdown"] == 1
