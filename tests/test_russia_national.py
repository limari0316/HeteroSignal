from io import BytesIO

import pandas as pd
import pytest
from openpyxl import Workbook

from scripts.prepare_russia_national import parse_cbr_workbook


def _workbook_bytes(rows):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Inflation and key rate"
    sheet.append(["Date", "Inflation, % YoY", "Key rate, % p.a.", "Inflation target, %"])
    for row in rows:
        sheet.append(row)
    buffer = BytesIO()
    workbook.save(buffer)
    workbook.close()
    return buffer.getvalue()


def test_parse_cbr_workbook_preserves_monthly_measures_and_metadata():
    frame = parse_cbr_workbook(
        _workbook_bytes([
            ["11.2026", 7.29, 14.0, 4.0],
            ["10.2026", 6.87, 14.0, 4.0],
        ]),
        "https://www.cbr.ru/test.xlsx",
    )
    assert len(frame) == 6
    assert set(frame["country"]) == {"RUS"}
    assert set(frame["frequency"]) == {"monthly"}
    assert set(frame["unit"]) == {"percent"}
    assert frame.groupby("indicator").size().to_dict() == {
        "inflation_target": 2,
        "inflation_yoy_monthly": 2,
        "key_rate_month_end": 2,
    }
    assert frame.loc[frame["indicator"] == "inflation_yoy_monthly", "value"].tolist() == [6.87, 7.29]
    assert set(frame["source_url"]) == {"https://www.cbr.ru/test.xlsx"}


def test_parse_cbr_workbook_rejects_unexpected_schema():
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Inflation and key rate"
    sheet.append(["Date", "Wrong", "Key rate, % p.a.", "Inflation target, %"])
    buffer = BytesIO()
    workbook.save(buffer)
    workbook.close()
    with pytest.raises(ValueError, match="Unexpected Bank of Russia workbook header"):
        parse_cbr_workbook(buffer.getvalue(), "https://www.cbr.ru/test.xlsx")


def test_parse_cbr_workbook_allows_indicator_specific_missing_values():
    frame = parse_cbr_workbook(
        _workbook_bytes([
            ["11.2026", 7.29, 14.0, 4.0],
            ["10.2026", None, 6.87, 4.0],
        ]),
        "https://www.cbr.ru/test.xlsx",
    )
    assert frame.groupby("indicator").size().to_dict() == {
        "inflation_target": 2,
        "inflation_yoy_monthly": 1,
        "key_rate_month_end": 2,
    }


def test_parse_cbr_workbook_rejects_duplicate_months():
    with pytest.raises(ValueError, match="Bank of Russia workbook contains duplicate monthly observations"):
        parse_cbr_workbook(
            _workbook_bytes([
                ["11.2026", 7.29, 14.0, 4.0],
                ["11.2026", 7.29, 14.0, 4.0],
            ]),
            "https://www.cbr.ru/test.xlsx",
        )
