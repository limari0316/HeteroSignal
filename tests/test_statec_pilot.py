from __future__ import annotations

import pandas as pd
import pytest

from heterosignal.statec_pilot import build_annual_panel, normalise_sdmx_csv


def test_normalise_sdmx_csv_reads_labelled_columns():
    frame = pd.DataFrame({
        "TIME_PERIOD: Time period": ["2000-01", "2000-02"],
        "OBS_VALUE": [2.4, 2.6],
        "SPECIFICATION: Specification": ["C11: Unemployment rate"] * 2,
    })
    result = normalise_sdmx_csv(frame, "unemployment_rate")
    assert result["period"].tolist() == ["2000-01", "2000-02"]
    assert result["year"].tolist() == [2000, 2000]
    assert result["value"].tolist() == [2.4, 2.6]


def test_normalise_rejects_missing_values():
    frame = pd.DataFrame({"TIME_PERIOD": ["2000"], "OBS_VALUE": [None]})
    with pytest.raises(ValueError, match="missing or non-numeric"):
        normalise_sdmx_csv(frame, "real_gdp_growth")


def test_annual_aggregation_uses_monthly_means_and_direct_gdp():
    rows = []
    for month in range(1, 13):
        period = f"2020-{month:02d}"
        rows.extend([
            {"period": period, "year": 2020, "indicator": "unemployment_rate", "value": float(month)},
            {"period": period, "year": 2020, "indicator": "hicp_index", "value": 100.0 + month},
        ])
    rows.append({"period": "2020", "year": 2020, "indicator": "real_gdp_growth", "value": -1.2})
    annual = build_annual_panel(pd.DataFrame(rows))
    row = annual.iloc[0]
    assert row["unemployment_rate_mean"] == pytest.approx(6.5)
    assert row["hicp_index_mean_2015_100"] == pytest.approx(106.5)
    assert row["real_gdp_growth"] == pytest.approx(-1.2)
    assert row["unemployment_months"] == 12
    assert row["hicp_months"] == 12
    assert bool(row["complete_unemployment_year"])
    assert bool(row["complete_hicp_year"])


def test_incomplete_monthly_year_is_flagged_not_filled():
    rows = [
        {"period": "2020-01", "year": 2020, "indicator": "unemployment_rate", "value": 5.0},
        {"period": "2020-01", "year": 2020, "indicator": "hicp_index", "value": 100.0},
        {"period": "2020", "year": 2020, "indicator": "real_gdp_growth", "value": 1.0},
    ]
    annual = build_annual_panel(pd.DataFrame(rows))
    row = annual.iloc[0]
    assert row["unemployment_months"] == 1
    assert row["hicp_months"] == 1
    assert not bool(row["complete_unemployment_year"])
    assert not bool(row["complete_hicp_year"])
