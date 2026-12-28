"""Transparent baseline for extracting economic signals from short texts.

This module is an interpretable prototype, not a trained NLP model. It uses
small documented keyword dictionaries and should be evaluated before research
or operational use.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Mapping

import pandas as pd

DEFAULT_LEXICON: dict[str, dict[str, tuple[str, ...]]] = {
    "inflation_pressure": {
        "positive": (
            "price pressures",
            "inflationary pressure",
            "inflation expectations rose",
            "inflation expectations increased",
            "inflation expectations remain elevated",
            "consumer prices rose",
            "consumer prices increased",
            "consumer prices accelerated",
            "consumer prices remain elevated",
            "cost of living pressures",
            "cost of living increased",
            "inflation remains elevated",
            "inflation remains above target",
            "inflationary pressures",
            "price pressures remain elevated",
            "upside risks to inflation",
            "inflation accelerated",
            "inflation picked up",
            "prices continue to rise",
        ),
        "negative": (
            "disinflation",
            "inflation eased",
            "inflation declined",
            "inflation fell",
            "lower inflation",
            "inflation is moderating",
            "inflation has eased",
            "inflation expectations declined",
            "consumer prices fell",
            "consumer prices declined",
            "consumer prices eased",
            "cost of living pressures eased",
            "inflation returned to target",
            "inflation is expected to return to target",
            "inflation pressures have eased",
            "price pressures have moderated",
        ),
    },
    "labour_weakness": {
        "positive": (
            "job losses",
            "layoffs",
            "redundancies",
            "rising unemployment",
            "labour market weakness",
            "labor market weakness",
            "employment fell",
            "employment declined",
            "job cuts",
            "labour market has weakened",
            "labor market has weakened",
            "labour market conditions have softened",
            "labor market conditions have softened",
            "labour market has softened",
            "labor market has softened",
            "labour market is cooling",
            "labor market is cooling",
            "unemployment rate rose",
            "unemployment rate increased",
            "employment growth slowed",
            "slower employment growth",
            "labour demand weakened",
            "labor demand weakened",
            "job vacancies declined",
        ),
        "negative": (
            "hiring increased",
            "job creation increased",
            "job creation remained strong",
            "strong job creation",
            "unemployment fell",
            "employment increased",
            "job gains",
            "strong labour market",
            "strong labor market",
            "labour market remains resilient",
            "labor market remains resilient",
            "unemployment rate declined",
            "unemployment rate fell",
            "employment growth remained strong",
            "labour demand remains robust",
            "labor demand remains robust",
            "employment growth accelerated",
        ),
    },
    "economic_slowdown": {
        "positive": (
            "recession",
            "economic contraction",
            "economic activity contracted",
            "output fell",
            "economic slowdown",
            "slowing growth",
            "growth slowed",
            "weak demand",
            "economic activity declined",
            "economic activity weakened",
            "industrial production fell",
            "downside risks to growth",
            "economic activity has slowed",
            "economic activity slowed",
            "economic growth slowed",
            "downside risks to growth",
            "weakening demand",
            "demand weakened",
            "output contracted",
            "gdp contracted",
            "economic outlook weakened",
            "slower pace of growth",
        ),
        "negative": (
            "output expanded",
            "economic recovery",
            "strong demand",
            "economic activity expanded",
            "economic activity strengthened",
            "resilient growth",
            "economic growth accelerated",
            "economic activity strengthened",
            "growth remained resilient",
            "demand strengthened",
            "upside risks to growth",
            "economic outlook improved",
        ),
    },
}


def _normalise_text(value: object) -> str:
    if not isinstance(value, str):
        raise TypeError("text values must be strings")
    normalised = unicodedata.normalize("NFKC", value).casefold()
    normalised = normalised.replace("’", "'").replace("‘", "'")
    normalised = normalised.replace("–", " ").replace("—", " ").replace("-", " ")
    normalised = unicodedata.normalize("NFKD", normalised)
    normalised = "".join(
        character for character in normalised
        if not unicodedata.combining(character)
    )
    return re.sub(r"\s+", " ", normalised).strip()


def _contains_phrase(text: str, phrase: str) -> bool:
    """Match a phrase as a whole token sequence, not inside another word."""
    tokens = re.escape(phrase).replace(r"\ ", r"\s+")
    return re.search(rf"(?<!\w){tokens}(?!\w)", text) is not None



_CONTEXT_CUE_PATTERNS: dict[str, tuple[str, ...]] = {
    "negation": (
        r"\b(?:not|no|never|without|did not|does not|has not|have not|had not|failed to)\b",
        r"\b(?:ne.*pas|ne.*plus|sans|nunca|sin|non|mai|senza|nicht|kein|ohne|inte)\b",
    ),
    "conditional_or_forecast": (
        r"\b(?:would|could|might|may|if|scenario|forecast|forecasts|projected|potential|potentially|could lead|is likely to|is set to|aims to|designed to)\b",
        r"\bexpected\s+to\b",
        r"\b(?:podria|podrian|previsto|prevista|potrebbe|potrebbero|pourrait|konnte|konnten|sollte|prognose|skulle)\b",
    ),
    "historical_or_prior_period": (
        r"\b(?:historical|historically|previously|prior to|in the past|last year|years ago|earlier period|previous period|former|historique|auparavant|anteriormente|precedentemente|historisch|tidigare)\b",
    ),
    "limited_population_or_sector": (
        r"\b(?:regional|region|province|provincial|municipality|municipal|industry|industries|sector|sectors|among|youth|young people|aged \d+|age group|selected|part time|temporary positions|full time|small businesses|households|in some regions)\b",
        r"\b(?:secteur|secteurs|jeunes|sector|provincia|regioni|settore|regionen|branchen|ungdomar)\b",
    ),
    "methodological_or_framework": (
        r"\b(?:methodology|methodological|the model|model based|model-based|neural network|forecasting model|research objective|analytical framework|framework aims|simulation|econometric model|forecasting objective)\b",
        r"\b(?:metodolog|modelo econometrico|modello econometrico|modele econometrique|methodik|modellbasiert)\b",
    ),
}


_DOCUMENT_CONTEXT_CUE_PATTERNS: dict[str, tuple[str, ...]] = {
    "conditional_or_forecast": (
        r"\b(?:forecast|forecasts|forecasting|projection|projections|outlook)\b",
        r"\b(?:prevision|previsioni|previsione|prognose|prognosen|proyeccion|proyecciones)\b",
    ),
    "limited_population_or_sector": (
        r"\b(?:small businesses|small business|small firms|regional|provincial|selected sectors|selected industries|specific industries|households)\b",
        r"\b(?:petites entreprises|pequenas empresas|piccole imprese|kleine unternehmen|småföretag)\b",
    ),
    "methodological_or_framework": (
        r"\b(?:research|methodology|methodological|framework|model|modelling|modeling|neural network|simulation|econometric|forecasting model)\b",
        r"\b(?:recherche|metodologia|metodología|ricerca|forschung|modell)\b",
    ),
}


def _document_context_flags(value: object) -> list[str]:
    """Identify document-level scope or research cues from metadata only."""
    if not isinstance(value, str) or not value.strip():
        return []
    context = _normalise_text(value)
    return [
        flag
        for flag, patterns in _DOCUMENT_CONTEXT_CUE_PATTERNS.items()
        if any(re.search(pattern, context) for pattern in patterns)
    ]


def _context_flags(text: str, phrase: str) -> list[str]:
    """Flag nearby context for each phrase occurrence without changing scores.

    Cues are evaluated within the sentence containing an occurrence. Calendar
    years alone are not historical evidence: a year may describe a current
    observation or a future forecast. Inspecting each occurrence preserves
    mixed contexts when a phrase appears in more than one sentence.
    """
    matches = list(re.finditer(rf"(?<!\w){re.escape(phrase)}(?!\w)", text))
    if not matches:
        return []

    contexts: list[str] = []
    for match in matches:
        sentence_start = max(
            (text.rfind(mark, 0, match.start()) for mark in ".!?"),
            default=-1,
        ) + 1
        sentence_ends = [
            position for mark in ".!?"
            if (position := text.find(mark, match.end())) >= 0
        ]
        sentence_end = min(sentence_ends) + 1 if sentence_ends else len(text)
        contexts.append(text[sentence_start:sentence_end])

    return [
        flag for flag, patterns in _CONTEXT_CUE_PATTERNS.items()
        if any(
            re.search(pattern, context)
            for context in contexts
            for pattern in patterns
        )
    ]

def extract_text_signals(
    texts: pd.DataFrame,
    *,
    text_column: str = "text",
    id_column: str = "document_id",
    lexicon: Mapping[str, Mapping[str, tuple[str, ...]]] | None = None,
    context_column: str | None = None,
) -> pd.DataFrame:
    """Extract auditable keyword signals from a table of text documents.

    Each category retains its net score and separate counts/phrase lists for
    positive risk-direction and negative resilience-direction evidence. Mixed
    evidence is therefore not lost when the net score is zero. When a matched
    phrase contains a shorter matched phrase from the same category, only the
    longer phrase is counted. The original document is not modified and no
    sentiment model is implied.
    """
    if not isinstance(texts, pd.DataFrame):
        raise TypeError("texts must be a pandas DataFrame")
    if text_column not in texts.columns:
        raise ValueError(f"Missing text column: {text_column}")
    if id_column not in texts.columns:
        raise ValueError(f"Missing document ID column: {id_column}")
    if context_column is not None and context_column not in texts.columns:
        raise ValueError(f"Missing context column: {context_column}")

    rules = lexicon if lexicon is not None else DEFAULT_LEXICON
    rows: list[dict[str, object]] = []

    for _, record in texts.iterrows():
        normalised = _normalise_text(record[text_column])
        document_context_flags = (
            _document_context_flags(record[context_column])
            if context_column is not None
            else []
        )
        output: dict[str, object] = {
            "document_id": record[id_column],
            "document_context_flags": document_context_flags,
            "matched_terms": [],
            "matched_terms_by_category": {},
            "positive_terms_by_category": {},
            "negative_terms_by_category": {},
            "risk_terms_by_category": {},
            "resilience_terms_by_category": {},
            "context_flags_by_category": {},
        }
        matched_terms: list[str] = []
        matched_terms_by_category: dict[str, list[str]] = {}
        positive_terms_by_category: dict[str, list[str]] = {}
        negative_terms_by_category: dict[str, list[str]] = {}
        context_flags_by_category: dict[str, list[str]] = {}

        for category, polarities in rules.items():
            score = 0
            category_terms: list[str] = []
            positive_category_terms: list[str] = []
            negative_category_terms: list[str] = []
            category_context_flags: list[str] = []
            candidates: list[tuple[str, int, str]] = []
            for polarity, weight in (("positive", 1), ("negative", -1)):
                for phrase in polarities.get(polarity, ()):
                    phrase_normalised = _normalise_text(phrase)
                    if phrase_normalised and _contains_phrase(normalised, phrase_normalised):
                        candidates.append((phrase, weight, phrase_normalised))
            for phrase, weight, phrase_normalised in candidates:
                nested_in_longer_match = any(
                    len(other_normalised) > len(phrase_normalised)
                    and _contains_phrase(other_normalised, phrase_normalised)
                    for _, _, other_normalised in candidates
                )
                if nested_in_longer_match:
                    continue
                score += weight
                matched_terms.append(phrase)
                category_terms.append(phrase)
                if weight > 0:
                    positive_category_terms.append(phrase)
                else:
                    negative_category_terms.append(phrase)
                flags = _context_flags(normalised, phrase_normalised)
                if flags:
                    category_context_flags.append(f"{phrase} [{', '.join(flags)}]")
            output[category] = score
            output[f"{category}_risk_matches"] = len(positive_category_terms)
            output[f"{category}_resilience_matches"] = len(negative_category_terms)
            matched_terms_by_category[category] = category_terms
            positive_terms_by_category[category] = positive_category_terms
            negative_terms_by_category[category] = negative_category_terms
            context_flags_by_category[category] = category_context_flags

        output["matched_terms"] = matched_terms
        output["matched_terms_by_category"] = matched_terms_by_category
        output["positive_terms_by_category"] = positive_terms_by_category
        output["negative_terms_by_category"] = negative_terms_by_category
        # Explicit semantic aliases avoid making consumers infer direction from polarity names.
        output["risk_terms_by_category"] = positive_terms_by_category
        output["resilience_terms_by_category"] = negative_terms_by_category
        output["context_flags_by_category"] = context_flags_by_category
        output["context_flag_count"] = (
            sum(len(flags) for flags in context_flags_by_category.values())
            + len(document_context_flags)
        )
        output["context_review_required"] = output["context_flag_count"] > 0
        output["signal_count"] = len(matched_terms)
        output["positive_signal_count"] = sum(len(terms) for terms in positive_terms_by_category.values())
        output["negative_signal_count"] = sum(len(terms) for terms in negative_terms_by_category.values())
        rows.append(output)

    return pd.DataFrame(rows)
