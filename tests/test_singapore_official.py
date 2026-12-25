from __future__ import annotations

import pytest

from heterosignal.singapore_official import (
    normalize_singapore_cpi,
    normalize_singapore_cpi_yoy,
    normalize_singapore_gdp,
    normalize_singapore_lfpr,
    normalize_singapore_unemployment,
)


def _payload(resource_id: str, frequency: str, periods: list[tuple[str, str]], row_text: str = "Total"):
    return {
        "StatusCode": 200,
        "Data": {
            "title": f"Test table {resource_id}",
            "frequency": frequency,
            "dataLastUpdated": "2026-12-23",
            "row": [{
                "seriesNo": "1",
                "rowText": row_text,
                "uoM": "Percent",
                "columns": [{"key": key, "value": value} for key, value in periods],
            }],
        },
    }


def test_normalize_singapore_cpi_monthly_index():
    payload = _payload("M213751", "Monthly", [("2026 Oct", "100.2"), ("2026 Nov", "100.4")], "All Items")
    frame = normalize_singapore_cpi(payload)
    assert len(frame) == 2
    assert frame["date"].dt.strftime("%Y-%m-%d").tolist() == ["2026-10-01", "2026-11-01"]
    assert frame["indicator"].iloc[0] == "cpi_all_items_2024_100"
    assert frame["index_base"].iloc[0] == "2024=100"
    assert "M213751" in frame["source_url"].iloc[0]


def test_normalize_singapore_cpi_seasonally_adjusted():
    payload = _payload("M213752", "Monthly", [("2026 Oct", "100.1"), ("2026 Nov", "100.3")])
    frame = normalize_singapore_cpi(payload, seasonally_adjusted=True)
    assert frame["indicator"].iloc[0] == "cpi_all_items_2024_100_sa"
    assert set(frame["seasonal_adjustment"]) == {"seasonally_adjusted"}


def test_normalize_singapore_cpi_yoy():
    payload = _payload("M213781", "Monthly", [("2026 Oct", "1.2"), ("2026 Nov", "1.3")], "All Items")
    frame = normalize_singapore_cpi_yoy(payload)
    assert frame["unit"].iloc[0] == "percent"
    assert frame["value"].tolist() == [1.2, 1.3]


def test_normalize_singapore_quarterly_unemployment_sa():
    payload = _payload("M182342", "Quarterly", [("2026 2Q", "2.1"), ("2026 3Q", "2.0")], "Total Unemployment Rate (SA)")
    frame = normalize_singapore_unemployment(payload)
    assert frame["date"].dt.strftime("%Y-%m-%d").tolist() == ["2026-04-01", "2026-07-01"]
    assert set(frame["seasonal_adjustment"]) == {"seasonally_adjusted"}


def test_normalize_singapore_annual_lfpr_end_june():
    payload = _payload("M182201", "Annual", [("2025", "70.5"), ("2026", "70.8")])
    frame = normalize_singapore_lfpr(payload)
    assert frame["date"].dt.strftime("%Y-%m-%d").tolist() == ["2025-06-30", "2026-06-30"]
    assert frame["unit"].iloc[0] == "percent"


def test_normalize_singapore_real_and_nominal_gdp():
    payload = _payload("M014812", "Quarterly", [("2026 2Q", "150000"), ("2026 3Q", "152000")])
    real = normalize_singapore_gdp(payload, real=True)
    assert real["date"].dt.strftime("%Y-%m-%d").tolist() == ["2026-04-01", "2026-07-01"]
    assert real["index_base"].iloc[0] == "2015 chained dollars"
    assert real["seasonal_adjustment"].iloc[0] == "seasonally_adjusted"

    nominal_payload = _payload("M014871", "Quarterly", [("2026 2Q", "180000"), ("2026 3Q", "182000")])
    nominal = normalize_singapore_gdp(nominal_payload, real=False)
    assert nominal["index_base"].iloc[0] == "current prices"
    assert nominal["seasonal_adjustment"].iloc[0] == "not_stated"


def test_singstat_rejects_missing_periods():
    payload = _payload("M213751", "Monthly", [("2026 Oct", "100.2"), ("2026 Dec", "100.4")])
    with pytest.raises(ValueError, match="missing periods"):
        normalize_singapore_cpi(payload)


def test_singstat_rejects_duplicate_periods():
    payload = _payload("M213751", "Monthly", [("2026 Oct", "100.2"), ("2026 Oct", "100.4")])
    with pytest.raises(ValueError, match="duplicate periods"):
        normalize_singapore_cpi(payload)
