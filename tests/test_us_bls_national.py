from __future__ import annotations

import pandas as pd

from heterosignal.national_source_adapters import normalize_us_bls_monthly


def test_normalize_us_bls_monthly_preserves_units_and_status(tmp_path):
    source = pd.DataFrame([
        {
            "country": "USA",
            "indicator": "cpi_u_sa",
            "date": "2026-10-01",
            "value": 337.476,
            "unit": "index, 1982-84=100",
            "source": "U.S. Bureau of Labor Statistics Public Data API v1",
            "source_series_id": "CUSR0000SA0",
            "series_name": "CPI-U all items, U.S. city average, seasonally adjusted",
            "frequency": "monthly",
            "status": "observed",
            "footnotes": "",
        },
        {
            "country": "USA",
            "indicator": "unemployment_rate_sa",
            "date": "2026-11-01",
            "value": 4.0,
            "unit": "% of civilian labour force",
            "source": "U.S. Bureau of Labor Statistics Public Data API v1",
            "source_series_id": "LNS14000000",
            "series_name": "Unemployment rate, seasonally adjusted",
            "frequency": "monthly",
            "status": "preliminary",
            "footnotes": "P",
        },
        {
            "country": "USA",
            "indicator": "nonfarm_employment_sa",
            "date": "2026-11-01",
            "value": 159209.0,
            "unit": "thousands of jobs",
            "source": "U.S. Bureau of Labor Statistics Public Data API v1",
            "source_series_id": "CES0000000001",
            "series_name": "All employees, total nonfarm, seasonally adjusted",
            "frequency": "monthly",
            "status": "observed",
            "footnotes": "",
        },
    ])
    path = tmp_path / "us_monthly_indicators.csv"
    source.to_csv(path, index=False)

    result = normalize_us_bls_monthly(path)
    assert len(result) == 3
    assert set(result["country"]) == {"USA"}
    assert set(result["frequency"]) == {"monthly"}
    cpi = result.loc[result["indicator"] == "cpi_u_sa"].iloc[0]
    assert cpi["unit"] == "index_points"
    assert cpi["index_base"] == "1982-84=100"
    unemployment = result.loc[result["indicator"] == "unemployment_rate_sa"].iloc[0]
    assert "preliminary" in unemployment["aggregation"]
    assert "footnotes=P" in unemployment["aggregation"]
    employment = result.loc[result["indicator"] == "nonfarm_employment_sa"].iloc[0]
    assert employment["unit"] == "thousand_jobs"


def test_normalize_us_bls_rejects_duplicate_monthly_keys(tmp_path):
    row = {
        "country": "USA",
        "indicator": "cpi_u_sa",
        "date": "2026-10-01",
        "value": 337.476,
        "unit": "index, 1982-84=100",
        "source": "BLS",
        "source_series_id": "CUSR0000SA0",
        "series_name": "CPI-U",
        "frequency": "monthly",
        "status": "observed",
        "footnotes": "",
    }
    path = tmp_path / "us_monthly_indicators.csv"
    pd.DataFrame([row, row]).to_csv(path, index=False)
    try:
        normalize_us_bls_monthly(path)
    except ValueError as exc:
        assert "duplicate BLS observation keys" in str(exc)
    else:
        raise AssertionError("Expected duplicate observation keys to be rejected")
