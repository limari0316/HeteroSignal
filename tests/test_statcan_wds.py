from __future__ import annotations

import io
import zipfile

import pandas as pd
import pytest

from heterosignal.statcan_wds import normalize_statcan_rows, normalize_statcan_zip


def _row(**overrides):
    row = {
        "REF_DATE": "2025-11", "GEO": "Canada", "VALUE": "169.3",
        "Products and product groups": "All-items",
        "Labour force characteristics": "Unemployment rate",
        "Gender": "Total - Gender", "Age group": "15 years and over",
        "Statistics": "Estimate", "Data type": "Seasonally adjusted",
        "Prices": "Chained (2017) dollars",
        "Seasonal adjustment": "Seasonally adjusted at annual rates",
        "Estimates": "Gross domestic product at market prices",
    }
    row.update(overrides)
    return row


def test_cpi_selects_national_all_items_series():
    frame = normalize_statcan_rows([
        _row(), _row(GEO="Ontario"), _row(**{"Products and product groups": "Food"})
    ], "cpi")
    assert len(frame) == 1
    assert frame.iloc[0]["country"] == "CAN"
    assert frame.iloc[0]["indicator"] == "cpi_all_items_2002_100"
    assert frame.iloc[0]["date"] == pd.Timestamp("2025-11-01")
    assert frame.iloc[0]["unit"] == "index_points"
    assert frame.iloc[0]["index_base"] == "2002=100"


def test_labour_selects_national_total_gender_15_plus_sa_rate():
    frame = normalize_statcan_rows([_row(VALUE="6.4")], "labour")
    assert len(frame) == 1
    assert frame.iloc[0]["indicator"] == "unemployment_rate_sa"
    assert frame.iloc[0]["value"] == pytest.approx(6.4)
    assert frame.iloc[0]["unit"] == "percent"


def test_gdp_selects_real_gdp_and_quarterly_frequency():
    frame = normalize_statcan_rows([_row(**{"REF_DATE": "2026-07", "VALUE": "2547648"})], "gdp")
    assert len(frame) == 1
    assert frame.iloc[0]["indicator"] == "real_gdp_chained_2017_sa_annual_rate"
    assert frame.iloc[0]["date"] == pd.Timestamp("2026-07-01")
    assert frame.iloc[0]["frequency"] == "quarterly"
    assert frame.iloc[0]["unit"] == "million_2017_cad"


def test_rejects_duplicate_dates():
    with pytest.raises(ValueError, match="duplicate periods"):
        normalize_statcan_rows([_row(), _row()], "cpi")


def test_zip_adapter_reads_data_csv_and_ignores_metadata():
    data = b'REF_DATE,GEO,Products and product groups,VALUE\n2025-11,Canada,All-items,169.3\n'
    meta = b'KEY,VALUE\nname,metadata\n'
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("18100004.csv", data)
        archive.writestr("18100004_MetaData.csv", meta)
    frame = normalize_statcan_zip(buffer.getvalue(), "cpi")
    assert len(frame) == 1
    assert frame.iloc[0]["value"] == pytest.approx(169.3)
