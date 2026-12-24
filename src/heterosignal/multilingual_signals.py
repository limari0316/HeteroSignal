"""Transparent multilingual rule-based economic text signals.

Language is supplied by source metadata; this module does not perform language
detection. Unsupported languages raise an explicit error instead of silently
applying the English lexicon.
"""

from __future__ import annotations

import pandas as pd

from heterosignal.text_signals import DEFAULT_LEXICON, extract_text_signals

DEFAULT_MULTILINGUAL_LEXICONS: dict[str, dict[str, dict[str, tuple[str, ...]]]] = {
    "en": DEFAULT_LEXICON,
    "fr": {
        "inflation_pressure": {
            "positive": ("hausse des prix", "pression inflationniste", "augmentation des prix", "pression sur les prix"),
            "negative": ("désinflation", "recul de l'inflation", "inflation en baisse", "stabilité des prix"),
        },
        "labour_weakness": {
            "positive": ("hausse du chômage", "pertes d'emplois", "licenciements", "marché du travail fragile", "hausse du chômage"),
            "negative": ("création d'emplois", "emploi en hausse", "baisse du chômage"),
        },
        "economic_slowdown": {
            "positive": ("ralentissement économique", "contraction économique", "baisse de la production", "faiblesse de la demande", "croissance ralentit"),
            "negative": ("reprise économique", "expansion de la production"),
        },
    },
    "es": {
        "inflation_pressure": {
            "positive": ("presión inflacionaria", "aumento de los precios", "presiones sobre los precios"),
            "negative": ("desinflación", "descenso de la inflación", "estabilidad de precios"),
        },
        "labour_weakness": {
            "positive": ("aumento del desempleo", "pérdida de empleo", "pérdida de puestos de trabajo", "despidos", "debilidad del mercado laboral"),
            "negative": ("creación de empleo", "descenso del desempleo", "aumento del empleo"),
        },
        "economic_slowdown": {
            "positive": ("desaceleración económica", "contracción económica", "caída de la producción", "debilidad de la demanda"),
            "negative": ("recuperación económica", "expansión de la producción"),
        },
    },
    "it": {
        "inflation_pressure": {
            "positive": ("pressioni inflazionistiche", "aumento dei prezzi", "pressioni sui prezzi"),
            "negative": ("disinflazione", "calo dell'inflazione", "stabilità dei prezzi"),
        },
        "labour_weakness": {
            "positive": ("aumento della disoccupazione", "perdita di posti di lavoro", "licenziamenti", "debolezza del mercato del lavoro"),
            "negative": ("creazione di posti di lavoro", "calo della disoccupazione", "crescita dell'occupazione"),
        },
        "economic_slowdown": {
            "positive": ("rallentamento economico", "contrazione economica", "calo della produzione", "debolezza della domanda"),
            "negative": ("ripresa economica", "espansione della produzione"),
        },
    },
    "de": {
        "inflation_pressure": {
            "positive": ("inflationsdruck", "anstieg der preise", "preisdruck"),
            "negative": ("disinflation", "rückgang der inflation", "preisstabilität"),
        },
        "labour_weakness": {
            "positive": ("anstieg der arbeitslosigkeit", "stellenabbau", "entlassungen", "schwäche am arbeitsmarkt"),
            "negative": ("beschäftigungswachstum", "rückgang der arbeitslosigkeit", "zunahme der beschäftigung"),
        },
        "economic_slowdown": {
            "positive": ("wirtschaftsabschwung", "wirtschaftliche kontraktion", "rückgang der produktion", "schwache nachfrage"),
            "negative": ("wirtschaftliche erholung", "anstieg der produktion"),
        },
    },
    "sv": {
        "inflation_pressure": {
            "positive": ("inflationstryck", "stigande priser", "ökande priser", "prisökningar"),
            "negative": ("lägre inflation", "fallande inflation", "prisstabilitet", "disinflation"),
        },
        "labour_weakness": {
            "positive": ("ökad arbetslöshet", "stigande arbetslöshet", "förlorade arbetstillfällen", "varsel", "svag arbetsmarknad"),
            "negative": ("ökad sysselsättning", "minskad arbetslöshet", "fler arbetstillfällen"),
        },
        "economic_slowdown": {
            "positive": ("ekonomisk avmattning", "ekonomisk nedgång", "minskad produktion", "svag efterfrågan"),
            "negative": ("ekonomisk återhämtning", "ökad produktion"),
        },
    },
}


def _normalise_language(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Every document must have an explicit language code")
    return value.strip().lower().replace("_", "-").split("-", maxsplit=1)[0]


def extract_multilingual_text_signals(
    documents: pd.DataFrame,
    *,
    text_column: str = "text",
    id_column: str = "document_id",
    language_column: str = "language",
    lexicons: dict[str, dict[str, dict[str, tuple[str, ...]]]] | None = None,
) -> pd.DataFrame:
    """Apply the matching language lexicon to each document."""
    required = {text_column, id_column, language_column}
    missing = required.difference(documents.columns)
    if missing:
        raise ValueError(f"Documents are missing columns: {sorted(missing)}")
    if documents[id_column].isna().any():
        raise ValueError("Document IDs cannot be missing")

    selected_lexicons = lexicons or DEFAULT_MULTILINGUAL_LEXICONS
    working = documents[[id_column, text_column, language_column]].copy()
    working["_language"] = working[language_column].map(_normalise_language)
    unsupported = sorted(set(working["_language"]) - set(selected_lexicons))
    if unsupported:
        raise ValueError(f"Unsupported language codes: {unsupported}")

    frames: list[pd.DataFrame] = []
    for language, group in working.groupby("_language", sort=False):
        signals = extract_text_signals(
            group[[id_column, text_column]],
            text_column=text_column,
            id_column=id_column,
            lexicon=selected_lexicons[language],
        )
        frames.append(signals)

    if not frames:
        return pd.DataFrame(
            columns=[
                id_column,
                "inflation_pressure",
                "labour_weakness",
                "economic_slowdown",
                "inflation_pressure_risk_matches",
                "inflation_pressure_resilience_matches",
                "labour_weakness_risk_matches",
                "labour_weakness_resilience_matches",
                "economic_slowdown_risk_matches",
                "economic_slowdown_resilience_matches",
                "matched_terms",
                "matched_terms_by_category",
                "positive_terms_by_category",
                "negative_terms_by_category",
                "signal_count",
                "positive_signal_count",
                "negative_signal_count",
            ]
        )

    combined = pd.concat(frames, ignore_index=True)
    order = {document_id: index for index, document_id in enumerate(working[id_column])}
    combined["_order"] = combined[id_column].map(order)
    return combined.sort_values("_order").drop(columns="_order").reset_index(drop=True)
