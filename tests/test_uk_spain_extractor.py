from __future__ import annotations

import json

import pandas as pd
import pytest

from scripts.prepare_uk_spain_national import (
    _parse_ine_series_json,
    _parse_ons_mm23_csv,
)


def test_ons_mm23_parser_skips_metadata_and_extracts_monthly_cpi():
    body = (
        b'"Title","CPI INDEX 00: ALL ITEMS 2015=100","Other series"\n'
        b'"CDID","D7BT","D7C3"\n'
        b'"Unit","Index, base year = 100","Index"\n'
        b'"2025 JAN","135.1","12.0"\n'
        b'"2025 FEB","135.4","12.1"\n'
    )
    frame = _parse_ons_mm23_csv(body, minimum_rows=2)
    assert frame["country"].unique().tolist() == ["GBR"]
    assert frame["indicator"].unique().tolist() == ["cpi_all_items_2015_100"]
    assert frame["index_base"].unique().tolist() == ["2015=100"]
    assert frame["date"].tolist() == [
        pd.Timestamp("2025-01-01"), pd.Timestamp("2025-02-01")
    ]
    assert frame["value"].tolist() == [135.1, 135.4]


def test_ons_mm23_parser_rejects_missing_months():
    body = (
        b'"Title","CPI INDEX 00: ALL ITEMS 2015=100"\n'
        b'"2025 JAN","135.1"\n'
        b'"2025 MAR","135.4"\n'
    )
    with pytest.raises(ValueError, match="monthly sequence is incomplete"):
        _parse_ons_mm23_csv(body, minimum_rows=2)


def test_ine_parser_preserves_published_monthly_index_and_local_date():
    payload = {
        "COD": "IPC251852",
        "Nombre": "National. Overall index. Index.",
        "T3_Unidad": "Index",
        "Data": [
            {
                "Fecha": "2025-01-01T00:00:00.000+01:00",
                "T3_TipoDato": "Final value",
                "T3_Periodo": "M01",
                "Anyo": 2025,
                "Valor": 118.2,
            },
            {
                "Fecha": "2025-02-01T00:00:00.000+01:00",
                "T3_TipoDato": "Final value",
                "T3_Periodo": "M02",
                "Anyo": 2025,
                "Valor": 118.5,
            },
        ],
    }
    frame = _parse_ine_series_json(
        json.dumps(payload).encode("utf-8"),
        expected_code="IPC251852",
        expected_name="National. Overall index. Index.",
        indicator="cpi_all_items_2021_100",
        unit="index_points",
        index_base="2021=100",
        aggregation="published index",
        source_url="https://example.test/ine",
        minimum_rows=2,
    )
    assert frame["country"].unique().tolist() == ["ESP"]
    assert frame["index_base"].unique().tolist() == ["2021=100"]
    assert frame["date"].tolist() == [
        pd.Timestamp("2025-01-01"), pd.Timestamp("2025-02-01")
    ]
    assert frame["value"].tolist() == [118.2, 118.5]


def test_ine_parser_rejects_non_final_observations():
    payload = {
        "COD": "IPC251856",
        "Nombre": "National. Overall index. Annual change.",
        "Data": [
            {
                "Fecha": "2025-01-01T00:00:00.000+01:00",
                "T3_TipoDato": "Provisional value",
                "Valor": 2.9,
            }
        ],
    }
    with pytest.raises(ValueError, match="non-final observation"):
        _parse_ine_series_json(
            json.dumps(payload).encode("utf-8"),
            expected_code="IPC251856",
            expected_name="National. Overall index. Annual change.",
            indicator="cpi_inflation_yoy_published_2021base",
            unit="percent",
            index_base="",
            aggregation="published rate",
            source_url="https://example.test/ine",
            minimum_rows=1,
        )
