"""Extract South Korea monthly CPI and unemployment series from OECD SDMX."""
from __future__ import annotations

import argparse
from io import StringIO
from pathlib import Path

import pandas as pd
import requests

from heterosignal.national_observations import OFFICIAL_COLUMNS, combine_official_observations

BASE = "https://sdmx.oecd.org/public/rest/data"
SOURCES = [
    {
        "url": f"{BASE}/OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,1.0/KOR.M.N.CPI.IX._T.N.?startPeriod=1996-01&dimensionAtObservation=AllDimensions&format=csvfilewithlabels",
        "indicator": "cpi_all_items_oecd_index",
        "frequency": "monthly",
        "unit": "index_points",
        "index_base": "",
        "aggregation": "OECD-published national all-items CPI index; native monthly observation; index reference base retained as unspecified because the extracted series does not establish a single verified base.",
        "minimum_rows": 250,
    },
    {
        "url": f"{BASE}/OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,1.0/KOR.M.N.CPI.PA._T.N.GY?startPeriod=1996-01&dimensionAtObservation=AllDimensions&format=csvfilewithlabels",
        "indicator": "cpi_inflation_yoy_oecd",
        "frequency": "monthly",
        "unit": "percent",
        "index_base": "",
        "aggregation": "OECD-published national all-items CPI annual growth rate; monthly year-on-year percent change; not recalculated from index levels.",
        "minimum_rows": 250,
    },
    {
        "url": f"{BASE}/OECD.SDD.TPS,DSD_LFS@DF_IALFS_UNE_M,1.0/KOR..._Z.Y._T.Y_GE15..M?startPeriod=1990-01&dimensionAtObservation=AllDimensions&format=csvfilewithlabels",
        "indicator": "unemployment_rate_monthly_sa_15plus_oecd",
        "frequency": "monthly",
        "unit": "percent",
        "index_base": "",
        "aggregation": "OECD-published monthly unemployment rate; total sex; age 15 years and over; calendar and seasonally adjusted; percent of labour force.",
        "minimum_rows": 250,
    },
]


def parse_oecd_csv(
    body: str,
    *,
    source: dict,
) -> pd.DataFrame:
    """Parse one OECD SDMX CSV response into the national observations schema."""
    frame = pd.read_csv(StringIO(body))
    frame.columns = [str(column).strip().upper() for column in frame.columns]
    required = {"TIME_PERIOD", "OBS_VALUE"}
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValueError(f"OECD CSV is missing required columns: {missing}")
    if "REF_AREA" in frame.columns:
        frame = frame.loc[frame["REF_AREA"].astype(str).str.upper().eq("KOR")].copy()
    frame["OBS_VALUE"] = pd.to_numeric(frame["OBS_VALUE"], errors="coerce")
    frame = frame.dropna(subset=["TIME_PERIOD", "OBS_VALUE"])
    if frame.empty:
        raise ValueError(f"OECD returned no non-null observations for {source['indicator']}")
    if source["frequency"] == "monthly":
        dates = [pd.Period(str(value), freq="M").start_time for value in frame["TIME_PERIOD"]]
    elif source["frequency"] == "quarterly":
        dates = [pd.Period(str(value), freq="Q").start_time for value in frame["TIME_PERIOD"]]
    else:
        raise ValueError(f"Unsupported frequency: {source['frequency']}")
    result = pd.DataFrame({
        "country": "KOR",
        "indicator": source["indicator"],
        "date": dates,
        "value": frame["OBS_VALUE"].astype(float).tolist(),
        "unit": source["unit"],
        "source": "OECD Data Explorer (SDMX)",
        "frequency": source["frequency"],
        "index_base": source["index_base"],
        "source_url": source["url"],
        "aggregation": source["aggregation"],
    }, columns=OFFICIAL_COLUMNS)
    result = result.sort_values("date").reset_index(drop=True)
    if result["date"].duplicated().any():
        raise ValueError(f"OECD returned duplicate dates for {source['indicator']}")
    if len(result) < int(source["minimum_rows"]):
        raise ValueError(
            f"{source['indicator']}: expected at least {source['minimum_rows']} observations, got {len(result)}"
        )
    return result


def fetch_korea_series(session=requests) -> pd.DataFrame:
    frames = []
    for source in SOURCES:
        response = session.get(
            source["url"],
            headers={"Accept": "text/csv", "User-Agent": "HeteroSignal official statistics integration/1.0"},
            timeout=90,
        )
        response.raise_for_status()
        frames.append(parse_oecd_csv(response.text, source=source))
    return combine_official_observations(frames)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=Path("data/processed"))
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    frame = fetch_korea_series()
    output = args.output_dir / "korea_national_observations.csv"
    frame.to_csv(output, index=False, date_format="%Y-%m-%d")
    print(frame.groupby("indicator").agg(
        observations=("value", "size"), first_date=("date", "min"), last_date=("date", "max")
    ).to_string())


if __name__ == "__main__":
    main()
