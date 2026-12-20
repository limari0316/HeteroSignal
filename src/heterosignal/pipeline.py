"""Small orchestration layer for the initial tabular data workflow."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from heterosignal.ingestion import load_csv
from heterosignal.quality import build_quality_report
from heterosignal.transform import standardise_observations


def run_csv_pipeline(path: str | Path) -> tuple[pd.DataFrame, dict[str, object]]:
    """Load a CSV, profile its raw quality, and standardise its observations.

    The quality report describes the raw input so that cleaning decisions
    remain auditable. The returned DataFrame is a transformed copy.
    """
    raw_data = load_csv(path)
    quality_report = build_quality_report(raw_data)
    standardised_data = standardise_observations(raw_data)
    return standardised_data, quality_report
