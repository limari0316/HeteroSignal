from __future__ import annotations

import pandas as pd

from heterosignal.national_source_adapters import (
    normalize_belgium_sources,
    normalize_france_sources,
    normalize_luxembourg_sources,
    normalize_netherlands_sources,
)


def _write(path, rows, columns):
    pd.DataFrame(rows, columns=columns).to_csv(path, index=False)


def test_normalize_france_preserves_native_frequency_and_annual_mean(tmp_path):
    annual_path = tmp_path / "france_annual.csv"
    raw_path = tmp_path / "france_raw.csv"
    _write(
        annual_path,
        [["2025", "FRA", "unemployment_rate", 5.0, "%", 4,
          "mean of four quarterly seasonally adjusted rates"]],
        ["year", "country_code", "indicator", "annual_value", "unit", "observations", "aggregation"],
    )
    _write(
        raw_path,
        [
            ["FRA", "unemployment_rate", "id-1", "ILO unemployment", "Chômage", "quarterly",
             "2025-Q1", 2025, 5.1, "%", "A", "DEF", "A", "", "2025-04-01",
             "https://example.test/unemployment", "2026-01-01T00:00:00Z"],
            ["FRA", "hicp_index", "id-2", "HICP", "IPCH", "monthly",
             "2025-01", 2025, 100.0, "index (2025=100)", "A", "DEF", "A", "",
             "2025-02-01", "https://example.test/hicp", "2026-01-01T00:00:00Z"],
        ],
        ["country_code", "indicator", "idbank", "title_en", "title_fr", "frequency",
         "period", "year", "value", "unit", "observation_status", "observation_quality",
         "observation_type", "is_revision", "last_update", "source_url", "retrieved_at_utc"],
    )
    frame = normalize_france_sources(annual_path, raw_path)
    assert set(frame["frequency"]) == {"annual", "quarterly", "monthly"}
    assert "unemployment_rate_annual_mean_quarterly_sa" in set(frame["indicator"])
    assert "hicp_index_monthly_2025_100" in set(frame["indicator"])
    assert frame.loc[frame["frequency"] == "quarterly", "date"].iloc[0] == pd.Timestamp("2025-01-01")


def test_normalize_netherlands_keeps_cpi_hicp_and_labour_distinct(tmp_path):
    annual_path = tmp_path / "nl_annual.csv"
    monthly_path = tmp_path / "nl_monthly.csv"
    gdp_path = tmp_path / "nl_gdp.csv"
    annual_columns = [
        "year", "annual_value", "source_observations", "aggregation", "country_code",
        "indicator", "unit", "annual_inflation_pct", "inflation_method",
    ]
    monthly_columns = [
        "Geslacht", "Leeftijd", "Perioden", "Seizoengecorrigeerd_8", "year", "month",
        "value", "indicator", "country_code", "unit", "source_table", "retrieved_at_utc",
        "Status", "Bestedingscategorieen", "HICP_1", "JaarmutatieHICP_5", "CPI_1",
        "JaarmutatieCPI_5",
    ]
    gdp_columns = ["Periods", "GrossDomesticProduct_63", "year", "month", "value",
                   "indicator", "country_code", "unit", "source_table", "retrieved_at_utc", "Status"]
    _write(annual_path, [], annual_columns)
    _write(gdp_path, [], gdp_columns)
    _write(
        monthly_path,
        [
            ["", "", "2025MM01", "", 2025, 1, 100.0, "hicp", "NLD", "2025=100",
             "86144NED", "", "Definitief", "", 100.0, 2.0, "", ""],
            ["", "", "2025MM01", "", 2025, 1, 100.0, "cpi", "NLD", "2025=100",
             "86141NED", "", "Definitief", "", "", "", 100.0, 2.1],
            ["T001038", "52052", "2025MM01", 4.0, 2025, 1, 4.0, "unemployment_rate",
             "NLD", "%", "80590ned", "", "Definitief", "", "", "", "", ""],
        ],
        monthly_columns,
    )
    frame = normalize_netherlands_sources(annual_path, monthly_path, gdp_path)
    assert set(frame["indicator"]) == {
        "hicp_index_monthly_2025_100", "hicp_inflation_yoy_monthly",
        "cpi_index_monthly_2025_100", "cpi_inflation_yoy_monthly",
        "unemployment_rate_monthly_sa",
    }
    assert frame["date"].nunique() == 1
    assert frame.loc[frame["indicator"] == "unemployment_rate_monthly_sa", "unit"].iloc[0] == "percent"


def test_normalize_luxembourg_preserves_monthly_and_annual_definitions(tmp_path):
    annual_path = tmp_path / "lu_annual.csv"
    monthly_path = tmp_path / "lu_monthly.csv"
    _write(
        annual_path,
        [["LUX", 2025, 127.9, 5.9, 12, 12, 2.5, 1.4, True, True]],
        ["country", "year", "hicp_index_mean_2015_100", "unemployment_rate_mean",
         "unemployment_months", "hicp_months", "hicp_inflation_yoy_mean",
         "real_gdp_growth", "complete_unemployment_year", "complete_hicp_year"],
    )
    _write(
        monthly_path,
        [["2025-01", 127.0, "hicp_index", 2025, "HICP"],
         ["2025-01", 5.8, "unemployment_rate", 2025, "Unemployment"]],
        ["period", "value", "indicator", "year", "source_label"],
    )
    frame = normalize_luxembourg_sources(annual_path, monthly_path)
    assert len(frame) == 6
    assert "hicp_index_monthly_2015_100" in set(frame["indicator"])
    assert "unemployment_rate_annual_mean_monthly_sa" in set(frame["indicator"])
    assert frame.loc[frame["indicator"] == "real_gdp_growth_annual", "value"].iloc[0] == 1.4


def test_normalize_belgium_selects_one_cpi_base_and_quarterly_gdp(tmp_path):
    cpi_path = tmp_path / "belgium_cpi.csv"
    gdp_path = tmp_path / "belgium_gdp.csv"
    cpi_columns = [
        "country", "date", "year", "month", "base_year", "cpi_index", "cpi_inflation",
        "source", "source_url",
    ]
    _write(
        cpi_path,
        [
            ["BEL", "2025-01-01", 2025, 1, 2013, 132.0, 2.0, "Statbel", "https://example.test/cpi"],
            ["BEL", "2025-01-01", 2025, 1, 2025, 100.0, 2.1, "Statbel", "https://example.test/cpi"],
        ],
        cpi_columns,
    )
    gdp_columns = [
        "country", "indicator", "date", "period", "frequency", "value", "unit", "source",
        "source_url", "reference_year",
    ]
    _write(
        gdp_path,
        [
            ["BEL", "real_gdp_level_chain_linked", "2025-01-01", "2025-Q1", "quarterly",
             130000, "million EUR", "NBB", "https://example.test/real", "2020"],
            ["BEL", "real_gdp_level_chain_linked", "2025-01-01", "2025", "annual",
             520000, "million EUR", "NBB", "https://example.test/real", "2020"],
            ["BEL", "nominal_gdp_current_prices", "2025-01-01", "2025-Q1", "quarterly",
             140000, "million EUR", "NBB", "https://example.test/nominal", ""],
        ],
        gdp_columns,
    )
    frame = normalize_belgium_sources(cpi_path, gdp_path)
    assert len(frame) == 4
    cpi = frame[frame["indicator"] == "cpi_all_items_2025_100"]
    assert cpi["value"].tolist() == [100.0]
    assert set(frame["frequency"]) == {"monthly", "quarterly"}


def test_normalize_flat_national_source_preserves_metadata_and_rejects_wrong_country(tmp_path):
    from heterosignal.national_source_adapters import normalize_flat_national_source

    path = tmp_path / "swiss.csv"
    pd.DataFrame(
        [[
            "CHE", "cpi_index_2020_12", "2020-12-01", 100.0, "index_points",
            "Swiss Federal Statistical Office", "monthly", "2020-12=100",
            "https://example.test/cpi",
            "published monthly all-items CPI index; December 2020=100",
        ]],
        columns=[
            "country", "indicator", "date", "value", "unit", "source",
            "frequency", "index_base", "source_url", "aggregation",
        ],
    ).to_csv(path, index=False)
    frame = normalize_flat_national_source(path, expected_country="CHE")
    assert frame.loc[0, "index_base"] == "2020-12=100"
    assert frame.loc[0, "frequency"] == "monthly"
    assert frame.loc[0, "value"] == 100.0

    try:
        normalize_flat_national_source(path, expected_country="AUS")
    except ValueError as exc:
        assert "country" in str(exc)
    else:
        raise AssertionError("Expected wrong-country source file to be rejected")


def test_prepare_brazil_keeps_published_small_historical_index_levels(tmp_path):
    from scripts.prepare_national_source_batch import prepare_brazil

    dates = pd.date_range("1979-12-01", periods=564, freq="MS")
    values = [1e-9] * len(dates)
    values[168] = 100.0
    source = pd.DataFrame(
        {
            "country": "BRA",
            "indicator": "ipca_index_1993_12",
            "date": dates.strftime("%Y-%m-%d"),
            "value": values,
            "unit": "index_points",
            "source": "Brazilian Institute of Geography and Statistics (IBGE)",
            "index_base": "1993-12-01",
            "frequency": "monthly",
            "source_url": "https://apisidra.ibge.gov.br/values/t/1737/n1/all/v/2266/p/all",
        }
    )
    source.to_csv(tmp_path / "ibge_ipca_monthly_integrated.csv", index=False)
    result = prepare_brazil(tmp_path)
    assert len(result) == 564
    assert result.loc[0, "value"] == 1e-9
    assert result.loc[168, "date"] == pd.Timestamp("1993-12-01")
    assert result.loc[168, "value"] == 100.0
    assert result.loc[0, "index_base"] == "1993-12=100"


def test_india_singapore_converter_preserves_common_schema(tmp_path):
    from scripts.prepare_india_singapore_national import _convert_country

    pd.DataFrame({
        "country": ["IND", "IND"], "indicator": ["cpi_test", "cpi_test"],
        "date": ["2025-01-01", "2025-02-01"], "value": [100.0, 101.0],
        "unit": ["index_points", "index_points"], "source": ["MoSPI", "MoSPI"],
        "frequency": ["monthly", "monthly"],
        "source_url": ["https://example.test/cpi", "https://example.test/cpi"],
    }).to_csv(tmp_path / "source.csv", index=False)
    result = _convert_country(tmp_path, country="IND", definitions={
        "source.csv": ("cpi_test", "index_points", "monthly", "2024=100",
                       "published monthly CPI index; 2024=100")
    }, expected_rows=2)
    assert result.columns.tolist() == [
        "country", "indicator", "date", "value", "unit", "source",
        "frequency", "index_base", "source_url", "aggregation",
    ]
    assert result["index_base"].unique().tolist() == ["2024=100"]
    assert len(result) == 2


def test_india_singapore_converter_rejects_duplicate_dates(tmp_path):
    from scripts.prepare_india_singapore_national import _convert_country

    pd.DataFrame({
        "country": ["SGP", "SGP"], "indicator": ["test_rate", "test_rate"],
        "date": ["2025-01-01", "2025-01-01"], "value": [2.0, 2.1],
        "unit": ["percent", "percent"], "source": ["SingStat", "SingStat"],
        "frequency": ["monthly", "monthly"],
        "source_url": ["https://example.test/rate", "https://example.test/rate"],
    }).to_csv(tmp_path / "source.csv", index=False)
    try:
        _convert_country(tmp_path, country="SGP", definitions={
            "source.csv": ("test_rate", "percent", "monthly", "", "published rate")
        }, expected_rows=2)
    except ValueError as exc:
        assert "duplicate dates" in str(exc)
    else:
        raise AssertionError("Expected duplicate dates to be rejected")
