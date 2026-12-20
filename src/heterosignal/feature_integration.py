"""Temporal integration of quantitative observations and text-derived signals.

The module aligns both sources at an explicitly selected monthly or annual grain.
It does not infer geography: documents without a country field are rejected.
"""

from __future__ import annotations

import pandas as pd

from heterosignal.text_signals import extract_text_signals

OBSERVATION_COLUMNS = ("country", "indicator", "date", "value")
DOCUMENT_COLUMNS = ("country", "published_at", "document_id", "text")


def build_integrated_features(
    observations: pd.DataFrame,
    documents: pd.DataFrame,
    *,
    frequency: str = "monthly",
) -> pd.DataFrame:
    """Create one country-period row with numeric indicators and text features.

    ``frequency`` must be ``monthly`` or ``annual``. Both sources are
    aggregated to the same explicit grain before joining; this matters because
    annual observations dated 1 January must not be mistaken for monthly data.
    Missing source-period combinations remain missing (NaN).
    """
    if frequency not in {"monthly", "annual"}:
        raise ValueError("frequency must be monthly or annual")
    if not isinstance(observations, pd.DataFrame) or not isinstance(documents, pd.DataFrame):
        raise TypeError("observations and documents must be pandas DataFrames")
    missing_observations = set(OBSERVATION_COLUMNS) - set(observations.columns)
    missing_documents = set(DOCUMENT_COLUMNS) - set(documents.columns)
    if missing_observations:
        raise ValueError(f"Observations missing columns: {sorted(missing_observations)}")
    if missing_documents:
        raise ValueError(f"Documents missing columns: {sorted(missing_documents)}")
    if observations.empty or documents.empty:
        raise ValueError("Both input tables must contain at least one row")

    numeric = observations[list(OBSERVATION_COLUMNS)].copy()
    numeric["date"] = pd.to_datetime(numeric["date"], errors="raise")
    numeric["value"] = pd.to_numeric(numeric["value"], errors="raise")
    if numeric[["country", "indicator"]].isna().any().any():
        raise ValueError("Country and indicator keys cannot be missing")
    period_code = "M" if frequency == "monthly" else "Y"
    numeric["period"] = numeric["date"].dt.to_period(period_code).astype(str)
    numeric_periodic = (
        numeric.groupby(["country", "period", "indicator"], as_index=False)["value"]
        .mean()
        .pivot(index=["country", "period"], columns="indicator", values="value")
        .reset_index()
    )
    numeric_periodic.columns.name = None

    text = documents[list(DOCUMENT_COLUMNS)].copy()
    text["published_at"] = pd.to_datetime(text["published_at"], errors="raise")
    if text[["country", "document_id"]].isna().any().any():
        raise ValueError("Document country and ID cannot be missing")
    text["period"] = text["published_at"].dt.to_period(period_code).astype(str)
    signals = extract_text_signals(text[["document_id", "text"]])
    text_features = pd.concat(
        [text[["country", "period"]].reset_index(drop=True), signals.reset_index(drop=True)],
        axis=1,
    )
    score_columns = [
        column for column in signals.columns
        if column not in {"document_id", "matched_terms", "signal_count"}
    ]
    text_periodic = (
        text_features.groupby(["country", "period"], as_index=False)[score_columns]
        .mean()
    )
    counts = (
        text_features.groupby(["country", "period"], as_index=False)
        .size()
        .rename(columns={"size": "document_count"})
    )
    text_periodic = text_periodic.merge(counts, on=["country", "period"], validate="one_to_one")

    return numeric_periodic.merge(
        text_periodic,
        on=["country", "period"],
        how="outer",
        validate="one_to_one",
        indicator="source_coverage",
    ).sort_values(["country", "period"]).reset_index(drop=True)
