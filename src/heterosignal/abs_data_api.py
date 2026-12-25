"""Normalization helpers for Australian Bureau of Statistics SDMX-CSV data."""
from __future__ import annotations

from io import StringIO

import pandas as pd


def normalize_abs_csv(text: str, series: dict) -> pd.DataFrame:
    """Convert an ABS SDMX-CSV response to the project's long observation shape."""
    frame = pd.read_csv(StringIO(text))
    required = {"TIME_PERIOD", "OBS_VALUE"}
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"ABS response missing columns: {sorted(missing)}")
    frame = frame.loc[:, ["TIME_PERIOD", "OBS_VALUE"]].copy()
    frame["date"] = pd.to_datetime(frame["TIME_PERIOD"], errors="coerce")
    frame["value"] = pd.to_numeric(frame["OBS_VALUE"], errors="coerce")
    frame = frame.dropna(subset=["date", "value"])
    if frame.empty:
        raise ValueError(f"No valid observations returned for {series['indicator']}")
    if frame["date"].duplicated().any():
        raise ValueError(f"Duplicate periods returned for {series['indicator']}")
    frame["country"] = "AUS"
    frame["indicator"] = series["indicator"]
    frame["unit"] = series["unit"]
    frame["frequency"] = series["frequency"]
    frame["source"] = "Australian Bureau of Statistics"
    frame["source_url"] = series["source_url"]
    frame["series_key"] = series["key"]
    return frame[[
        "country", "indicator", "date", "value", "unit", "frequency",
        "source", "source_url", "series_key",
    ]].sort_values("date").reset_index(drop=True)
