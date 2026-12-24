"""Run a narrowly scoped observation-level test against Istat's SDMX API.

The query is deliberately limited to Italy's quarterly GDP aggregate for 2024-2025.
It is an exploratory ingestion test, not yet a canonical project data adapter.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.error import HTTPError

from heterosignal.sdmx import SDMXClient

BASE = "https://esploradati.istat.it/SDMXWS"
FLOW_REF = "163_184"
# DSD order: FREQ.REF_AREA.DATA_TYPE_AGGR.VALUATION.ADJUSTMENT.EDITION.TIME_PERIOD.\n# SDMX series key has seven positions; TIME_PERIOD is supplied by the period filter.
SERIES_KEY = "Q.IT.B1GQ_B_W2_S1.L_2020.Y.2026M12."
PARAMS = {
    "startPeriod": "2024-Q1",
    "endPeriod": "2026-Q3",
    "dimensionAtObservation": "AllDimensions",
    "detail": "full",
    "format": "csvfile",
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Test a restricted Istat GDP data query.")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    url = (
        f"{BASE}/rest/data/{FLOW_REF}/{SERIES_KEY}/IT1?"
        f"{urlencode(PARAMS)}"
    )
    client = SDMXClient(timeout=90)
    result: dict[str, object] = {
        "dataset_name": "heterosignal_istat_gdp_observation_test",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "provider": "Istat",
        "status": "query_failed",
        "query": {
            "flow_ref": FLOW_REF,
            "series_key": SERIES_KEY,
            "query_strategy": "Italy quarterly GDP aggregate; 2020 chain-linked prices; seasonally adjusted; explicit latest edition 2026M12; period 2024-Q1 to 2026-Q3; flat observation output",
            "provider_ref": "IT1",
            "start_period": PARAMS["startPeriod"],
            "end_period": PARAMS["endPeriod"],
            "dimension_at_observation": PARAMS["dimensionAtObservation"],
            "detail": PARAMS["detail"],
        },
        "limitations": [
            "This is a restricted technical test, not yet a production ingestion adapter.",
            "Series dimensions and units must be checked before mapping to the project's canonical indicators.",
        ],
    }
    try:
        response = client.get(
            url,
            accept="text/csv, application/vnd.sdmx.data+csv;version=2.0.0, application/octet-stream",
        )
        text = response.body.decode("utf-8-sig", errors="replace")
        rows = list(csv.DictReader(io.StringIO(text))) if text.strip() else []
        result.update({
            "status": "reachable",
            "http_status": response.status_code,
            "content_type": response.content_type,
            "response_bytes": len(response.body),
            "columns": list(rows[0].keys()) if rows else [],
            "row_count": len(rows),
            "preview": rows[:12],
            "raw_preview": text[:1800] if not rows else "",
        })
    except HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="replace")
        result.update({
            "error_type": type(exc).__name__,
            "error": str(exc)[:1000],
            "http_status": exc.code,
            "response_body": error_body[:3000],
        })
    except Exception as exc:
        result.update({
            "error_type": type(exc).__name__,
            "error": str(exc)[:1000],
        })

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": result["status"],
        "http_status": result.get("http_status"),
        "content_type": result.get("content_type"),
        "row_count": result.get("row_count"),
        "columns": result.get("columns"),
        "error": result.get("error"),
        "preview": result.get("preview", [])[:3],
        "raw_preview": result.get("raw_preview", ""),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
