"""Normalize selected RBA statistical-table XLSX series to HeteroSignal rows."""
from __future__ import annotations

from datetime import date, datetime
from typing import Iterable

import pandas as pd

COMMON_COLUMNS = [
    "country", "indicator", "date", "value", "unit", "frequency",
    "source", "source_url", "series_id", "series_title", "series_type",
]


def normalize_rba_rows(
    rows: Iterable[tuple],
    *,
    table_code: str,
    source_url: str,
    selected_series: dict[str, str],
) -> pd.DataFrame:
    """Read RBA's row-2..11 metadata and dated observations from a Data sheet."""
    materialized = [tuple(row) for row in rows]
    if len(materialized) < 11:
        raise ValueError("RBA worksheet is missing metadata rows")
    titles = materialized[1]
    descriptions = materialized[2]
    frequencies = materialized[3]
    types = materialized[4]
    units = materialized[5]
    sources = materialized[8]
    series_ids = materialized[10]
    positions = {}
    for idx, raw_id in enumerate(series_ids[1:], start=1):
        if raw_id in selected_series:
            positions[raw_id] = idx
    missing = set(selected_series) - set(positions)
    if missing:
        raise ValueError(f"Selected RBA series IDs not found: {sorted(missing)}")

    records = []
    for row in materialized[11:]:
        if not row or not isinstance(row[0], (date, datetime, pd.Timestamp)):
            continue
        period = pd.Timestamp(row[0]).to_period("M").to_timestamp()
        for series_id, indicator in selected_series.items():
            idx = positions[series_id]
            value = row[idx] if idx < len(row) else None
            if value is None or pd.isna(value):
                continue
            numeric = pd.to_numeric(value, errors="coerce")
            if pd.isna(numeric):
                continue
            records.append({
                "country": "AUS",
                "indicator": indicator,
                "date": period,
                "value": float(numeric),
                "unit": units[idx],
                "frequency": frequencies[idx],
                "source": "Reserve Bank of Australia",
                "source_url": source_url,
                "series_id": series_id,
                "series_title": titles[idx],
                "series_type": types[idx],
                "series_description": descriptions[idx],
                "table_code": table_code,
                "publication_date": str(materialized[9][idx]),
            })
    if not records:
        raise ValueError(f"No observations found for selected series in RBA table {table_code}")
    frame = pd.DataFrame(records)
    if frame.duplicated(["indicator", "date"]).any():
        raise ValueError("Duplicate RBA indicator/date observations")
    return frame.sort_values(["indicator", "date"]).reset_index(drop=True)
