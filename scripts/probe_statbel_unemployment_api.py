"""Probe the official Statbel high-value unemployment API response."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from heterosignal.sdmx import SDMXClient

URL = "https://opendata-api.statbel.fgov.be/tf_hvd_lfs_unemployment"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    payload: dict[str, Any] = {
        "dataset_name": "heterosignal_statbel_belgium_unemployment_api_probe",
        "provider": "Statbel",
        "country": "BEL",
        "url": URL,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "error",
    }
    try:
        response = SDMXClient(timeout=90).get(
            URL,
            accept="application/json, text/csv, application/octet-stream, */*",
            headers={"User-Agent": "Mozilla/5.0 (compatible; HeteroSignal/0.1)"},
        )
        body = response.body.decode("utf-8-sig", errors="replace")
        payload.update({
            "http_status": response.status_code,
            "content_type": response.content_type,
            "final_url": response.url,
            "body_length": len(response.body),
            "body_preview": body[:3000],
        })
        try:
            parsed = json.loads(body)
            payload["response_format"] = "json"
            payload["json_type"] = type(parsed).__name__
            if isinstance(parsed, dict):
                payload["json_keys"] = list(parsed.keys())
                payload["json_preview"] = parsed
            elif isinstance(parsed, list):
                payload["row_count"] = len(parsed)
                payload["json_preview"] = parsed[:5]
                dimension_fields = [
                    "ID_CUBE", "CD_SEX", "CD_EMPMT_AGE", "CD_NUTS_LVL2",
                    "CD_ISCED_2011", "CD_PROPERTY", "CD_QUARTER",
                ]
                payload["dimension_values"] = {
                    field: sorted({str(row.get(field)) for row in parsed})
                    for field in dimension_fields
                }
                payload["cube_counts"] = {
                    str(cube): sum(str(row.get("ID_CUBE")) == str(cube) for row in parsed)
                    for cube in sorted({row.get("ID_CUBE") for row in parsed}, key=str)
                }
                payload["candidate_national_totals"] = [
                    row for row in parsed
                    if row.get("CD_SEX") in {"TOTAL", "T", "BOTH"}
                    and row.get("CD_EMPMT_AGE") in {"TOTAL", "15-74"}
                    and row.get("CD_NUTS_LVL2") == "TOTAL"
                    and row.get("CD_ISCED_2011") == "TOTAL"
                ][:20]
                cube_10 = [row for row in parsed if str(row.get("ID_CUBE")) == "10"]
                payload["cube_10_dimension_values"] = {
                    field: sorted({str(row.get(field)) for row in cube_10})
                    for field in ("CD_SEX", "CD_EMPMT_AGE", "CD_QUARTER", "CD_PROPERTY")
                }
                payload["cube_10_preview"] = cube_10[:12]
            payload["status"] = "response_retrieved"
        except json.JSONDecodeError:
            payload["response_format"] = "text"
            payload["status"] = (
                "response_retrieved"
                if response.status_code == 200 and body.strip()
                else "empty_or_non_success_response"
            )
    except Exception as exc:
        payload["error"] = f"{type(exc).__name__}: {exc}"[:1500]

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        key: payload.get(key)
        for key in ("status", "http_status", "content_type", "response_format",
                    "json_type", "json_keys", "body_length", "dimension_values",
                    "cube_counts", "candidate_national_totals", "cube_10_dimension_values",
                    "cube_10_preview", "error")
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
