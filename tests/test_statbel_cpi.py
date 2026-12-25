from __future__ import annotations

import io
import zipfile

import pytest

from heterosignal.statbel_cpi import parse_statbel_cpi_zip


HEADER = (
    "NM_YR|NM_MTH|MS_CPI_IDX|MS_HLTH_WT|MS_CPI_INFL|MS_WT_CPI|"
    "MS_HLTH_IDX|_FREQ_|NM_BASE_YR|MS_WTHOUT_ENE_IDX|"
    "MS_WITHOUT_PTRL_IDX|MS_SMOOTH_IDX\n"
)


def make_zip(text: str) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("CPI All base years.txt", text)
    return buffer.getvalue()


def test_parses_observations_and_preserves_base_years() -> None:
    text = HEADER + (
        "2025|1|165.72|.|2.85|1000|161.51|M|2004|150.0|155.0|160.0\n"
        "2025|1|135.39|.|2.85|1000|133.73|M|2013|120.0|125.0|130.0\n"
    )
    rows, metadata = parse_statbel_cpi_zip(make_zip(text))
    assert len(rows) == 2
    assert [row["base_year"] for row in rows] == [2004, 2013]
    assert rows[0]["cpi_index"] == 165.72
    assert rows[1]["health_index"] == 133.73
    assert rows[0]["date"] == "2025-01-01"
    assert metadata["base_years"] == [2004, 2013]


def test_parses_percent_suffixed_inflation_values() -> None:
    text = HEADER + "2025|1|165.72|.|2.85%|1000|.|M|2025|.|.|.\\n"
    rows, _ = parse_statbel_cpi_zip(make_zip(text))
    assert rows[0]["cpi_inflation"] == 2.85


def test_empty_source_values_become_null() -> None:
    text = HEADER + "2025|1|165.72|.|.|1000|.|M|2025|.|.|.\n"
    rows, _ = parse_statbel_cpi_zip(make_zip(text))
    assert rows[0]["cpi_inflation"] is None
    assert rows[0]["health_index"] is None


def test_rejects_duplicate_period_and_base_year() -> None:
    row = "2025|1|165.72|.|.|1000|.|M|2025|.|.|.\n"
    with pytest.raises(ValueError, match="Duplicate"):
        parse_statbel_cpi_zip(make_zip(HEADER + row + row))


def test_rejects_invalid_month() -> None:
    with pytest.raises(ValueError, match="Invalid month"):
        parse_statbel_cpi_zip(make_zip(HEADER + "2025|13|165.72|.|.|1000|.|M|2025|.|.|.\n"))


def test_rejects_missing_columns() -> None:
    with pytest.raises(ValueError, match="missing required columns"):
        parse_statbel_cpi_zip(make_zip("NM_YR|NM_MTH\n2025|1\n"))
