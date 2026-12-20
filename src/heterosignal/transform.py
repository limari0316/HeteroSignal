"""Non-destructive transformations for economic observation tables."""

from __future__ import annotations

import pandas as pd

REQUIRED_OBSERVATION_COLUMNS = [
    "country",
    "indicator",
    "date",
    "value",
    "unit",
    "source",
]


def standardise_observations(data: pd.DataFrame) -> pd.DataFrame:
    """Return a standardised copy of an economic observations table.

    Column names and text fields are trimmed; dates and values are parsed.
    Rows are not silently dropped, imputed, or deduplicated.
    """
    if not isinstance(data, pd.DataFrame):
        raise TypeError("data must be a pandas DataFrame")

    result = data.copy()
    result.columns = [str(column).strip().lower() for column in result.columns]

    if len(set(result.columns)) != len(result.columns):
        raise ValueError("Column names must be unique after standardisation")

    missing = sorted(set(REQUIRED_OBSERVATION_COLUMNS) - set(result.columns))
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")

    for column in ("country", "indicator", "unit", "source"):
        result[column] = result[column].astype("string").str.strip()

    result["date"] = pd.to_datetime(result["date"], errors="raise").dt.date
    result["value"] = pd.to_numeric(result["value"], errors="raise")

    if result[["country", "indicator", "unit", "source"]].isna().any().any():
        raise ValueError("Text dimensions must not contain missing values")

    if result[["country", "indicator", "unit", "source"]].eq("").any().any():
        raise ValueError("Text dimensions must not contain empty strings")

    if result["value"].isna().any():
        raise ValueError("Numeric values must not contain missing values")

    return result
