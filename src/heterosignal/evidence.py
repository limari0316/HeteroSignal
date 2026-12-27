"""Formatting helpers for human review of directional phrase evidence."""

from __future__ import annotations

import ast
from collections.abc import Mapping


def format_directional_phrases(
    value: object,
    category_labels: Mapping[str, str],
) -> str:
    """Flatten a persisted category-to-phrases mapping into readable evidence.

    CSV files store these mappings as Python-literal strings. Parsing is
    deliberately limited to literal data; arbitrary expressions are rejected.
    """
    parsed = value
    if isinstance(value, str):
        try:
            parsed = ast.literal_eval(value)
        except (SyntaxError, ValueError):
            return ""
    if not isinstance(parsed, dict):
        return ""

    sections: list[str] = []
    for category, phrases in parsed.items():
        if not isinstance(phrases, (list, tuple)):
            continue
        valid_phrases = [str(phrase).strip() for phrase in phrases if str(phrase).strip()]
        if valid_phrases:
            label = category_labels.get(str(category), str(category).replace("_", " ").title())
            sections.append(f"{label}: {', '.join(valid_phrases)}")
    return " | ".join(sections)
