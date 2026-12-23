"""Inspect CBS StatLine OData table structures and small observation samples.

This is a schema-discovery stage: samples are stored as raw provider responses
and are not yet mapped into the canonical HeteroSignal indicator panel.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

from heterosignal.sdmx import SDMXClient

TABLES = {
    "80590ned": "unemployment_rate",
    "86144NED": "hicp",
    "86141NED": "cpi",
    "85865ENG": "real_gdp_growth_annual",
}


def inspect_table(client: SDMXClient, table_id: str) -> dict[str, Any]:
    base = f"https://opendata.cbs.nl/ODataApi/OData/{table_id}/"
    result: dict[str, Any] = {
        "table_id": table_id,
        "indicator_candidate": TABLES[table_id],
        "base_url": base,
    }
    try:
        service, service_response = client.fetch_json(base, accept="application/json")
        result["service_document"] = service
        result["service_http_status"] = service_response.status_code
    except Exception as exc:
        result["service_error"] = f"{type(exc).__name__}: {exc}"[:500]

    try:
        metadata_url = urljoin(base, "$metadata")
        root, response = client.fetch_xml(
            metadata_url,
            accept="application/xml, text/xml",
        )
        result["metadata_http_status"] = response.status_code
        result["metadata_entities"] = [
            element.attrib.get("Name", "")
            for element in root.iter()
            if element.tag.rsplit("}", 1)[-1] == "EntitySet"
        ]
        result["metadata_entity_types"] = [
            element.attrib.get("Name", "")
            for element in root.iter()
            if element.tag.rsplit("}", 1)[-1] == "EntityType"
        ]
    except Exception as exc:
        result["metadata_error"] = f"{type(exc).__name__}: {exc}"[:500]

    # Fetch dimension dictionaries and table metadata so coded values can be
    # mapped to human-readable categories before any observation is harmonised.
    service_entities = result.get("service_document", {}).get("value", [])
    dimension_previews: dict[str, Any] = {}
    for entity in service_entities:
        name = entity.get("name") if isinstance(entity, dict) else None
        if not name or name in {"UntypedDataSet", "TypedDataSet"}:
            continue
        top = 5 if name == "Perioden" else 100
        try:
            url = urljoin(base, f"{name}?$top={top}&$format=json")
            payload, response = client.fetch_json(url, accept="application/json")
            rows = payload.get("value", []) if isinstance(payload, dict) else []
            dimension_previews[name] = {
                "http_status": response.status_code,
                "row_count_returned": len(rows) if isinstance(rows, list) else None,
                "columns": sorted(rows[0].keys()) if rows and isinstance(rows[0], dict) else [],
                "rows": rows[:100] if isinstance(rows, list) else payload,
                "truncated": len(rows) == top if isinstance(rows, list) else None,
            }
        except Exception as exc:
            dimension_previews[name] = {"error": f"{type(exc).__name__}: {exc}"[:500]}
    result["dimension_previews"] = dimension_previews

    try:
        sample_url = urljoin(base, "TypedDataSet?$top=5&$format=json")
        sample, response = client.fetch_json(sample_url, accept="application/json")
        result["sample_http_status"] = response.status_code
        if isinstance(sample, dict):
            rows = sample.get("value", [])
            result["sample_row_count"] = len(rows) if isinstance(rows, list) else None
            result["sample_columns"] = sorted(rows[0].keys()) if rows and isinstance(rows[0], dict) else []
            result["sample_rows"] = rows[:5] if isinstance(rows, list) else sample
        else:
            result["sample_payload_type"] = type(sample).__name__
    except Exception as exc:
        result["sample_error"] = f"{type(exc).__name__}: {exc}"[:500]
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect CBS OData table structures.")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    client = SDMXClient(timeout=90)
    tables = [inspect_table(client, table_id) for table_id in TABLES]
    payload = {
        "dataset_name": "heterosignal_cbs_odata_schema_probe",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "schema_discovery_only_not_harmonised_observations",
        "tables": tables,
        "note": (
            "Raw sample observations are for schema inspection only. They must not be "
            "joined to the canonical panel until dimensions, units, periods, and status "
            "codes have been explicitly mapped and validated."
        ),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "generated_at_utc": payload["generated_at_utc"],
        "tables": [{
            "table_id": item["table_id"],
            "service_http_status": item.get("service_http_status"),
            "metadata_http_status": item.get("metadata_http_status"),
            "sample_http_status": item.get("sample_http_status"),
            "sample_row_count": item.get("sample_row_count"),
            "sample_columns": item.get("sample_columns"),
            "errors": {
                key: value for key, value in item.items() if key.endswith("_error")
            },
        } for item in tables],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
