"""Statbel Belgium CPI and health-index archive ingestion."""
from __future__ import annotations

import csv
import io
import zipfile
from datetime import date
from typing import Any

REQUIRED_COLUMNS = {
    "NM_YR", "NM_MTH", "MS_CPI_IDX", "MS_HLTH_WT", "MS_CPI_INFL",
    "MS_WT_CPI", "MS_HLTH_IDX", "_FREQ_", "NM_BASE_YR",
    "MS_WTHOUT_ENE_IDX", "MS_WITHOUT_PTRL_IDX", "MS_SMOOTH_IDX",
}
SOURCE_URL = (
    "https://statbel.fgov.be/sites/default/files/files/opendata/"
    "Consumptieprijsindex%20en%20gezondheidsindex/CPI%20All%20base%20years.zip"
)


def _number(value: str | None) -> float | None:
    if value is None or value.strip() in {"", "."}:
        return None
    cleaned = value.strip().replace(",", ".")
    if cleaned.endswith("%"):
        cleaned = cleaned[:-1].strip()
    return float(cleaned)


def parse_statbel_cpi_zip(payload: bytes) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Parse Statbel's pipe-delimited all-base-years TXT inside its ZIP archive.

    The base year is retained on every observation; different index bases are
    never concatenated into a single series.
    """
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        candidates = [
            name for name in archive.namelist()
            if name.lower().endswith(".txt") and "cpi all base years" in name.lower()
        ]
        if len(candidates) != 1:
            raise ValueError(f"Expected one 'CPI All base years' TXT file; found {len(candidates)}")
        raw = archive.read(candidates[0]).decode("utf-8-sig")

    reader = csv.DictReader(io.StringIO(raw), delimiter="|")
    columns = set(reader.fieldnames or [])
    missing = REQUIRED_COLUMNS - columns
    if missing:
        raise ValueError(f"Statbel CPI file is missing required columns: {sorted(missing)}")

    rows: list[dict[str, Any]] = []
    seen: set[tuple[int, int, int]] = set()
    for line_number, source in enumerate(reader, start=2):
        year = int(source["NM_YR"])
        month = int(source["NM_MTH"])
        base_year = int(source["NM_BASE_YR"])
        if not 1 <= month <= 12:
            raise ValueError(f"Invalid month {month} at source line {line_number}")
        date(year, month, 1)
        key = (year, month, base_year)
        if key in seen:
            raise ValueError(f"Duplicate year/month/base-year observation: {key}")
        seen.add(key)
        rows.append({
            "country": "BEL",
            "date": f"{year:04d}-{month:02d}-01",
            "year": year,
            "month": month,
            "base_year": base_year,
            "cpi_index": _number(source["MS_CPI_IDX"]),
            "cpi_inflation": _number(source["MS_CPI_INFL"]),
            "cpi_weight": _number(source["MS_WT_CPI"]),
            "health_weight": _number(source["MS_HLTH_WT"]),
            "health_index": _number(source["MS_HLTH_IDX"]),
            "frequency": source["_FREQ_"].strip() or None,
            "index_without_energy": _number(source["MS_WTHOUT_ENE_IDX"]),
            "index_without_petroleum": _number(source["MS_WITHOUT_PTRL_IDX"]),
            "health_index_moving_average": _number(source["MS_SMOOTH_IDX"]),
            "source": "Statbel",
            "source_url": SOURCE_URL,
            "source_file": candidates[0],
        })

    if not rows:
        raise ValueError("Statbel CPI archive contains no observations")
    rows.sort(key=lambda row: (row["date"], row["base_year"]))
    metadata = {
        "dataset_name": "heterosignal_statbel_belgium_cpi_health_index",
        "provider": "Statbel",
        "country": "BEL",
        "source_url": SOURCE_URL,
        "source_file": candidates[0],
        "frequency": "monthly",
        "observation_count": len(rows),
        "first_date": rows[0]["date"],
        "last_date": rows[-1]["date"],
        "base_years": sorted({row["base_year"] for row in rows}),
        "years_covered": sorted({row["year"] for row in rows}),
        "measures": [
            "cpi_index", "cpi_inflation", "health_index",
            "health_index_moving_average", "index_without_energy",
            "index_without_petroleum",
        ],
        "methodology_note": (
            "Observations are preserved by published base year. "
            "Do not combine index levels across different base years. "
            "Null source values remain null."
        ),
    }
    return rows, metadata
