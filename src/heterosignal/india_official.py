"""MoSPI official CPI, PLFS and National Accounts adapters for India."""
from __future__ import annotations

from pathlib import Path
import re
from typing import Any

import pandas as pd

CPI_API_URL = "https://api.mospi.gov.in/api/cpi/getCPIData"
PLFS_API_URL = "https://api.mospi.gov.in/api/plfs/getData"
NAS_API_URL = "https://api.mospi.gov.in/api/nas/getNASData"

CPI_SOURCE = "Ministry of Statistics and Programme Implementation (MoSPI), eSankhyiki"
PLFS_SOURCE = "MoSPI, Periodic Labour Force Survey (PLFS)"
NAS_SOURCE = "MoSPI, National Accounts Statistics (NAS)"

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

MONTHS = {
    "January": 1,
    "February": 2,
    "March": 3,
    "April": 4,
    "May": 5,
    "June": 6,
    "July": 7,
    "August": 8,
    "September": 9,
    "October": 10,
    "November": 11,
    "December": 12,
}


def _frame(records: list[dict[str, Any]], label: str) -> pd.DataFrame:
    if not records:
        raise ValueError(f"No observations extracted for {label}")
    frame = pd.DataFrame.from_records(records, columns=COMMON_COLUMNS)
    frame["date"] = pd.to_datetime(frame["date"], errors="raise")
    frame["value"] = pd.to_numeric(frame["value"], errors="raise")
    frame = frame.sort_values("date").reset_index(drop=True)
    if frame["date"].duplicated().any():
        raise ValueError(f"{label} contains duplicate periods")
    if frame[["date", "value"]].isna().any().any():
        raise ValueError(f"{label} contains missing dates or values")
    return frame


def _assert_monthly_continuity(frame: pd.DataFrame, label: str) -> None:
    expected = pd.date_range(frame["date"].min(), frame["date"].max(), freq="MS")
    if not frame["date"].reset_index(drop=True).equals(pd.Series(expected, name="date")):
        raise ValueError(f"{label} has missing monthly periods")


def _assert_quarterly_continuity(frame: pd.DataFrame, label: str) -> None:
    expected = [frame["date"].min()]
    while expected[-1] < frame["date"].max():
        expected.append(expected[-1] + pd.DateOffset(months=3))
    if frame["date"].tolist() != expected:
        raise ValueError(f"{label} has missing quarterly periods")


def normalize_india_cpi(
    back_pages: list[dict[str, Any]],
    current_pages: list[dict[str, Any]],
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Normalize 2024-base All-India Combined CPI index and derive YoY inflation."""
    rows: list[dict[str, Any]] = []
    for series_name, pages in (("Back", back_pages), ("Current", current_pages)):
        if not pages:
            raise ValueError(f"India CPI {series_name} series is empty")
        for payload in pages:
            if payload.get("msg") != "Data fetched successfully":
                raise ValueError(f"India CPI {series_name} API response is not successful")
            for row in payload.get("data", []):
                if (
                    row.get("state") != "All India"
                    or row.get("sector") != "Combined"
                    or row.get("division") != "CPI (General)"
                    or row.get("series") != series_name
                    or row.get("base_year") != "2024"
                ):
                    raise ValueError("India CPI response contains an unexpected scope or base")
                month = MONTHS.get(str(row.get("month")))
                if month is None:
                    raise ValueError(f"Unknown India CPI month: {row.get('month')!r}")
                date = pd.Timestamp(year=int(row["year"]), month=month, day=1)
                index_value = pd.to_numeric(row.get("index"), errors="coerce")
                if pd.isna(index_value):
                    raise ValueError(f"India CPI index is missing for {date:%Y-%m}")
                rows.append({
                    "date": date,
                    "index": float(index_value),
                    "api_inflation": pd.to_numeric(row.get("inflation"), errors="coerce"),
                    "series_variant": series_name,
                })

    raw = pd.DataFrame(rows).sort_values("date").reset_index(drop=True)
    if raw["date"].duplicated().any():
        raise ValueError("India CPI back/current series contain overlapping months")
    if (raw["index"] <= 0).any():
        raise ValueError("India CPI index values must be positive")

    index_records = []
    for row in raw.itertuples(index=False):
        index_records.append({
            "country": "IND",
            "indicator": "cpi_all_items_2024_100",
            "date": row.date,
            "value": row.index,
            "unit": "index_points",
            "source": CPI_SOURCE,
            "frequency": "monthly",
            "index_base": "2024=100",
            "source_url": CPI_API_URL,
            "series_variant": row.series_variant,
            "period_definition": "calendar_month",
            "seasonal_adjustment": "not_stated",
        })
    index_frame = _frame(index_records, "India CPI index")
    _assert_monthly_continuity(index_frame, "India CPI index")

    raw["inflation_derived"] = (raw["index"] / raw["index"].shift(12) - 1.0) * 100.0
    derived_records = []
    for row in raw.dropna(subset=["inflation_derived"]).itertuples(index=False):
        derived_records.append({
            "country": "IND",
            "indicator": "cpi_inflation_yoy_derived_from_index",
            "date": row.date,
            "value": float(row.inflation_derived),
            "unit": "percent",
            "source": f"{CPI_SOURCE} (YoY calculated from published index)",
            "frequency": "monthly",
            "index_base": "2024=100",
            "source_url": CPI_API_URL,
            "series_variant": row.series_variant,
            "period_definition": "year_over_year_change",
            "seasonal_adjustment": "not_stated",
        })
    inflation_frame = _frame(derived_records, "India CPI derived inflation")
    _assert_monthly_continuity(inflation_frame, "India CPI derived inflation")

    comparison = raw.dropna(subset=["api_inflation", "inflation_derived"])
    max_abs_difference = (
        float((comparison["api_inflation"] - comparison["inflation_derived"]).abs().max())
        if not comparison.empty else None
    )
    if max_abs_difference is None or max_abs_difference > 0.20:
        raise ValueError("Derived CPI inflation does not reconcile with MoSPI API values")

    metadata = {
        "base_year": "2024=100",
        "back_series_observations": int((raw["series_variant"] == "Back").sum()),
        "current_series_observations": int((raw["series_variant"] == "Current").sum()),
        "index_observations": len(index_frame),
        "index_first_date": index_frame["date"].min().strftime("%Y-%m-%d"),
        "index_last_date": index_frame["date"].max().strftime("%Y-%m-%d"),
        "official_api_inflation_nulls": int(raw["api_inflation"].isna().sum()),
        "derived_inflation_observations": len(inflation_frame),
        "derived_inflation_first_date": inflation_frame["date"].min().strftime("%Y-%m-%d"),
        "derived_inflation_last_date": inflation_frame["date"].max().strftime("%Y-%m-%d"),
        "max_abs_difference_vs_official_api_inflation_pp": max_abs_difference,
        "inflation_method": "100 * (CPI index[t] / CPI index[t-12] - 1); derived where API inflation field is absent",
    }
    return index_frame, inflation_frame, metadata


def normalize_india_plfs(payload: dict[str, Any]) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Extract national annual unemployment rate, age 15+, usual status PS+SS."""
    if payload.get("msg") != "Data fetched successfully":
        raise ValueError("India PLFS API response is not successful")
    rows = payload.get("data", [])
    selected = [
        row for row in rows
        if row.get("state") == "All India"
        and row.get("gender") == "person"
        and row.get("sector") == "rural + urban"
        and row.get("AgeGroup") == "15 years and above"
        and row.get("weekly_status") == "PS+SS"
        and row.get("religion") == "all"
        and row.get("socialGroup") == "all"
        and row.get("General_Education") == "all"
        and row.get("indicator") == "UR (Unemployment Rate, in per cent)"
        and row.get("frequency") == "Annually"
        and row.get("year_type") == "Agriculture Year"
    ]
    records = []
    for row in selected:
        year_text = str(row.get("year", ""))
        if len(year_text) != 7 or year_text[4] != "-":
            raise ValueError(f"Unexpected PLFS agriculture-year label: {year_text!r}")
        start_year = int(year_text[:4])
        records.append({
            "country": "IND",
            "indicator": "unemployment_rate_plfs_usual_status_15plus",
            "date": pd.Timestamp(year=start_year, month=7, day=1),
            "value": float(pd.to_numeric(row["value"], errors="raise")),
            "unit": "percent",
            "source": PLFS_SOURCE,
            "frequency": "annual",
            "index_base": None,
            "source_url": PLFS_API_URL,
            "series_variant": "PS+SS",
            "period_definition": "agriculture_year_july_to_june",
            "seasonal_adjustment": "not_stated",
        })
    frame = _frame(records, "India PLFS unemployment")
    expected = pd.date_range(frame["date"].min(), frame["date"].max(), freq="YS-JUL")
    if not frame["date"].reset_index(drop=True).equals(pd.Series(expected, name="date")):
        raise ValueError("India PLFS annual series has missing agriculture years")
    if not frame["value"].between(0, 100).all():
        raise ValueError("India PLFS unemployment rate is outside 0-100 percent")
    metadata = {
        "observations": len(frame),
        "first_date": frame["date"].min().strftime("%Y-%m-%d"),
        "last_date": frame["date"].max().strftime("%Y-%m-%d"),
        "definition": "All India, person, rural+urban, age 15+, usual status principal+subsidiary (PS+SS), all education/social/religion groups",
        "year_type": "Agriculture Year (July-June)",
        "note": "This is the pre-2025 July-June annual usual-status (PS+SS) series; keep it separate from the calendar-year and monthly CWS series introduced under the revised PLFS design.",
    }
    return frame, metadata


def _fiscal_quarter_start(year_label: str, quarter_label: str) -> pd.Timestamp:
    if len(year_label) != 7 or year_label[4] != "-":
        raise ValueError(f"Unexpected India fiscal-year label: {year_label!r}")
    start_year = int(year_label[:4])
    if quarter_label not in {"Q1", "Q2", "Q3", "Q4"}:
        raise ValueError(f"Unexpected India GDP quarter: {quarter_label!r}")
    quarter = int(quarter_label[-1])
    months = {1: (start_year, 4), 2: (start_year, 7), 3: (start_year, 10), 4: (start_year + 1, 1)}
    year, month = months[quarter]
    return pd.Timestamp(year=year, month=month, day=1)


def normalize_india_nas(payload: dict[str, Any]) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Extract quarterly national GDP at current and constant 2022-23 prices."""
    if payload.get("msg") != "Data fetched successfully":
        raise ValueError("India NAS API response is not successful")
    records_real = []
    records_nominal = []
    for row in payload.get("data", []):
        if (
            row.get("indicator") != "Gross Domestic Product"
            or row.get("frequency") != "Quarterly"
            or row.get("base_year") != "2022-23"
            or row.get("series") != "Current"
        ):
            raise ValueError("India NAS response contains an unexpected indicator or base")
        date = _fiscal_quarter_start(str(row["year"]), str(row["quarter"]))
        common = {
            "country": "IND",
            "date": date,
            "source": NAS_SOURCE,
            "frequency": "quarterly",
            "source_url": NAS_API_URL,
            "series_variant": "Current",
            "period_definition": "fiscal_year_quarter",
            "seasonal_adjustment": "not_stated",
        }
        real_value = pd.to_numeric(row.get("constant_price"), errors="coerce")
        nominal_value = pd.to_numeric(row.get("current_price"), errors="coerce")
        if pd.isna(real_value) or pd.isna(nominal_value):
            raise ValueError(f"India NAS GDP value is missing for {date:%Y-%m}")
        records_real.append({
            **common,
            "indicator": "real_gdp_constant_2022_23_prices",
            "value": float(real_value),
            "unit": "INR_crore",
            "index_base": "2022-23 constant prices",
        })
        records_nominal.append({
            **common,
            "indicator": "nominal_gdp_current_prices",
            "value": float(nominal_value),
            "unit": "INR_crore",
            "index_base": "current prices",
        })
    real_frame = _frame(records_real, "India real GDP")
    nominal_frame = _frame(records_nominal, "India nominal GDP")
    _assert_quarterly_continuity(real_frame, "India real GDP")
    _assert_quarterly_continuity(nominal_frame, "India nominal GDP")
    if (real_frame["value"] <= 0).any() or (nominal_frame["value"] <= 0).any():
        raise ValueError("India GDP values must be positive")
    metadata = {
        "observations": len(real_frame),
        "first_date": real_frame["date"].min().strftime("%Y-%m-%d"),
        "last_date": real_frame["date"].max().strftime("%Y-%m-%d"),
        "unit": "INR crore",
        "real_series": "constant_price field, 2022-23 base",
        "nominal_series": "current_price field",
        "seasonal_adjustment": "not stated in API response; do not label as seasonally adjusted",
    }
    return real_frame, nominal_frame, metadata


def write_india_dataset(frame: pd.DataFrame, path: str | Path) -> None:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output, index=False, date_format="%Y-%m-%d")


def normalize_india_plfs_monthly(
    rows_by_indicator: dict[str, list[dict[str, Any]]],
) -> dict[str, pd.DataFrame]:
    """Extract monthly CWS indicators for All India, persons aged 15+, rural+urban."""
    definitions = {
        "1": (
            "LFPR (Labour Force Participation Rate, in per cent)",
            "labour_force_participation_rate_plfs_monthly_15plus",
        ),
        "2": (
            "WPR (Worker Population Ratio, in per cent)",
            "worker_population_ratio_plfs_monthly_15plus",
        ),
        "3": (
            "UR (Unemployment Rate, in per cent)",
            "unemployment_rate_plfs_monthly_cws_15plus",
        ),
    }
    output: dict[str, pd.DataFrame] = {}
    for code, (indicator_label, indicator_id) in definitions.items():
        rows = rows_by_indicator.get(code, [])
        selected = [
            row for row in rows
            if row.get("state") == "All India"
            and row.get("AgeGroup") == "15 years and above"
            and row.get("gender") == "person"
            and row.get("sector") == "rural + urban"
            and row.get("frequency") == "Monthly"
            and row.get("indicator") == indicator_label
        ]
        records = []
        for row in selected:
            month = MONTHS.get(str(row.get("month")))
            if month is None:
                raise ValueError(f"Unknown India PLFS month: {row.get('month')!r}")
            records.append({
                "country": "IND",
                "indicator": indicator_id,
                "date": pd.Timestamp(year=int(row["year"]), month=month, day=1),
                "value": float(pd.to_numeric(row["value"], errors="raise")),
                "unit": "percent",
                "source": PLFS_SOURCE,
                "frequency": "monthly",
                "index_base": None,
                "source_url": PLFS_API_URL,
                "series_variant": "CWS",
                "period_definition": "calendar_month",
                "seasonal_adjustment": "not_stated",
            })
        frame = _frame(records, f"India PLFS monthly {indicator_id}")
        _assert_monthly_continuity(frame, f"India PLFS monthly {indicator_id}")
        if not frame["value"].between(0, 100).all():
            raise ValueError(f"India PLFS monthly {indicator_id} is outside 0-100 percent")
        output[indicator_id] = frame
    return output


def normalize_india_plfs_calendar_cws(
    payload: dict[str, Any],
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Extract calendar-year CWS unemployment estimates for the national population 15+."""
    if payload.get("msg") != "Data fetched successfully":
        raise ValueError("India PLFS calendar-year API response is not successful")
    selected = [
        row for row in payload.get("data", [])
        if row.get("year_type") == "Calendar Year"
        and row.get("frequency") == "Annually"
        and row.get("indicator") == "UR (Unemployment Rate, in per cent)"
        and row.get("state") == "All India"
        and row.get("gender") == "person"
        and row.get("sector") == "rural + urban"
        and row.get("AgeGroup") == "15 years and above"
        and row.get("weekly_status") == "CWS"
    ]
    records = []
    for row in selected:
        year_text = str(row.get("year", ""))
        match = re.search(r"(20\d{2})", year_text)
        if not match:
            raise ValueError(f"Unexpected PLFS calendar-year label: {year_text!r}")
        year = int(match.group(1))
        records.append({
            "country": "IND",
            "indicator": "unemployment_rate_plfs_cws_calendar_year_15plus",
            "date": pd.Timestamp(year=year, month=1, day=1),
            "value": float(pd.to_numeric(row["value"], errors="raise")),
            "unit": "percent",
            "source": PLFS_SOURCE,
            "frequency": "annual",
            "index_base": None,
            "source_url": PLFS_API_URL,
            "series_variant": "CWS",
            "period_definition": "calendar_year",
            "seasonal_adjustment": "not_stated",
        })
    frame = _frame(records, "India PLFS calendar-year CWS unemployment")
    expected = pd.date_range(frame["date"].min(), frame["date"].max(), freq="YS")
    if not frame["date"].reset_index(drop=True).equals(pd.Series(expected, name="date")):
        raise ValueError("India PLFS calendar-year CWS series has missing years")
    if not frame["value"].between(0, 100).all():
        raise ValueError("India PLFS calendar-year unemployment rate is outside 0-100 percent")
    metadata = {
        "observations": len(frame),
        "first_date": frame["date"].min().strftime("%Y-%m-%d"),
        "last_date": frame["date"].max().strftime("%Y-%m-%d"),
        "definition": "All India, person, rural+urban, age 15+, Current Weekly Status (CWS)",
        "period_definition": "calendar_year",
        "note": "Keep separate from the pre-2025 July-June annual usual-status (PS+SS) series.",
    }
    return frame, metadata
