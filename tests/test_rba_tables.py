from datetime import datetime

import pytest

from heterosignal.rba_tables import normalize_rba_rows


def test_normalizes_rba_workbook_rows_and_skips_empty_future_periods():
    rows = [
        ("G4", None, None),
        ("Title", "CPI index", "Unemployment rate"),
        ("Description", "All groups CPI", "Unemployed as percentage of labour force"),
        ("Frequency", "Monthly", "Monthly"),
        ("Type", "Original", "Seasonally adjusted"),
        ("Units", "Index points", "Per cent"),
        (None, None, None),
        (None, None, None),
        ("Source", "ABS", "ABS"),
        ("Publication date", "26-Nov-2026", "18-Dec-2026"),
        ("Series ID", "GCPIAGM", "GLFSURSA"),
        (datetime(2026, 10, 31), 104.2, 4.1),
        (datetime(2026, 11, 30), None, 4.2),
        (datetime(2026, 12, 31), None, None),
    ]
    result = normalize_rba_rows(
        rows,
        table_code="TEST",
        source_url="https://example.test/table.xlsx",
        selected_series={
            "GCPIAGM": "cpi_index",
            "GLFSURSA": "unemployment_rate_sa",
        },
    )
    assert len(result) == 3
    assert result.iloc[0]["date"] == datetime(2026, 10, 1)
    assert result.iloc[0]["value"] == pytest.approx(104.2)
    assert result.iloc[-1]["indicator"] == "unemployment_rate_sa"
    assert result.iloc[-1]["value"] == pytest.approx(4.2)


def test_fails_when_requested_series_is_not_present():
    rows = [("x",), ("Title",), ("Description",), ("Frequency",), ("Type",),
            ("Units",), (None,), (None,), ("Source",), ("Publication date",),
            ("Series ID", "OTHER")]
    with pytest.raises(ValueError, match="not found"):
        normalize_rba_rows(
            rows, table_code="TEST", source_url="https://example.test",
            selected_series={"MISSING": "missing"},
        )
