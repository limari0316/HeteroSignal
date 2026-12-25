"""Japanese official macroeconomic series adapters (Statistics Bureau and Cabinet Office)."""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

COMMON_COLUMNS = [
    "country", "indicator", "date", "value", "unit", "source",
    "frequency", "index_base", "source_url", "aggregation",
]
CPI_SOURCE = "https://www.e-stat.go.jp/en/stat-search/file-download?fileKind=1&statInfId=000040482943"
LABOUR_SOURCE = "https://www.e-stat.go.jp/en/stat-search/file-download?fileKind=0&statInfId=000031831358"
GDP_SOURCE = "https://www.esri.cao.go.jp/jp/sna/data/data_list/sokuhou/files/2026/qe263_2/tables/gaku-jk2632.csv"
CPI_PROVIDER = "Statistics Bureau of Japan"
LABOUR_PROVIDER = "Statistics Bureau of Japan"
GDP_PROVIDER = "Cabinet Office, Government of Japan (ESRI)"


def _frame(records: list[dict], indicator: str) -> pd.DataFrame:
    if not records:
        raise ValueError(f"No observations extracted for {indicator}")
    result = pd.DataFrame.from_records(records, columns=COMMON_COLUMNS)
    result["date"] = pd.to_datetime(result["date"], errors="raise")
    result["value"] = pd.to_numeric(result["value"], errors="raise")
    result = result.sort_values("date").reset_index(drop=True)
    if result["date"].duplicated().any():
        raise ValueError(f"{indicator} contains duplicate periods")
    if result[["date", "value"]].isna().any().any():
        raise ValueError(f"{indicator} contains missing dates or values")
    return result


def normalize_japan_cpi(path: str | Path) -> pd.DataFrame:
    """Extract national All items monthly CPI (2025 annual average = 100)."""
    raw = pd.read_csv(path, encoding="cp932", header=None, dtype=str)
    if raw.shape[1] < 2 or str(raw.iat[1, 1]).strip() != "All items":
        raise ValueError("Unexpected Japan CPI layout: All items column not found")
    records = []
    for _, row in raw.iloc[6:].iterrows():
        period = str(row.iloc[0]).strip()
        if not re.fullmatch(r"\d{6}", period):
            continue
        value = pd.to_numeric(row.iloc[1], errors="coerce")
        if pd.isna(value):
            continue
        date = pd.to_datetime(period, format="%Y%m")
        records.append({
            "country": "JPN", "indicator": "cpi_all_items_2025_100",
            "date": date, "value": float(value), "unit": "index_points",
            "source": CPI_PROVIDER, "frequency": "monthly",
            "index_base": "2025=100", "source_url": CPI_SOURCE,
            "aggregation": "published monthly All-items CPI index; annual average 2025=100",
        })
    result = _frame(records, "Japan CPI")
    if (result["value"] <= 0).any():
        raise ValueError("Japan CPI index values must be positive")
    return result


def normalize_japan_unemployment(path: str | Path) -> pd.DataFrame:
    """Extract seasonally adjusted unemployment rate, both sexes, whole Japan."""
    raw = pd.read_excel(path, sheet_name="季節調整値", header=None)
    records = []
    current_year = None
    for _, row in raw.iloc[10:].iterrows():
        year_cell = row.iloc[0]
        if pd.notna(year_cell):
            match = re.search(r"(?<!\d)(19\d{2}|20\d{2})(?!\d)", str(year_cell))
            if match:
                current_year = int(match.group(1))
            else:
                era_match = re.search(r"(昭和|平成|令和)\s*(元|\d+)年", str(year_cell))
                if era_match:
                    era_year = 1 if era_match.group(2) == "元" else int(era_match.group(2))
                    base_year = {"昭和": 1925, "平成": 1988, "令和": 2018}[era_match.group(1)]
                    current_year = base_year + era_year
        month_cell = str(row.iloc[1]).strip()
        month_match = re.search(r"(1[0-2]|[1-9])月", month_cell)
        if current_year is None or not month_match:
            continue
        value = pd.to_numeric(row.iloc[19], errors="coerce")
        if pd.isna(value):
            continue
        month = int(month_match.group(1))
        records.append({
            "country": "JPN", "indicator": "unemployment_rate_sa",
            "date": pd.Timestamp(year=current_year, month=month, day=1),
            "value": float(value), "unit": "percent",
            "source": LABOUR_PROVIDER, "frequency": "monthly",
            "index_base": None, "source_url": LABOUR_SOURCE,
            "aggregation": "published seasonally adjusted monthly unemployment rate; both sexes; national total",
        })
    return _frame(records, "Japan unemployment")


def normalize_japan_real_gdp(path: str | Path) -> pd.DataFrame:
    """Extract real seasonally adjusted GDP, expenditure approach, quarterly SAAR."""
    raw = pd.read_csv(path, encoding="cp932", header=None, dtype=str)
    if raw.shape[1] < 2 or "GDP(Expenditure Approach)" not in str(raw.iat[5, 1]):
        raise ValueError("Unexpected Japan GDP layout: GDP column not found")
    records = []
    current_year = None
    for _, row in raw.iloc[7:].iterrows():
        period = str(row.iloc[0]).strip()
        year_match = re.match(r"(\d{4})\s*/\s*1\s*-\s*3", period)
        if year_match:
            current_year = int(year_match.group(1))
            quarter = 1
        else:
            quarter_match = re.match(r"(4|7|10)\s*-", period)
            if quarter_match:
                if current_year is None:
                    continue
                quarter = {4: 2, 7: 3, 10: 4}[int(quarter_match.group(1))]
            else:
                continue
        value_text = str(row.iloc[1]).replace(",", "").strip()
        value = pd.to_numeric(value_text, errors="coerce")
        if pd.isna(value):
            continue
        month = (quarter - 1) * 3 + 1
        records.append({
            "country": "JPN", "indicator": "real_gdp_chained_2020_sa_annual_rate",
            "date": pd.Timestamp(year=current_year, month=month, day=1),
            "value": float(value), "unit": "billion_2020_jpy",
            "source": GDP_PROVIDER, "frequency": "quarterly",
            "index_base": "2020 chained prices", "source_url": GDP_SOURCE,
            "aggregation": "published quarterly real GDP level; seasonally adjusted; annual-rate presentation",
        })
    result = _frame(records, "Japan real GDP")
    if (result["value"] <= 0).any():
        raise ValueError("Japan real GDP values must be positive")
    return result


def write_japan_dataset(frame: pd.DataFrame, path: str | Path) -> None:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output, index=False, date_format="%Y-%m-%d")
