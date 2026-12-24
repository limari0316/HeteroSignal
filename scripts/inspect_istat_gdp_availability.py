"""Inspect the actual available dimension constraints for Istat GDP.

This is a metadata query; it does not ingest observations.
"""
from __future__ import annotations

import argparse
import json
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError

from heterosignal.sdmx import SDMXClient

BASE = "https://esploradati.istat.it/SDMXWS"
URL = f"{BASE}/rest/availableconstraint/163_184/all/all?mode=available"


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = {
        "dataset_name": "heterosignal_istat_gdp_available_constraints",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "provider": "Istat",
        "request_url": URL,
        "status": "query_failed",
        "limitations": [
            "Availability constraints describe valid combinations, not actual numeric observations.",
            "No values will be ingested into the canonical panel from this metadata response.",
        ],
    }
    client = SDMXClient(timeout=90)
    try:
        response = client.get(
            URL,
            accept="application/vnd.sdmx.structure+xml;version=2.1, application/xml, text/xml",
        )
        body = response.body.decode("utf-8-sig", errors="replace")
        root = ET.fromstring(body)
        codes = []
        for node in root.iter():
            if local(node.tag).casefold() == "value":
                value = node.attrib.get("value") or node.attrib.get("id") or (node.text or "").strip()
                if value:
                    codes.append(value)
        dimensions = []
        for node in root.iter():
            if local(node.tag).casefold() in {"keyvalue", "cube"}:
                dimensions.append({
                    "element": local(node.tag),
                    "id": node.attrib.get("id"),
                    "values": [
                        child.attrib.get("value") or child.attrib.get("id") or (child.text or "").strip()
                        for child in node
                        if local(child.tag).casefold() in {"value", "keyvalue"} and (
                            child.attrib.get("value") or child.attrib.get("id") or (child.text or "").strip()
                        )
                    ],
                })
        result.update({
            "status": "retrieved",
            "http_status": response.status_code,
            "content_type": response.content_type,
            "response_bytes": len(response.body),
            "root_element": local(root.tag),
            "value_count": len(codes),
            "values_preview": codes[:250],
            "dimension_blocks": dimensions[:100],
            "raw_preview": body[:12000],
        })
    except HTTPError as exc:
        result.update({
            "http_status": exc.code,
            "error": exc.read().decode("utf-8", errors="replace")[:5000],
        })
    except Exception as exc:
        result.update({"error_type": type(exc).__name__, "error": str(exc)[:2000]})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: result.get(k) for k in (
        "status", "http_status", "content_type", "response_bytes",
        "root_element", "value_count", "values_preview", "error"
    )}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
