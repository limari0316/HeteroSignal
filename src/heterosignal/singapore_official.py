"""Singapore Department of Statistics (SingStat) Table Builder adapters."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pandas as pd

SINGSTAT_API_BASE = "https://tablebuilder.singstat.gov.sg/api/table"
SOURCE = "Singapore Department of Statistics (SingStat Table Builder)"

TABLES = {
    "cpi_monthly": "M213751",
    "cpi_monthly_sa": "M213752",
    "cpi_yoy_monthly": "M213781",
    "unemployment_quarterly_sa": "M182342",
    "lfpr_annual": "M182201",
    "real_gdp_quarterly_sa": "M014812",
    "nominal_gdp_quarterly": "M014871",
}

COMMON_COLUMNS = [
    "country",
    "indicator",
    "date",
    "value",
    "unit",
    "source",
    "frequency",
    "index_base",
    "source_url",
    "series_variant",
    "period_definition",
    "seasonal_adjustment",
]


def _parse_period(key: str, frequency: str) -> pd.Timestamp:
    text = str(key).strip()
    if frequency == "monthly":
        try:
            return pd.to_datetime(text, format="%Y %b")
        except ValueError as exc:
            raise ValueError(f"Unexpected SingStat monthly period: {text!r}") from exc
    if frequency == "quarterly":
        match = re.fullmatch(r"(\d{4})\s+([1-4])Q", text)
        if not match:
            raise ValueError(f"Unexpected SingStat quarterly period: {text!r}")
        year, quarter = int(match.group(1)), int(match.group(2))
        month = (quarter - 1) * 3 + 1
        return pd.Timestamp(year=year, month=month, day=1)
    if frequency == "annual_end_june":
        if not re.fullmatch(r"\d{4}", text):
            raise ValueError(f"Unexpected SingStat annual period: {text!r}")
        return pd.Timestamp(year=int(text), month=6, day=30)
    raise ValueError(f"Unsupported SingStat frequency: {frequency!r}")


def _assert_continuous(frame: pd.DataFrame, frequency: str, label: str) -> None:
    start, end = frame["date"].min(), frame["date"].max()
    if frequency == "monthly":
        expected = list(pd.date_range(start, end, freq="MS"))
    elif frequency == "quarterly":
        expected = [start]
        while expected[-1] < end:
            expected.append(expected[-1] + pd.DateOffset(months=3))
    elif frequency == "annual_end_june":
        expected = [pd.Timestamp(year=y, month=6, day=30) for y in range(start.year, end.year + 1)]
    else:
        raise ValueError(f"Unsupported SingStat frequency: {frequency!r}")
    if frame["date"].tolist() != expected:
        raise ValueError(f"{label} has missing periods")


def normalize_singstat_table(
    payload: dict[str, Any],
    *,
    resource_id: str,
    indicator: str,
    frequency: str,
    unit: str,
    period_frequency: str,
    index_base: str | None,
    seasonal_adjustment: str,
) -> pd.DataFrame:
    """Convert one SingStat table's row/column JSON into long-form observations."""
    if payload.get("StatusCode") != 200:
        raise ValueError(f"SingStat API returned StatusCode={payload.get('StatusCode')}")
    data = payload.get("Data")
    if not isinstance(data, dict):
        raise ValueError("SingStat response has no Data object")
    rows = data.get("row", [])
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"SingStat table {resource_id} has no data rows")
    selected = [row for row in rows if str(row.get("seriesNo")) == "1"]
    if len(selected) != 1:
        raise ValueError(
            f"SingStat table {data.get('id')} expected one seriesNo=1 row; found {len(selected)}"
        )
    row = selected[0]
    records = []
    for column in row.get("columns", []):
        date = _parse_period(str(column.get("key")), period_frequency)
        value = pd.to_numeric(column.get("value"), errors="coerce")
        if pd.isna(value):
            raise ValueError(f"SingStat {data.get('id')} has a missing value at {column.get('key')!r}")
        records.append({
            "country": "SGP",
            "indicator": indicator,
            "date": date,
            "value": float(value),
            "unit": unit,
            "source": SOURCE,
            "frequency": frequency,
            "index_base": index_base,
            "source_url": f"{SINGSTAT_API_BASE}/tabledata/{data.get('id')}",
            "series_variant": str(row.get("rowText") or ""),
            "period_definition": period_frequency,
            "seasonal_adjustment": seasonal_adjustment,
        })
    if not records:
        raise ValueError(f"SingStat table {data.get('id')} returned no period columns")
    frame = pd.DataFrame.from_records(records, columns=COMMON_COLUMNS)
    frame["date"] = pd.to_datetime(frame["date"], errors="raise")
    frame["value"] = pd.to_numeric(frame["value"], errors="raise")
    frame = frame.sort_values("date").reset_index(drop=True)
    if frame["date"].duplicated().any():
        raise ValueError(f"SingStat table {data.get('id')} contains duplicate periods")
    if frame[["date", "value"]].isna().any().any():
        raise ValueError(f"SingStat table {data.get('id')} contains missing dates or values")
    _assert_continuous(frame, period_frequency, str(data.get("title") or data.get("id")))
    return frame


def normalize_singapore_cpi(payload: dict[str, Any], *, seasonally_adjusted: bool = False) -> pd.DataFrame:
    table_id = TABLES["cpi_monthly_sa" if seasonally_adjusted else "cpi_monthly"]
    return normalize_singstat_table(
        payload,
        resource_id=table_id,
        indicator="cpi_all_items_2024_100_sa" if seasonally_adjusted else "cpi_all_items_2024_100",
        frequency="monthly",
        unit="index_points",
        period_frequency="monthly",
        index_base="2024=100",
        seasonal_adjustment="seasonally_adjusted" if seasonally_adjusted else "not_seasonally_adjusted",
    )


def normalize_singapore_cpi_yoy(payload: dict[str, Any]) -> pd.DataFrame:
    return normalize_singstat_table(
        payload,
        resource_id=TABLES["cpi_yoy_monthly"],
        indicator="cpi_inflation_yoy_2024_base",
        frequency="monthly",
        unit="percent",
        period_frequency="monthly",
        index_base="2024=100",
        seasonal_adjustment="not_seasonally_adjusted",
    )


def normalize_singapore_unemployment(payload: dict[str, Any]) -> pd.DataFrame:
    return normalize_singstat_table(
        payload,
        resource_id=TABLES["unemployment_quarterly_sa"],
        indicator="unemployment_rate_quarterly_sa",
        frequency="quarterly",
        unit="percent",
        period_frequency="quarterly",
        index_base=None,
        seasonal_adjustment="seasonally_adjusted",
    )


def normalize_singapore_lfpr(payload: dict[str, Any]) -> pd.DataFrame:
    return normalize_singstat_table(
        payload,
        resource_id=TABLES["lfpr_annual"],
        indicator="resident_labour_force_participation_rate_15plus",
        frequency="annual",
        unit="percent",
        period_frequency="annual_end_june",
        index_base=None,
        seasonal_adjustment="not_stated",
    )


def normalize_singapore_gdp(payload: dict[str, Any], *, real: bool) -> pd.DataFrame:
    return normalize_singstat_table(
        payload,
        resource_id=TABLES["real_gdp_quarterly_sa"] if real else TABLES["nominal_gdp_quarterly"],
        indicator="real_gdp_chained_2015_dollars_sa" if real else "nominal_gdp_current_prices",
        frequency="quarterly",
        unit="SGD_million",
        period_frequency="quarterly",
        index_base="2015 chained dollars" if real else "current prices",
        seasonal_adjustment="seasonally_adjusted" if real else "not_stated",
    )


def write_singapore_dataset(frame: pd.DataFrame, path: str | Path) -> None:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output, index=False, date_format="%Y-%m-%d")
