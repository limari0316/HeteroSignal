from __future__ import annotations

import pandas as pd
import pytest

from heterosignal.abs_data_api import normalize_abs_csv

SERIES = {
    "indicator": "unemployment_rate_sa",
    "unit": "percent",
    "frequency": "monthly",
    "source_url": "https://data.api.abs.gov.au/rest/data/example",
    "key": "M13.3.1599.20.AUS.M",
}


def test_normalizes_abs_sdmx_csv_to_common_schema():
    source = "TIME_PERIOD,OBS_VALUE\n2026-09,4.2\n2026-10,4.1\n"
    result = normalize_abs_csv(source, SERIES)
    assert len(result) == 2
    assert result.iloc[0]["country"] == "AUS"
    assert result.iloc[0]["indicator"] == "unemployment_rate_sa"
    assert result.iloc[0]["date"] == pd.Timestamp("2026-09-01")
    assert result.iloc[1]["value"] == pytest.approx(4.1)
    assert result.iloc[1]["unit"] == "percent"


def test_rejects_missing_required_columns():
    with pytest.raises(ValueError, match="missing columns"):
        normalize_abs_csv("PERIOD,VALUE\n2026-09,4.2\n", SERIES)


def test_rejects_empty_valid_observation_set():
    with pytest.raises(ValueError, match="No valid observations"):
        normalize_abs_csv("TIME_PERIOD,OBS_VALUE\nnot-a-date,not-a-number\n", SERIES)


def test_rejects_duplicate_periods():
    with pytest.raises(ValueError, match="Duplicate periods"):
        normalize_abs_csv("TIME_PERIOD,OBS_VALUE\n2026-09,4.2\n2026-09,4.3\n", SERIES)
