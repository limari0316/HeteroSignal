"""Tests for readable directional evidence formatting."""

from heterosignal.evidence import format_directional_phrases


LABELS = {
    "inflation_pressure": "Inflation pressure",
    "labour_weakness": "Labour weakness",
}


def test_formats_risk_direction_phrases_by_category() -> None:
    value = "{'inflation_pressure': ['inflation remains elevated'], 'labour_weakness': ['employment declined']}"
    assert format_directional_phrases(value, LABELS) == (
        "Inflation pressure: inflation remains elevated | "
        "Labour weakness: employment declined"
    )


def test_empty_or_invalid_evidence_returns_empty_string() -> None:
    assert format_directional_phrases("not a mapping", LABELS) == ""
    assert format_directional_phrases("{}", LABELS) == ""
    assert format_directional_phrases(None, LABELS) == ""


def test_rejects_non_literal_expressions() -> None:
    assert format_directional_phrases("__import__('os').system('echo unsafe')", LABELS) == ""
