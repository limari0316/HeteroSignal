"""Probe alternative official Istat GDP dataflows at observation level.

Requests are spaced to remain below Istat's documented rate limit. This remains
an exploratory diagnostic and does not populate the canonical indicator panel.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.error import HTTPError

from heterosignal.sdmx import SDMXClient

BASE = "https://esploradati.istat.it/SDMXWS"
CANDIDATES = [
    {
        "name": "gdp_expenditure_components",
        "flow_ref": "IT1,163_156_DF_DCCN_SQCQ_1,1.0",
        "series_key": "Q.IT.....",
        "dsd": "DCCN_SQCQ",
    },
    {
        "name": "gdp_growth_contributions",
        "flow_ref": "IT1,163_156_DF_DCCN_SQCQ_2,1.0",
        "series_key": "Q.IT.....",
        "dsd": "DCCN_SQCQ",
    },
    {
        "name": "quarterly_national_accounts",
        "flow_ref": "IT1,163_1226,1.0",
        "series_key": "Q.IT.........",
        "dsd": "DCCN_QNA1",
    },
]
PARAMS = {
    "startPeriod": "2024-Q1",
    "endPeriod": "2026-Q3",
    "dimensionAtObservation": "AllDimensions",
    "detail": "dataonly",
    "format": "csvfile",
}


def query_candidate(client: SDMXClient, candidate: dict[str, str]) -> dict[str, object]:
    url = (
        f"{BASE}/rest/v1/data/{candidate['flow_ref']}/{candidate['series_key']}/IT1?"
        f"{urlencode(PARAMS)}"
    )
    result: dict[str, object] = {
        **candidate,
        "request_url": url,
        "status": "query_failed",
    }
    try:
        response = client.get(
            url,
            accept="text/csv, application/vnd.sdmx.data+csv;version=2.0.0, application/octet-stream",
        )
        body = response.body.decode("utf-8-sig", errors="replace")
        rows = list(csv.DictReader(io.StringIO(body))) if body.strip() else []
        result.update({
            "status": "retrieved" if rows else "empty",
            "http_status": response.status_code,
            "content_type": response.content_type,
            "response_bytes": len(response.body),
            "columns": list(rows[0].keys()) if rows else [],
            "row_count": len(rows),
            "preview": rows[:8],
            "raw_preview": body[:1600] if not rows else "",
        })
    except HTTPError as exc:
        result.update({
            "http_status": exc.code,
            "error_type": type(exc).__name__,
            "error": exc.read().decode("utf-8", errors="replace")[:2500],
        })
    except Exception as exc:
        result.update({"error_type": type(exc).__name__, "error": str(exc)[:1200]})
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Probe alternative Istat GDP dataflows.")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    client = SDMXClient(timeout=90)
    results = []
    for index, candidate in enumerate(CANDIDATES):
        if index:
            # Three requests, spaced 16 seconds apart, stay within Istat's rate limit.
            time.sleep(16)
        results.append(query_candidate(client, candidate))

    payload = {
        "dataset_name": "heterosignal_istat_gdp_alternative_observation_tests",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "provider": "Istat",
        "protocol": "SDMX REST v1",
        "period": {"start": PARAMS["startPeriod"], "end": PARAMS["endPeriod"]},
        "status": "retrieved_with_records" if any(x.get("row_count", 0) for x in results) else "no_observations",
        "results": results,
        "limitations": [
            "The tested dataflows are exploratory; series metadata and units require validation.",
            "No values are added to the canonical panel until the selected series is verified.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": payload["status"],
        "results": [{
            "name": x["name"],
            "status": x["status"],
            "http_status": x.get("http_status"),
            "row_count": x.get("row_count"),
            "columns": x.get("columns"),
            "error": x.get("error"),
        } for x in results],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
