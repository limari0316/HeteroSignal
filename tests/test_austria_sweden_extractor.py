from __future__ import annotations

import pandas as pd
import pytest

from scripts.prepare_austria_sweden_national import (
    _parse_austria_csv,
    _scb_data_url,
    _scb_extract_values,
    _scb_time_codes,
)


def test_austria_parser_preserves_index_and_published_rate_measures():
    body = (
        b"C-VPIZR-0;C-VPICOICOP18_5-0;F-VPIMZBM;F-VPIPZVM;F-VPIPZVJM\n"
        b"VPIZR-202501;VPICOICOP18-0;125,10000;0,20000;2,50000\n"
        b"VPIZR-202501;VPICOICOP18-01;120,00000;0,10000;1,90000\n"
        b"VPIZR-202502;VPICOICOP18-0;125,40000;0,30000;2,70000\n"
        b"VPIZR-2025;VPICOICOP18-0;125,20000;0,00000;2,60000\n"
    )
    frame = _parse_austria_csv(
        body, base="2025", source_url="https://example.test/austria.csv",
        minimum_rows=2,
    )
    assert frame["country"].unique().tolist() == ["AUT"]
    assert frame["indicator"].nunique() == 3
    index = frame[frame["indicator"] == "cpi_all_items_2025_100"]
    mom = frame[frame["indicator"] == "cpi_inflation_mom_published_2025base"]
    yoy = frame[frame["indicator"] == "cpi_inflation_yoy_published_2025base"]
    assert index["value"].tolist() == [125.1, 125.4]
    assert index["index_base"].unique().tolist() == ["2025=100"]
    assert mom["value"].tolist() == [0.2, 0.3]
    assert yoy["value"].tolist() == [2.5, 2.7]
    assert index["date"].tolist() == [
        pd.Timestamp("2025-01-01"), pd.Timestamp("2025-02-01")
    ]


def test_scb_time_codes_follow_metadata_order():
    metadata = {
        "dimension": {
            "Tid": {
                "category": {
                    "index": {"2025M02": 1, "2025M01": 0}
                }
            }
        }
    }
    assert _scb_time_codes(metadata) == ["2025M01", "2025M02"]


def test_scb_data_url_encodes_values_and_keeps_dimension_syntax():
    url = _scb_data_url(
        "TAB6387",
        selections={"Arbetskraftstillh": "ALÖSP", "Kon": "1+2"},
        time_codes=["2026M10", "2026M11"],
    )
    assert "valueCodes[Arbetskraftstillh]=AL%C3%96SP" in url
    assert "valueCodes[Kon]=1%2B2" in url
    assert "valueCodes[Tid]=2026M10,2026M11" in url
    assert "outputFormat=json-stat2" in url


def test_scb_json_stat2_parser_maps_months_and_skips_missing_values():
    payload = {
        "id": ["ContentsCode", "Tid"],
        "size": [1, 3],
        "dimension": {
            "Tid": {
                "category": {
                    "index": {
                        "2025M01": 0,
                        "2025M02": 1,
                        "2025M03": 2,
                    }
                }
            }
        },
        "value": [125.1, None, 125.4],
    }
    frame = _scb_extract_values(payload, table_id="TAB6596", frequency="monthly")
    assert frame["date"].tolist() == [
        pd.Timestamp("2025-01-01"), pd.Timestamp("2025-03-01")
    ]
    assert frame["value"].tolist() == [125.1, 125.4]


def test_scb_json_stat2_parser_maps_quarterly_periods():
    payload = {
        "id": ["Anvandningstyp", "ContentsCode", "Tid"],
        "size": [1, 1, 2],
        "dimension": {
            "Tid": {
                "category": {
                    "index": {"2026K1": 0, "2026K2": 1}
                }
            }
        },
        "value": [1634245, 1757889],
    }
    frame = _scb_extract_values(payload, table_id="TAB3102", frequency="quarterly")
    assert frame["date"].tolist() == [
        pd.Timestamp("2026-01-01"), pd.Timestamp("2026-04-01")
    ]
    assert frame["value"].tolist() == [1634245.0, 1757889.0]


def test_scb_json_stat2_parser_returns_empty_frame_for_all_missing_chunk():
    payload = {
        "id": ["ContentsCode", "Tid"],
        "size": [1, 2],
        "dimension": {
            "Tid": {
                "category": {
                    "index": {"1980M01": 0, "1980M02": 1}
                }
            }
        },
        "value": [None, None],
    }
    frame = _scb_extract_values(payload, table_id="TAB6596", frequency="monthly")
    assert frame.empty
    assert frame.columns.tolist() == ["date", "value"]


def test_scb_json_stat2_parser_rejects_truncated_period_selection():
    payload = {
        "id": ["ContentsCode", "Tid"],
        "size": [1, 1],
        "dimension": {
            "Tid": {
                "category": {
                    "index": {"2025M01": 0}
                }
            }
        },
        "value": [125.1],
    }
    with pytest.raises(ValueError, match="response period selection mismatch"):
        _scb_extract_values(
            payload,
            table_id="TAB6596",
            frequency="monthly",
            expected_time_codes=["2025M01", "2025M02"],
        )
