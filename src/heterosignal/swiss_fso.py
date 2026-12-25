"""Loader for Swiss FSO CPI indexation tables.

The full source contains multiple index bases. This adapter requires one
explicit base so that downstream feature integration never averages or mixes
incompatible index series.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

DEFAULT_INDEX_BASE = "2020-12-01"
REQUIRED_COLUMNS = {
    "country", "provider", "source_url", "frequency", "period",
    "index_base", "index_value", "unit",
}


def load_swiss_fso_cpi(
    path: str | Path,
    *,
    index_base: str = DEFAULT_INDEX_BASE,
) -> pd.DataFrame:
    """Load one Swiss CPI index base as standard HeteroSignal observations.

    Returns the common columns (country, indicator, date, value, unit, source)
    plus index_base, frequency, and source_url for provenance. A base must be
    selected explicitly; no cross-base stitching or inflation calculation is
    performed.
    """
    frame = pd.read_csv(path)
    missing = REQUIRED_COLUMNS.difference(frame.columns)
    if missing:
        raise ValueError(f"Swiss FSO CPI input is missing columns: {sorted(missing)}")
    if frame.empty:
        raise ValueError("Swiss FSO CPI input contains no observations")

    selected = frame.loc[
        (frame["frequency"] == "monthly") & (frame["index_base"] == index_base)
    ].copy()
    if selected.empty:
        available = sorted(frame.loc[frame["frequency"] == "monthly", "index_base"].dropna().unique())
        raise ValueError(
            f"No monthly observations for index_base={index_base!r}; "
            f"available bases: {available}"
        )

    selected["date"] = pd.to_datetime(selected["period"], errors="raise")
    selected["value"] = pd.to_numeric(selected["index_value"], errors="raise")
    selected["indicator"] = f"cpi_index_{index_base[:7].replace('-', '_')}"
    selected["source"] = selected["provider"]
    selected["unit"] = "index_points"
    selected["frequency"] = "monthly"

    result = selected[
        [
            "country", "indicator", "date", "value", "unit", "source",
            "index_base", "frequency", "source_url",
        ]
    ].sort_values(["country", "date"]).reset_index(drop=True)

    if result[["country", "date", "value", "index_base"]].isna().any().any():
        raise ValueError("Swiss FSO CPI observations contain missing key/value fields")
    if result.duplicated(["country", "indicator", "date"]).any():
        raise ValueError("Duplicate Swiss FSO CPI observations for the selected base")
    return result
