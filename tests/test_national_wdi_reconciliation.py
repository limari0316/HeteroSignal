import pandas as pd
import pytest

from scripts.build_national_wdi_reconciliation import compare_series


def test_compare_series_uses_year_and_keeps_difference_explicit():
    national = pd.DataFrame({"year": [2022, 2023], "value": [2.0, 3.0]})
    wdi = pd.DataFrame({
        "country": ["FRA", "FRA"],
        "indicator": ["WDI_CODE", "WDI_CODE"],
        "year": [2022, 2023],
        "value": [1.5, 3.5],
    })
    result = compare_series(
        national, wdi, country="FRA", concept="test",
        national_indicator="test", national_value_col="value",
        wdi_indicator="WDI_CODE", note="diagnostic only",
    )
    assert result["difference"].tolist() == [0.5, -0.5]
    assert result["absolute_difference"].tolist() == [0.5, 0.5]
    assert result["comparison_note"].eq("diagnostic only").all()


def test_compare_series_rejects_duplicate_national_years():
    national = pd.DataFrame({"year": [2022, 2022], "value": [1.0, 2.0]})
    wdi = pd.DataFrame({
        "country": ["FRA"], "indicator": ["WDI_CODE"],
        "year": [2022], "value": [1.5],
    })
    with pytest.raises(ValueError, match="duplicate national years"):
        compare_series(
            national, wdi, country="FRA", concept="test",
            national_indicator="test", national_value_col="value",
            wdi_indicator="WDI_CODE", note="test",
        )
