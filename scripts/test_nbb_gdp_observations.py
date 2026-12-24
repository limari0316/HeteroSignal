"""Probe real quarterly and annual GDP observations from NBB SDMX."""
from __future__ import annotations

import argparse
import json
import time
import urllib.error
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from heterosignal.sdmx import SDMXClient

BASE = "https://nsidisseminate-stat.nbb.be/rest/v2"
FLOW = "DF_QNA_DISS"
AGENCY = "BE2"
HEADERS = {"Origin": "https://dataexplorer.nbb.be"}
ACCEPT = "text/csv, application/vnd.sdmx.data+csv;version=2.0.0"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    client = SDMXClient(timeout=90)
    probes = [
        {
            "label": "quarterly_real_gdp_chain_linked",
            "key": "Q.2.B1GM..L.Y.",
            "startPeriod": "2000-Q1",
            "endPeriod": "2025-Q4",
        },
        {
            "label": "quarterly_nominal_gdp",
            "key": "Q.2.B1GM..V.Y.",
            "startPeriod": "2000-Q1",
            "endPeriod": "2025-Q4",
        },
        {
            "label": "annual_real_gdp_chain_linked",
            "key": "A.2.B1GM..L.Y.",
            "startPeriod": "2000",
            "endPeriod": "2025",
        },
    ]
    results: list[dict[str, Any]] = []
    for index, probe in enumerate(probes):
        if index:
            time.sleep(3)
        url = (
            f"{BASE}/data/{FLOW}/{probe['key']}/{AGENCY}"
            f"?startPeriod={probe['startPeriod']}&endPeriod={probe['endPeriod']}"
        )
        record: dict[str, Any] = {
            "label": probe["label"],
            "key": probe["key"],
            "url": url,
            "status": "not_retrieved",
        }
        try:
            frame, response = client.fetch_csv(url, accept=ACCEPT, headers=HEADERS)
            record.update({
                "http_status": response.status_code,
                "content_type": response.content_type,
                "final_url": response.url,
            })
            if "csv" not in response.content_type.lower():
                record.update({
                    "status": "provider_error",
                    "error": (
                        "Expected a CSV response, but the provider returned "
                        f"{response.content_type!r}. Response preview: "
                        f"{response.body[:500].decode('utf-8', errors='replace')}"
                    ),
                })
            else:
                record.update({
                    "row_count": int(len(frame)),
                    "columns": [str(c) for c in frame.columns],
                    "preview": frame.head(5).where(frame.notna(), None).to_dict(orient="records"),
                    "status": "retrieved_with_records" if len(frame) else "no_observations",
                })
        except Exception as exc:
            record.update({
                "status": "error",
                "error": f"{type(exc).__name__}: {exc}"[:1200],
            })
        results.append(record)

    payload = {
        "dataset_name": "heterosignal_nbb_belgium_gdp_observation_probe",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "provider": "National Bank of Belgium",
        "country": "BEL",
        "dataflow_id": FLOW,
        "datastructure_id": "DS_QNA_DISS",
        "period": "2000-2025",
        "status": (
            "retrieved_with_records"
            if any(item.get("status") == "retrieved_with_records" for item in results)
            else "provider_error"
            if any(item.get("status") == "provider_error" for item in results)
            else "no_observations"
        ),
        "probes": results,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": payload["status"],
        "probes": [
            {k: item.get(k) for k in ("label", "status", "http_status", "row_count", "columns", "error")}
            for item in results
        ],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
