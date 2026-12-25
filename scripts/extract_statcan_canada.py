"""Download and normalize three national Statistics Canada macroeconomic series."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import requests

from heterosignal.statcan_wds import (
    PROVIDER, TABLES, WDS_CSV_URL, normalize_statcan_zip, write_statcan_dataset,
)

OUT = Path("data/processed")
HEADERS = {"User-Agent": "HeteroSignal/0.1 (official-statistics research)"}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    summaries = {}
    session = requests.Session()
    session.headers.update(HEADERS)

    for dataset, table in TABLES.items():
        api_url = WDS_CSV_URL.format(pid=table["pid"])
        cached_archive = OUT / f"statcan_{dataset}_source.zip"
        if cached_archive.exists():
            archive_bytes = cached_archive.read_bytes()
        else:
            response = session.get(api_url, timeout=60)
            response.raise_for_status()
            payload = response.json()
            if payload.get("status") != "SUCCESS" or not payload.get("object"):
                raise RuntimeError(f"WDS did not return a download URL for {dataset}: {payload}")
            download = session.get(payload["object"], timeout=180)
            download.raise_for_status()
            archive_bytes = download.content
        frame = normalize_statcan_zip(archive_bytes, dataset)
        del archive_bytes
        output_path = OUT / f"statcan_canada_{dataset}_integrated.csv"
        write_statcan_dataset(frame, output_path)

        summary = {
            "country": "CAN",
            "provider": PROVIDER,
            "table_number": table["table"],
            "pid": table["pid"],
            "indicator": str(frame.iloc[0]["indicator"]),
            "unit": str(frame.iloc[0]["unit"]),
            "frequency": str(frame.iloc[0]["frequency"]),
            "observations": len(frame),
            "first_date": frame["date"].min().strftime("%Y-%m-%d"),
            "last_date": frame["date"].max().strftime("%Y-%m-%d"),
            "first_value": float(frame.iloc[0]["value"]),
            "last_value": float(frame.iloc[-1]["value"]),
            "duplicate_dates": int(frame["date"].duplicated().sum()),
            "source_url": api_url,
            "output_file": str(output_path),
        }
        if dataset == "cpi":
            summary["index_base"] = "2002=100"
        if dataset == "gdp":
            summary["quarter_date_convention"] = "Quarter start month (Jan, Apr, Jul, Oct)"
            summary["scalar_factor"] = "millions"
        summaries[dataset] = summary

    metadata = {
        "country": "CAN",
        "provider": PROVIDER,
        "extracted_at_utc": datetime.now(timezone.utc).isoformat(),
        "method": "WDS getFullTableDownloadCSV",
        "series": summaries,
        "notes": [
            "CPI is an index level (2002=100), not an inflation rate.",
            "Unemployment is the seasonally adjusted estimate for total gender, age 15 years and over.",
            "GDP is chained 2017 dollars, seasonally adjusted at annual rates; values are in millions.",
            "Quarterly GDP dates use the first month of each quarter.",
        ],
    }
    (OUT / "statcan_canada_integrated.metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(metadata, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
