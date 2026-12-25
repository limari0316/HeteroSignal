from __future__ import annotations

import pandas as pd
import pytest

from heterosignal.national_observations import combine_official_observations


COLUMNS = [
    "country", "indicator", "date", "value", "unit", "source",
    "frequency", "index_base", "source_url", "aggregation",
]


def _write(path, rows):
    pd.DataFrame(rows, columns=COLUMNS).to_csv(path, index=False)


def test_combine_preserves_frequency_and_index_metadata(tmp_path):
    cpi = tmp_path / "cpi.csv"
    gdp = tmp_path / "gdp.csv"
    _write(cpi, [["JPN", "cpi_index", "2025-01-01", 100.0, "index_points",
                  "Statistics Bureau", "monthly", "2025=100", "https://example.test/cpi", "published monthly CPI index"]])
    _write(gdp, [["JPN", "real_gdp", "2025-01-01", 600.0, "billion_jpy",
                  "Cabinet Office", "quarterly", "2020 chained prices", "https://example.test/gdp", "published quarterly real GDP"]])

    result = combine_official_observations([cpi, gdp])
    assert len(result) == 2
    assert result["frequency"].tolist() == ["monthly", "quarterly"]
    assert result.loc[result["indicator"] == "cpi_index", "index_base"].iloc[0] == "2025=100"


def test_combine_rejects_duplicate_observation_keys(tmp_path):
    path = tmp_path / "duplicate.csv"
    row = ["JPN", "cpi_index", "2025-01-01", 100.0, "index_points",
           "Statistics Bureau", "monthly", "2025=100", "https://example.test/cpi", "published monthly CPI index"]
    _write(path, [row, row])
    with pytest.raises(ValueError, match="Duplicate country/indicator/date"):
        combine_official_observations([path])


def test_combine_rejects_mixed_frequency_for_same_indicator(tmp_path):
    monthly = tmp_path / "monthly.csv"
    quarterly = tmp_path / "quarterly.csv"
    _write(monthly, [["JPN", "unemployment", "2025-01-01", 2.5, "percent",
                      "Statistics Bureau", "monthly", "", "https://example.test/monthly", "monthly unemployment"]])
    _write(quarterly, [["JPN", "unemployment", "2025-04-01", 2.6, "percent",
                        "Statistics Bureau", "quarterly", "", "https://example.test/quarterly", "quarterly unemployment"]])
    with pytest.raises(ValueError, match="cannot mix observation frequencies"):
        combine_official_observations([monthly, quarterly])
