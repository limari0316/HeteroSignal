from __future__ import annotations

import pytest

from heterosignal.statbel_belgium import normalise_unemployment_rows


def _row(year=2025, quarter="Q1", value=0.061, sex="FEMALE", age="25-54"):
    return {
        "ID_CUBE": 10,
        "CD_YEAR": year,
        "CD_QUARTER": quarter,
        "CD_SEX": sex,
        "CD_EMPMT_AGE": age,
        "CD_NUTS_LVL2": "TOTAL",
        "CD_ISCED_2011": "TOTAL",
        "CD_PROPERTY": "MS_UNEMPMT_RATE",
        "MS_VALUE": value,
    }


def test_normalise_statbel_quarterly_breakdown_to_percent_and_quarter_date():
    frame, metadata = normalise_unemployment_rows([
        _row(),
        _row(2025, "Q2", 0.058, sex="MALE", age="15-24"),
    ])
    assert len(frame) == 2
    assert frame.iloc[0]["country"] == "BEL"
    assert frame.iloc[0]["indicator"] == "ilo_unemployment_rate_15_74"
    assert frame.iloc[0]["date"] == "2025-01-01"
    assert frame.iloc[0]["value"] == pytest.approx(6.1)
    assert frame.iloc[0]["unit"] == "percent"
    assert frame.iloc[0]["sex"] == "FEMALE"
    assert frame.iloc[0]["age_group"] == "25-54"
    assert metadata["observation_count"] == 2
    assert metadata["cube_id"] == 10


def test_reject_duplicate_period_sex_age():
    with pytest.raises(ValueError, match="Duplicate"):
        normalise_unemployment_rows([_row(), _row()])


def test_keep_distinct_sex_and_age_breakdowns_for_same_quarter():
    frame, _ = normalise_unemployment_rows([
        _row(),
        _row(sex="MALE"),
        _row(age="15-24"),
    ])
    assert len(frame) == 3


def test_reject_empty_or_wrong_cube():
    with pytest.raises(ValueError):
        normalise_unemployment_rows([])
    wrong = _row()
    wrong["ID_CUBE"] = 12
    with pytest.raises(ValueError, match="cube 10"):
        normalise_unemployment_rows([wrong])


def test_reject_invalid_rate_scale():
    with pytest.raises(ValueError, match="outside expected"):
        normalise_unemployment_rows([_row(value=1.2)])
