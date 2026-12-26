"""Download and normalize Germany's official Eurostat national series."""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
import requests

from heterosignal.national_observations import OFFICIAL_COLUMNS, combine_official_observations

BASE = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"
SOURCES = [
    {
        "url": f"{BASE}/prc_hicp_minr?lang=EN&format=JSON&geo=DE&freq=M&coicop18=TOTAL&unit=I25",
        "indicator": "hicp_index_monthly_2025_100",
        "frequency": "monthly",
        "unit": "index_points",
        "index_base": "2025=100",
        "aggregation": "Published monthly all-items HICP index; unit I25, 2025=100.",
    },
    {
        "url": f"{BASE}/une_rt_m?lang=EN&format=JSON&freq=M&s_adj=SA&age=TOTAL&unit=PC_ACT&sex=T&geo=DE",
        "indicator": "unemployment_rate_monthly_sa",
        "frequency": "monthly",
        "unit": "percent",
        "index_base": "",
        "aggregation": "Published monthly unemployment rate; total sex and age, seasonally adjusted, percent of labour force.",
    },
    {
        "url": f"{BASE}/namq_10_gdp?lang=EN&format=JSON&freq=Q&na_item=B1GQ&unit=CLV20_MEUR&s_adj=SCA&geo=DE",
        "indicator": "real_gdp_quarterly_clv2020",
        "frequency": "quarterly",
        "unit": "million_euro",
        "index_base": "",
        "aggregation": "Published quarterly GDP at market prices; chain-linked volumes 2020, seasonally and calendar adjusted, million euro.",
    },
]


def decode_jsonstat(payload: dict, source: dict) -> pd.DataFrame:
    """Decode a Eurostat JSON-stat response with time as the final dimension."""
    dimension_ids = payload.get("id", [])
    dimensions = payload.get("dimension", {})
    if not dimension_ids or dimension_ids[-1] != "time":
        raise ValueError("Expected Eurostat time dimension as the final dimension")
    time_index = dimensions["time"]["category"]["index"]
    periods = [code for code, _ in sorted(time_index.items(), key=lambda item: item[1])]
    sizes = payload.get("size", [])
    expected_size = 1
    for size in sizes:
        expected_size *= int(size)
    if expected_size != len(periods):
        raise ValueError("Unexpected JSON-stat dimension layout; non-time dimensions must be singleton")
    if any(int(size) != 1 for size in sizes[:-1]):
        raise ValueError("This adapter expects exactly one national series per request")

    values = payload.get("value", {})
    records = []
    for position, period in enumerate(periods):
        raw = values.get(str(position))
        if raw is None:
            continue
        if source["frequency"] == "monthly":
            date = pd.Period(period, freq="M").start_time
        else:
            date = pd.Period(period, freq="Q").start_time
        records.append({
            "country": "DEU",
            "indicator": source["indicator"],
            "date": date,
            "value": float(raw),
            "unit": source["unit"],
            "source": "Eurostat",
            "frequency": source["frequency"],
            "index_base": source["index_base"],
            "source_url": source["url"],
            "aggregation": source["aggregation"],
        })
    return pd.DataFrame.from_records(records, columns=OFFICIAL_COLUMNS)


def fetch_germany_series(session=requests) -> pd.DataFrame:
    frames = []
    for source in SOURCES:
        response = session.get(source["url"], headers={"Accept": "application/json"}, timeout=60)
        response.raise_for_status()
        payload = response.json()
        frame = decode_jsonstat(payload, source)
        if frame.empty:
            raise ValueError(f"No non-null observations returned for {source['indicator']}")
        frames.append(frame)
    result = combine_official_observations(frames)
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=Path("data/processed"))
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    output = args.output_dir / "germany_national_observations.csv"
    frame = fetch_germany_series()
    frame.to_csv(output, index=False, date_format="%Y-%m-%d")
    print(
        frame.groupby(["country", "indicator", "frequency"])
        .agg(observations=("value", "size"), first_date=("date", "min"), last_date=("date", "max"))
        .to_string()
    )


if __name__ == "__main__":
    main()
