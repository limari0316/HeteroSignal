"""Provider-neutral adapters for public statistical API catalogues and observations.

The adapters preserve provider identifiers and missing values. They do not infer
indicator equivalence or convert units without an explicit mapping.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any
import xml.etree.ElementTree as ET

import pandas as pd


CANONICAL_COLUMNS = [
    "country", "indicator", "date", "value", "unit", "source",
    "source_id", "source_series_id", "frequency", "period",
    "observation_status", "source_url", "raw_dimensions_json",
    "retrieved_at_utc",
]


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def extract_sdmx_dataflows(root: ET.Element) -> list[dict[str, str]]:
    """Extract dataflow identifiers and multilingual display names from SDMX-ML."""
    flows: list[dict[str, str]] = []
    for element in root.iter():
        if _local_name(element.tag) != "Dataflow":
            continue
        record = {
            "dataflow_id": element.attrib.get("id", ""),
            "agency_id": element.attrib.get("agencyID", ""),
            "version": element.attrib.get("version", ""),
            "name": "",
        }
        names = [
            (child.text or "").strip()
            for child in element.iter()
            if _local_name(child.tag) == "Name" and (child.text or "").strip()
        ]
        if names:
            record["name"] = names[0]
        if record["dataflow_id"]:
            flows.append(record)
    return flows


def extract_cbs_tables(payload: dict[str, Any]) -> pd.DataFrame:
    """Convert the CBS ODataCatalog Tables response into a searchable table."""
    rows = payload.get("value", [])
    if not isinstance(rows, list):
        raise ValueError("CBS catalog payload must contain a 'value' list")
    frame = pd.DataFrame(rows)
    if frame.empty:
        return pd.DataFrame(columns=["Identifier", "Title", "ShortDescription", "ApiUrl"])
    expected = ["Identifier", "Title", "ShortDescription", "ApiUrl"]
    for column in expected:
        if column not in frame:
            frame[column] = pd.NA
    return frame


def _period_to_date(value: Any) -> pd.Timestamp:
    """Convert common annual, quarterly, monthly or ISO dates to period start."""
    text = str(value).strip()
    if len(text) == 4 and text.isdigit():
        return pd.Timestamp(year=int(text), month=1, day=1)
    if len(text) == 6 and text[4] == "Q" and text[:4].isdigit():
        return pd.Period(text, freq="Q").start_time.normalize()
    if len(text) == 7 and text[4] == "-" and text[:4].isdigit():
        return pd.Period(text, freq="M").start_time.normalize()
    return pd.to_datetime(text, errors="raise").normalize()


def normalize_observations(
    frame: pd.DataFrame,
    *,
    country: str,
    indicator: str,
    unit: str,
    source: str,
    source_id: str,
    source_url: str,
    period_col: str = "TIME_PERIOD",
    value_col: str = "OBS_VALUE",
    frequency_col: str = "FREQ",
    status_col: str = "OBS_STATUS",
    series_id_col: str | None = None,
    dimension_columns: list[str] | None = None,
    retrieved_at_utc: str | None = None,
) -> pd.DataFrame:
    """Map a provider response to HeteroSignal's canonical long observation schema.

    Missing/suppressed observations are retained as null values and are never
    replaced by zero. Raw provider dimensions are retained as JSON for auditability.
    """
    required = {period_col, value_col}
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValueError(f"Missing provider columns: {', '.join(missing)}")

    dimensions = dimension_columns or [
        column for column in frame.columns
        if column not in {period_col, value_col, status_col}
    ]
    result = pd.DataFrame(index=frame.index)
    result["country"] = country
    result["indicator"] = indicator
    result["date"] = frame[period_col].map(_period_to_date).dt.date
    raw_values = frame[value_col].replace(r"^\\s*$", pd.NA, regex=True)
    result["value"] = pd.to_numeric(raw_values, errors="coerce")
    invalid = raw_values.notna() & result["value"].isna()
    if invalid.any():
        examples = raw_values[invalid].astype(str).head(3).tolist()
        raise ValueError(f"Non-numeric observation values encountered: {examples}")
    result["unit"] = unit
    result["source"] = source
    result["source_id"] = source_id
    result["source_series_id"] = (
        frame[series_id_col].astype("string") if series_id_col and series_id_col in frame
        else pd.NA
    )
    result["frequency"] = (
        frame[frequency_col].astype("string") if frequency_col in frame else pd.NA
    )
    result["period"] = frame[period_col].astype("string")
    result["observation_status"] = (
        frame[status_col].astype("string") if status_col in frame else pd.NA
    )
    result["source_url"] = source_url
    result["raw_dimensions_json"] = frame[dimensions].apply(
        lambda row: json.dumps(
            {key: None if pd.isna(value) else str(value) for key, value in row.items()},
            ensure_ascii=False,
            sort_keys=True,
        ),
        axis=1,
    ) if dimensions else "{}"
    result["retrieved_at_utc"] = retrieved_at_utc or datetime.now(timezone.utc).isoformat()
    return result[CANONICAL_COLUMNS].reset_index(drop=True)
