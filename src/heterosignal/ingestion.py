"""Functions for loading source data into the HeteroSignal pipeline."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def load_csv(path: str | Path) -> pd.DataFrame:
    """Load a CSV file into a pandas DataFrame.

    The function deliberately does not silently clean or transform values.
    Source-specific transformations belong in later pipeline stages.
    """
    source_path = Path(path)

    if not source_path.exists():
        raise FileNotFoundError(f"Data source does not exist: {source_path}")

    if not source_path.is_file():
        raise ValueError(f"Data source is not a file: {source_path}")

    return pd.read_csv(source_path)
