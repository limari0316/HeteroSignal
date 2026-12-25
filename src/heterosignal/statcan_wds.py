"""Statistics Canada WDS full-table CSV adapters for Canada macroeconomic indicators."""
from __future__ import annotations

import csv
import io
import zipfile
from pathlib import Path
from typing import Iterable

import pandas as pd

WDS_CSV_URL = "https://www150.statcan.gc.ca/t1/wds/rest/getFullTableDownloadCSV/{pid}/en"
TABLES = {
    "cpi": {"pid": "18100004", "table": "18-10-0004-01"},
    "labour": {"pid": "14100287", "table": "14-10-0287-01"},
    "gdp": {"pid": "36100104", "table": "36-10-0104-01"},
}
PROVIDER = "Statistics Canada"

COMMON_COLUMNS = [
    "country", "indicator", "date", "value", "unit", "source",
    "frequency", "index_base", "source_url",
]


def _selected(row: dict[str, str], dataset: str) -> bool:
    if row.get("GEO") != "Canada":
        return False
    if dataset == "cpi":
        return row.get("Products and product groups") == "All-items"
    if dataset == "labour":
        return (
            row.get("Labour force characteristics") == "Unemployment rate"
            and row.get("Gender") == "Total - Gender"
            and row.get("Age group") == "15 years and over"
            and row.get("Statistics") == "Estimate"
            and row.get("Data type") == "Seasonally adjusted"
        )
    if dataset == "gdp":
        return (
            row.get("Prices") == "Chained (2017) dollars"
            and row.get("Seasonal adjustment") == "Seasonally adjusted at annual rates"
            and row.get("Estimates") == "Gross domestic product at market prices"
        )
    raise ValueError(f"Unknown Statistics Canada dataset: {dataset}")


def normalize_statcan_rows(rows: Iterable[dict[str, str]], dataset: str) -> pd.DataFrame:
    """Filter one official table to a single national series and standardize columns."""
    if dataset not in TABLES:
        raise ValueError(f"Unknown Statistics Canada dataset: {dataset}")
    records = []
    for row in rows:
        if not _selected(row, dataset):
            continue
        period = str(row.get("REF_DATE", "")).strip()
        value = str(row.get("VALUE", "")).strip()
        if not period or not value:
            continue
        date = pd.to_datetime(period, format="%Y-%m", errors="raise")
        numeric_value = pd.to_numeric(value, errors="raise")
        if dataset == "cpi":
            indicator, unit, frequency = "cpi_all_items_2002_100", "index_points", "monthly"
        elif dataset == "labour":
            indicator, unit, frequency = "unemployment_rate_sa", "percent", "monthly"
        else:
            if date.month not in (1, 4, 7, 10):
                raise ValueError(f"Unexpected GDP quarter start: {period}")
            indicator, unit, frequency = (
                "real_gdp_chained_2017_sa_annual_rate",
                "million_2017_cad",
                "quarterly",
            )
        records.append({
            "country": "CAN",
            "indicator": indicator,
            "date": date,
            "value": float(numeric_value),
            "unit": unit,
            "source": PROVIDER,
            "frequency": frequency,
            "index_base": "2002=100" if dataset == "cpi" else None,
            "source_url": WDS_CSV_URL.format(pid=TABLES[dataset]["pid"]),
        })
    if not records:
        raise ValueError(f"No national observations matched the {dataset} filters")
    result = pd.DataFrame.from_records(records, columns=COMMON_COLUMNS)
    result = result.sort_values("date").reset_index(drop=True)
    if result["date"].duplicated().any():
        raise ValueError(f"{dataset} series contains duplicate periods")
    if result[["date", "value"]].isna().any().any():
        raise ValueError(f"{dataset} series contains missing dates or values")
    if dataset == "cpi" and (result["value"] <= 0).any():
        raise ValueError("CPI index values must be positive")
    return result


def normalize_statcan_zip(archive_bytes: bytes, dataset: str) -> pd.DataFrame:
    """Read the data CSV from a Statistics Canada full-table ZIP and normalize it."""
    if dataset not in TABLES:
        raise ValueError(f"Unknown Statistics Canada dataset: {dataset}")
    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
        candidates = [
            name for name in archive.namelist()
            if name.lower().endswith(".csv") and "metadata" not in name.lower()
        ]
        if len(candidates) != 1:
            raise ValueError(f"Expected one data CSV in {dataset} archive, found {len(candidates)}")
        with archive.open(candidates[0]) as raw:
            text = io.TextIOWrapper(raw, encoding="utf-8-sig", newline="")
            return normalize_statcan_rows(csv.DictReader(text), dataset)


def write_statcan_dataset(frame: pd.DataFrame, output_path: str | Path) -> None:
    """Write the normalized dataset using ISO month-start dates."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, date_format="%Y-%m-%d")
