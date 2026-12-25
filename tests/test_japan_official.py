from __future__ import annotations

import pandas as pd
import pytest

from heterosignal.japan_official import (
    normalize_japan_cpi, normalize_japan_unemployment, normalize_japan_real_gdp,
)


def test_normalize_japan_cpi_selects_all_items_and_keeps_base(tmp_path):
    path = tmp_path / "cpi.csv"
    rows = [
        ["Statistics Bureau of Japan", "", ""],
        ["Group/Item", "All items", "Food"],
        ["code", "0001", "0002"],
        ["serial", "001", "002"],
        ["weight", "100", "20"],
        ["weight per 10000", "10000", "2000"],
        ["202501", "100.0", "102.0"],
        ["202502", "100.2", "102.3"],
    ]
    pd.DataFrame(rows).to_csv(path, index=False, header=False, encoding="cp932")
    frame = normalize_japan_cpi(path)
    assert len(frame) == 2
    assert frame.iloc[0]["indicator"] == "cpi_all_items_2025_100"
    assert frame.iloc[0]["date"] == pd.Timestamp("2025-01-01")
    assert frame.iloc[0]["value"] == pytest.approx(100.0)
    assert frame.iloc[0]["index_base"] == "2025=100"


def test_normalize_japan_unemployment_carries_year_and_parses_reiwa(tmp_path):
    path = tmp_path / "labour.xlsx"
    rows = [[None] * 22 for _ in range(13)]
    rows[10][0], rows[10][1], rows[10][19] = "令和 8年", "1月", 2.5
    rows[11][0], rows[11][1], rows[11][19] = 2026, "2月", 2.6
    rows[12][0], rows[12][1], rows[12][19] = None, "3月", 2.7
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        pd.DataFrame(rows).to_excel(writer, sheet_name="季節調整値", index=False, header=False)
    frame = normalize_japan_unemployment(path)
    assert len(frame) == 3
    assert frame["date"].tolist() == [
        pd.Timestamp("2026-01-01"), pd.Timestamp("2026-02-01"), pd.Timestamp("2026-03-01")
    ]
    assert frame["value"].tolist() == [2.5, 2.6, 2.7]
    assert frame.iloc[0]["unit"] == "percent"


def test_normalize_japan_gdp_maps_quarters_and_units(tmp_path):
    path = tmp_path / "gdp.csv"
    rows = [[None, None] for _ in range(10)]
    rows[5][1] = "GDP(Expenditure Approach)"
    rows[7] = ["2025/ 1- 3.", "600,000.0"]
    rows[8] = ["4- 6.", "601,000.0"]
    rows[9] = ["7- 9.", "602,000.0"]
    pd.DataFrame(rows).to_csv(path, index=False, header=False, encoding="cp932")
    frame = normalize_japan_real_gdp(path)
    assert len(frame) == 3
    assert frame["date"].tolist() == [
        pd.Timestamp("2025-01-01"), pd.Timestamp("2025-04-01"), pd.Timestamp("2025-07-01")
    ]
    assert frame.iloc[0]["value"] == pytest.approx(600000.0)
    assert frame.iloc[0]["unit"] == "billion_2020_jpy"
    assert frame.iloc[0]["frequency"] == "quarterly"


def test_rejects_duplicate_months_in_japan_cpi(tmp_path):
    path = tmp_path / "duplicate.csv"
    rows = [
        ["Statistics Bureau of Japan", ""],
        ["Group/Item", "All items"],
        ["code", "0001"],
        ["serial", "001"],
        ["weight", "100"],
        ["weight per 10000", "10000"],
        ["202501", "100.0"],
        ["202501", "100.1"],
    ]
    pd.DataFrame(rows).to_csv(path, index=False, header=False, encoding="cp932")
    with pytest.raises(ValueError, match="duplicate periods"):
        normalize_japan_cpi(path)


def test_normalize_japan_unemployment_handles_first_heisei_year(tmp_path):
    path = tmp_path / "labour_heisei.xlsx"
    rows = [[None] * 22 for _ in range(13)]
    rows[10][0], rows[10][1], rows[10][19] = "昭和63年", "12月", 2.4
    rows[11][0], rows[11][1], rows[11][19] = "平成元年", "1月", 2.3
    rows[12][0], rows[12][1], rows[12][19] = 1989, "2月", 2.3
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        pd.DataFrame(rows).to_excel(writer, sheet_name="季節調整値", index=False, header=False)
    frame = normalize_japan_unemployment(path)
    assert frame["date"].tolist() == [
        pd.Timestamp("1988-12-01"), pd.Timestamp("1989-01-01"), pd.Timestamp("1989-02-01")
    ]
