from __future__ import annotations

import pandas as pd
import pytest

from scripts.extract_cbs_pilot import annualise


def make_months(year: int, value: float, indicator: str = "hicp") -> pd.DataFrame:
    return pd.DataFrame([
        {"year": year, "month": month, "value": value, "Perioden": f"{year}MM{month:02d}"}
        for month in range(1, 13)
    ]).assign(indicator=indicator)


def test_annualise_requires_twelve_months():
    frame = make_months(2024, 110.0).iloc[:-1]
    result = annualise("hicp", frame, {"unit": "2025=100"})
    assert result.empty


def test_inflation_requires_previous_calendar_year():
    frame = pd.concat([
        make_months(2010, 100.0),
        make_months(2012, 110.0),
    ], ignore_index=True)
    result = annualise("hicp", frame, {"unit": "2025=100"})
    assert result["year"].tolist() == [2010, 2012]
    assert pd.isna(result.loc[result["year"] == 2010, "annual_inflation_pct"].iloc[0])
    assert pd.isna(result.loc[result["year"] == 2012, "annual_inflation_pct"].iloc[0])


def test_inflation_uses_adjacent_annual_mean_indices():
    frame = pd.concat([
        make_months(2023, 100.0),
        make_months(2024, 105.0),
    ], ignore_index=True)
    result = annualise("hicp", frame, {"unit": "2025=100"})
    rate = result.loc[result["year"] == 2024, "annual_inflation_pct"].iloc[0]
    assert rate == pytest.approx(5.0)


def test_hicp_and_cpi_remain_separate_series():
    hicp = annualise("hicp", make_months(2023, 100.0), {"unit": "2025=100"})
    cpi = annualise("cpi", make_months(2023, 98.0, "cpi"), {"unit": "2025=100"})
    assert hicp["indicator"].tolist() == ["hicp"]
    assert cpi["indicator"].tolist() == ["cpi"]
