"""Normalise Statbel's official quarterly unemployment cube 10.

Cube 10 reports quarterly unemployment rates with sex and age breakdowns.
It does not represent a single all-population aggregate series.
"""
from __future__ import annotations

from datetime import date
from typing import Any

import pandas as pd

SOURCE = "Statbel"
SOURCE_URL = "https://opendata-api.statbel.fgov.be/tf_hvd_lfs_unemployment"
QUARTERLY_BREAKDOWN_CUBE_ID = 10


def quarter_start(year: int, quarter: str) -> date:
    if quarter not in {"Q1", "Q2", "Q3", "Q4"}:
        raise ValueError(f"Unsupported quarter: {quarter}")
    return date(int(year), (int(quarter[1]) - 1) * 3 + 1, 1)


def normalise_unemployment_rows(rows: list[dict[str, Any]]) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Keep national quarterly unemployment rates by sex and age from cube 10."""
    if not rows:
        raise ValueError("Statbel unemployment response is empty")

    selected = [
        row for row in rows
        if str(row.get("ID_CUBE")) == str(QUARTERLY_BREAKDOWN_CUBE_ID)
        and row.get("CD_PROPERTY") == "MS_UNEMPMT_RATE"
        and row.get("CD_NUTS_LVL2", "TOTAL") == "TOTAL"
        and row.get("CD_ISCED_2011", "TOTAL") == "TOTAL"
        and str(row.get("CD_QUARTER")) in {"Q1", "Q2", "Q3", "Q4"}
    ]
    if not selected:
        raise ValueError("No national quarterly unemployment observations found in Statbel cube 10")

    output: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()
    for row in selected:
        year = int(row["CD_YEAR"])
        quarter = str(row["CD_QUARTER"])
        sex = str(row["CD_SEX"])
        age_group = str(row["CD_EMPMT_AGE"])
        period = f"{year}-{quarter}"
        key = (period, sex, age_group)
        if key in seen:
            raise ValueError(f"Duplicate Statbel unemployment observation: {key}")
        seen.add(key)

        raw_value = float(row["MS_VALUE"])
        if not 0 <= raw_value <= 1:
            raise ValueError(f"Unemployment rate outside expected 0-1 scale: {raw_value}")

        output.append({
            "country": "BEL",
            "indicator": "ilo_unemployment_rate_15_74",
            "date": quarter_start(year, quarter).isoformat(),
            "period": period,
            "frequency": "quarterly",
            "sex": sex,
            "age_group": age_group,
            "value": raw_value * 100,
            "unit": "percent",
            "source": SOURCE,
            "source_url": SOURCE_URL,
            "source_cube": QUARTERLY_BREAKDOWN_CUBE_ID,
            "population": "people aged 15-74; breakdown by sex and age group",
            "methodology": "Statbel HVD quarterly unemployment rate; MS_VALUE fraction converted to percent.",
        })

    frame = pd.DataFrame(output).sort_values(
        ["date", "sex", "age_group"]
    ).reset_index(drop=True)
    metadata = {
        "dataset_name": "heterosignal_statbel_belgium_unemployment",
        "provider": SOURCE,
        "country": "BEL",
        "source_url": SOURCE_URL,
        "cube_id": QUARTERLY_BREAKDOWN_CUBE_ID,
        "cube_definition": "Quarterly unemployment rate by sex and age",
        "status": "official_source_extracted_not_merged_to_canonical_wdi_panel",
        "observation_count": len(frame),
        "first_period": frame.iloc[0]["period"],
        "last_period": frame.iloc[-1]["period"],
        "frequency": "quarterly",
        "unit": "percent",
        "sex_categories": sorted(frame["sex"].unique().tolist()),
        "age_categories": sorted(frame["age_group"].unique().tolist()),
        "methodology": "MS_VALUE is supplied as a fraction and converted to percent by multiplying by 100.",
        "limitations": [
            "This is a breakdown cube, not a single all-population unemployment-rate series.",
            "The HVD series begins in 2021 and is not a long historical series.",
            "The dataset remains separate from the canonical WDI panel pending integration checks.",
        ],
    }
    return frame, metadata
