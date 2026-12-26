from __future__ import annotations

from scripts.prepare_germany_national import decode_jsonstat


def test_decode_eurostat_jsonstat_preserves_missing_periods_and_metadata():
    payload = {
        "id": ["freq", "unit", "geo", "time"],
        "size": [1, 1, 1, 3],
        "dimension": {
            "freq": {"category": {"index": {"M": 0}}},
            "unit": {"category": {"index": {"I25": 0}}},
            "geo": {"category": {"index": {"DE": 0}}},
            "time": {"category": {"index": {"2026-01": 0, "2026-02": 1, "2026-03": 2}}},
        },
        "value": {"0": 100.0, "2": 102.0},
    }
    source = {
        "indicator": "hicp_index_monthly_2025_100",
        "frequency": "monthly",
        "unit": "index_points",
        "index_base": "2025=100",
        "aggregation": "Published monthly all-items HICP index.",
        "url": "https://example.test/eurostat",
    }
    frame = decode_jsonstat(payload, source)
    assert len(frame) == 2
    assert frame["date"].dt.strftime("%Y-%m-%d").tolist() == ["2026-01-01", "2026-03-01"]
    assert frame["value"].tolist() == [100.0, 102.0]
    assert set(frame["country"]) == {"DEU"}
    assert set(frame["index_base"]) == {"2025=100"}


def test_decode_eurostat_jsonstat_quarterly_periods():
    payload = {
        "id": ["freq", "time"],
        "size": [1, 2],
        "dimension": {
            "freq": {"category": {"index": {"Q": 0}}},
            "time": {"category": {"index": {"2025-Q1": 0, "2025-Q2": 1}}},
        },
        "value": {"0": 123.4, "1": 124.5},
    }
    source = {
        "indicator": "real_gdp_quarterly_clv2020",
        "frequency": "quarterly",
        "unit": "million_euro",
        "index_base": "",
        "aggregation": "Published quarterly real GDP.",
        "url": "https://example.test/eurostat",
    }
    frame = decode_jsonstat(payload, source)
    assert frame["date"].dt.strftime("%Y-%m-%d").tolist() == ["2025-01-01", "2025-04-01"]
