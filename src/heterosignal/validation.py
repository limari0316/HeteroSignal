"""Basic validation helpers for incoming tabular economic data."""

from __future__ import annotations

import pandas as pd


def validate_required_columns(
    data: pd.DataFrame,
    required_columns: list[str],
) -> None:
    """Raise ValueError when one or more required columns are absent.

    Parameters
    ----------
    data:
        Input table to validate.
    required_columns:
        Column names that must be present.

    Raises
    ------
    ValueError
        If any required column is missing.
    """
    missing_columns = sorted(set(required_columns) - set(data.columns))

    if missing_columns:
        missing = ", ".join(missing_columns)
        raise ValueError(f"Missing required columns: {missing}")


def validate_non_empty(data: pd.DataFrame) -> None:
    """Raise ValueError when the input table has no rows or columns."""
    if data.empty:
        raise ValueError("Input data must contain at least one row and one column.")
