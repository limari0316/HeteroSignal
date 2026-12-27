from __future__ import annotations

import pandas as pd
import pytest

from scripts.prepare_korea_national import parse_oecd_csv


def _source():
    return {
        "indicator": "unemployment_rate_monthly_sa_15plus_oecd",
        "frequency": "monthly",
        "unit": "percent",
        "index_base": "",
        "url": "https://sdmx.oecd.org/test",
        "aggregation": "published monthly rate",
        "minimum_rows": 2,
    }


def test_parse_oecd_csv_maps_months_and_preserves_provenance():
    body = (
        "REF_AREA,REF_AREA_LABEL,TIME_PERIOD,OBS_VALUE\n"
        "KOR,Korea,2025-01,3.1\n"
        "KOR,Korea,2025-02,3.2\n"
        "USA,United States,2025-02,4.0\n"
    )
    result = parse_oecd_csv(body, source=_source())
    assert result["country"].unique().tolist() == ["KOR"]
    assert result["date"].tolist() == [pd.Timestamp("2025-01-01"), pd.Timestamp("2025-02-01")]
    assert result["value"].tolist() == [3.1, 3.2]
    assert result["source_url"].unique().tolist() == ["https://sdmx.oecd.org/test"]
    assert result["frequency"].unique().tolist() == ["monthly"]


def test_parse_oecd_csv_rejects_duplicate_months():
    body = (
        "TIME_PERIOD,OBS_VALUE\n"
        "2025-01,3.1\n"
        "2025-01,3.2\n"
    )
    with pytest.raises(ValueError, match="duplicate dates"):
        parse_oecd_csv(body, source=_source())


def test_parse_oecd_csv_rejects_insufficient_coverage():
    body = "TIME_PERIOD,OBS_VALUE\n2025-01,3.1\n"
    with pytest.raises(ValueError, match="expected at least"):
        parse_oecd_csv(body, source=_source())
