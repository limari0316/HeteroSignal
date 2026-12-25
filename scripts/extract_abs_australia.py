"""Extract Australian CPI inflation and unemployment from the keyless ABS Data API."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

from heterosignal.abs_data_api import normalize_abs_csv

BASE = "https://data.api.abs.gov.au/rest/data"
OUT = Path("data/processed")
HEADERS = {"User-Agent": "HeteroSignal/0.1 (official statistics research)", "Accept": "text/csv"}
TIMEOUT = 60

SERIES = [
    {
        "indicator": "cpi_yoy_change",
        "label": "CPI all-groups percentage change from same period a year earlier",
        "dataflow": "ABS,CPI,2.0.0",
        "key": "3.10001.10.50.M",
        "unit": "percent",
        "frequency": "monthly",
        "source_url": f"{BASE}/ABS,CPI,2.0.0/3.10001.10.50.M?format=csv",
    },
    {
        "indicator": "unemployment_rate_sa",
        "label": "Unemployment rate, persons, all ages, seasonally adjusted",
        "dataflow": "ABS,LF,1.0.0",
        "key": "M13.3.1599.20.AUS.M",
        "unit": "percent",
        "frequency": "monthly",
        "source_url": f"{BASE}/ABS,LF,1.0.0/M13.3.1599.20.AUS.M?format=csv",
    },
]


def extract_series(series: dict) -> tuple[pd.DataFrame, dict]:
    response = requests.get(series["source_url"], headers=HEADERS, timeout=TIMEOUT)
    response.raise_for_status()
    frame = normalize_abs_csv(response.text, series)
    summary = {
        "indicator": series["indicator"],
        "label": series["label"],
        "dataflow": series["dataflow"],
        "series_key": series["key"],
        "unit": series["unit"],
        "frequency": series["frequency"],
        "source_url": series["source_url"],
        "http_status": response.status_code,
        "observations": len(frame),
        "first_date": frame["date"].min().strftime("%Y-%m-%d"),
        "last_date": frame["date"].max().strftime("%Y-%m-%d"),
        "first_value": float(frame.iloc[0]["value"]),
        "last_value": float(frame.iloc[-1]["value"]),
    }
    return frame, summary


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    frames, summaries = [], []
    for series in SERIES:
        frame, summary = extract_series(series)
        frames.append(frame)
        summaries.append(summary)
    combined = pd.concat(frames, ignore_index=True)
    combined.to_csv(
        OUT / "abs_australia_monthly_integrated.csv",
        index=False,
        date_format="%Y-%m-%d",
    )
    metadata = {
        "country": "AUS",
        "provider": "Australian Bureau of Statistics",
        "api": "ABS Data API (SDMX REST; no API key required)",
        "api_base": "https://data.api.abs.gov.au/rest/",
        "extracted_at_utc": datetime.now(timezone.utc).isoformat(),
        "observations": len(combined),
        "series": summaries,
        "caveat": (
            "The ABS Data API is documented as beta. CPI is a year-on-year "
            "percentage-change series, not an index level. The unemployment "
            "series is seasonally adjusted. Series definitions are retained "
            "separately; do not combine unlike indicators."
        ),
    }
    (OUT / "abs_australia_monthly_integrated.metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(metadata, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
