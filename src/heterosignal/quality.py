"""Data quality diagnostics for heterogeneous economic datasets."""

from __future__ import annotations

import pandas as pd


def build_quality_report(data: pd.DataFrame) -> dict[str, object]:
    """Return a compact, JSON-friendly profile of a tabular dataset.

    The report is descriptive: it does not modify or silently discard records.
    """
    if not isinstance(data, pd.DataFrame):
        raise TypeError("data must be a pandas DataFrame")

    missing_by_column = {
        str(column): int(count)
        for column, count in data.isna().sum().items()
    }
    duplicate_rows = int(data.duplicated().sum())

    return {
        "row_count": int(len(data)),
        "column_count": int(len(data.columns)),
        "columns": [str(column) for column in data.columns],
        "missing_values_by_column": missing_by_column,
        "total_missing_values": int(data.isna().sum().sum()),
        "duplicate_rows": duplicate_rows,
    }
