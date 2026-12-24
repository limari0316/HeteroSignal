"""Normalise the official Statbel quarterly unemployment HVD cube."""

from __future__ import annotations

from datetime import date
from typing import Any

import pandas as pd

SOURCE = "Statbel"
SOURCE_URL = "https://opendata-api.statbel.fgov.be/tf_hvd_lfs_unemployment"
TOTAL_CUBE_ID = 12


def quarter_start(year: int, quarter: str) -> date:
    if quarter not in {"Q1", "Q2", "Q3", "Q4"}:
        raise ValueError(f"Unsupported quarter: {quarter}")
    return date(int(year), (int(quarter[1]) - 1) * 3 + 1, 1)


def normalise_unemployment_rows(rows: list[dict[str, Any]]) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Keep only the national, all-sex, all-age quarterly unemployment-rate cube."""
    if not rows:
        raise ValueError("Statbel unemployment response is empty")
    selected = [
        row for row in rows
        if str(row.get("ID_CUBE")) == str(TOTAL_CUBE_ID)
        and row.get("CD_PROPERTY") == "MS_UNEMPMT_RATE"
        and row.get("CD_SEX") == "TOTAL"
        and row.get("CD_EMPMT_AGE") == "TOTAL"
        and row.get("CD_NUTS_LVL2") == "TOTAL"
        and row.get("CD_ISCED_2011") == "TOTAL"
    ]
    if not selected:
        raise ValueError("No national total unemployment observations found in Statbel cube 12")
    output = []
    seen = set()
    for row in selected:
        year = int(row["CD_YEAR"])
        quarter = str(row["CD_QUARTER"])
        if quarter == "TOTAL":
            continue
        period = f"{year}-{quarter}"
        if period in seen:
            raise ValueError(f"Duplicate Statbel unemployment period: {period}")
        seen.add(period)
        raw_value = float(row["MS_VALUE"])
        if not 0 <= raw_value <= 1:
            raise ValueError(f"Unemployment rate outside expected 0-1 scale: {raw_value}")
        output.append({
            "country": "BEL",
            "indicator": "ilo_unemployment_rate_15_74",
            "date": quarter_start(year, quarter).isoformat(),
            "period": period,
            "frequency": "quarterly",
            "value": raw_value * 100,
            "unit": "percent",
            "source": SOURCE,
            "source_url": SOURCE_URL,
            "source_cube": TOTAL_CUBE_ID,
            "population": "all sexes, ages 15-74, national total",
            "methodology": "ILO unemployment rate; Statbel HVD quarterly cube",
        })
    if not output:
        raise ValueError("Statbel cube 12 contained no quarterly observations")
    frame = pd.DataFrame(output).sort_values("date").reset_index(drop=True)
    metadata = {
        "dataset_name": "heterosignal_statbel_belgium_unemployment",
        "provider": SOURCE,
        "country": "BEL",
        "source_url": SOURCE_URL,
        "cube_id": TOTAL_CUBE_ID,
        "status": "official_source_extracted_not_merged_to_canonical_wdi_panel",
        "observation_count": len(frame),
        "first_period": frame.iloc[0]["period"],
        "last_period": frame.iloc[-1]["period"],
        "frequency": "quarterly",
        "unit": "percent",
        "population": "all sexes, ages 15-74, national total",
        "methodology": "MS_VALUE is supplied as a fraction and converted to percent by multiplying by 100.",
        "limitations": [
            "The HVD series begins in 2021 and is not a long historical series.",
            "The dataset remains separate from the canonical WDI panel pending integration checks.",
        ],
    }
    return frame, metadata
