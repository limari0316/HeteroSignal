"""Transparent baseline for extracting economic signals from short texts.

This module is an interpretable prototype, not a trained NLP model. It uses
small documented keyword dictionaries and should be evaluated before research
or operational use.
"""

from __future__ import annotations

import re
from collections.abc import Mapping

import pandas as pd

DEFAULT_LEXICON: dict[str, dict[str, tuple[str, ...]]] = {
    "inflation_pressure": {
        "positive": ("inflation", "price rise", "prices increased", "cost of living"),
        "negative": ("disinflation", "prices eased", "price decline"),
    },
    "labour_weakness": {
        "positive": ("unemployment", "job losses", "layoffs", "redundancies"),
        "negative": ("employment growth", "hiring increased", "job creation"),
    },
    "economic_slowdown": {
        "positive": ("recession", "contraction", "output fell", "economic slowdown"),
        "negative": ("economic growth", "output expanded", "recovery"),
    },
}


def _normalise_text(value: object) -> str:
    if not isinstance(value, str):
        raise TypeError("text values must be strings")
    return re.sub(r"\s+", " ", value.casefold()).strip()


def _contains_phrase(text: str, phrase: str) -> bool:
    """Match a phrase as a whole token sequence, not inside another word."""
    tokens = re.escape(phrase).replace(r"\ ", r"\s+")
    return re.search(rf"(?<!\w){tokens}(?!\w)", text) is not None


def extract_text_signals(
    texts: pd.DataFrame,
    *,
    text_column: str = "text",
    id_column: str = "document_id",
    lexicon: Mapping[str, Mapping[str, tuple[str, ...]]] | None = None,
) -> pd.DataFrame:
    """Extract auditable keyword signals from a table of text documents.

    Each category receives +1 for each positive phrase found and -1 for each
    negative phrase found. A phrase is counted at most once per document.
    The original document is not modified and no sentiment model is implied.
    """
    if not isinstance(texts, pd.DataFrame):
        raise TypeError("texts must be a pandas DataFrame")
    if text_column not in texts.columns:
        raise ValueError(f"Missing text column: {text_column}")
    if id_column not in texts.columns:
        raise ValueError(f"Missing document ID column: {id_column}")

    rules = lexicon if lexicon is not None else DEFAULT_LEXICON
    rows: list[dict[str, object]] = []

    for _, record in texts.iterrows():
        normalised = _normalise_text(record[text_column])
        output: dict[str, object] = {
            "document_id": record[id_column],
            "matched_terms": [],
        }
        matched_terms: list[str] = []

        for category, polarities in rules.items():
            score = 0
            for polarity, weight in (("positive", 1), ("negative", -1)):
                for phrase in polarities.get(polarity, ()):
                    phrase_normalised = _normalise_text(phrase)
                    if phrase_normalised and _contains_phrase(normalised, phrase_normalised):
                        score += weight
                        matched_terms.append(phrase)
            output[category] = score

        output["matched_terms"] = matched_terms
        output["signal_count"] = len(matched_terms)
        rows.append(output)

    return pd.DataFrame(rows)
