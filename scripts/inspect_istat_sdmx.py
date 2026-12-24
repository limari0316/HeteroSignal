"""Inspect Istat's official SDMX REST catalogue for economic dataflows.

This is a metadata discovery step only. It does not download observations or
claim that an indicator has been mapped to the project's canonical series.
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.error
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from heterosignal.sdmx import SDMXClient

BASE = "https://esploradati.istat.it/SDMXWS"
ENDPOINTS = [
    f"{BASE}/rest/v2/structure/dataflow/IT1/all/latest",
    f"{BASE}/rest/v1/structure/dataflow/IT1/all/latest",
]
MATCH_TERMS = {
    "gdp_national_accounts": (
        "gross domestic product", "gdp", "national accounts", "quarterly accounts",
        "annual accounts", "prodotto interno lordo", "conti nazionali", "pil",
    ),
    "labour_market": (
        "employment", "unemployment", "labour market", "wages",
        "occupati", "disoccupati", "lavoro", "retribuzioni",
    ),
    "prices": (
        "consumer price", "producer price", "inflation", "prices",
        "prezzi al consumo", "prezzi alla produzione", "nic", "foi",
    ),
    "external_trade": (
        "foreign trade", "international trade", "exports", "imports",
        "commercio estero", "esportazioni", "importazioni",
    ),
}


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def child_texts(element: ET.Element, wanted: str) -> list[dict[str, str]]:
    values = []
    for node in element.iter():
        if local(node.tag).casefold() == wanted.casefold() and (node.text or "").strip():
            values.append({
                "language": node.attrib.get("{http://www.w3.org/XML/1998/namespace}lang", ""),
                "text": " ".join((node.text or "").split()),
            })
    return values


def inspect_endpoint(client: SDMXClient, url: str) -> dict[str, Any]:
    record: dict[str, Any] = {"url": url}
    try:
        last_error: Exception | None = None
        response = None
        for attempt in range(2):
            try:
                response = client.get(
                    url,
                    accept="application/vnd.sdmx.structure+xml;version=2.1, application/xml",
                )
                last_error = None
                break
            except (OSError, urllib.error.URLError) as exc:
                last_error = exc
                if attempt == 0:
                    time.sleep(4)
        if last_error is not None:
            raise last_error
        assert response is not None
        root = ET.fromstring(response.body)
        dataflows = []
        for element in root.iter():
            if local(element.tag).casefold() != "dataflow":
                continue
            names = child_texts(element, "Name")
            text = " ".join(item["text"] for item in names)
            groups = [
                group for group, terms in MATCH_TERMS.items()
                if any(term in text.casefold() for term in terms)
            ]
            refs = []
            for node in element.iter():
                if local(node.tag).casefold() == "ref":
                    refs.append({
                        key: value for key, value in node.attrib.items()
                        if key in {"id", "agencyID", "version"}
                    })
            dataflows.append({
                "id": element.attrib.get("id", ""),
                "agency_id": element.attrib.get("agencyID", ""),
                "version": element.attrib.get("version", ""),
                "names": names,
                "matched_topics": groups,
                "structure_references": refs[:5],
            })
        record.update({
            "status": "reachable",
            "http_status": response.status_code,
            "content_type": response.content_type,
            "root_element": local(root.tag),
            "response_bytes": len(response.body),
            "dataflow_count": len(dataflows),
            "relevant_dataflows": [item for item in dataflows if item["matched_topics"]],
            "dataflows_preview": dataflows[:15],
        })
    except Exception as exc:
        record.update({
            "status": "error",
            "error_type": type(exc).__name__,
            "error": str(exc)[:700],
        })
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect Istat SDMX dataflow metadata.")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    client = SDMXClient(timeout=75)
    results = [inspect_endpoint(client, url) for url in ENDPOINTS]
    payload = {
        "dataset_name": "heterosignal_istat_sdmx_dataflow_discovery",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "provider": "Istat",
        "protocol": "SDMX REST",
        "agency_id": "IT1",
        "status": "metadata_discovery_only",
        "endpoints": results,
        "limitations": [
            "A reachable dataflow catalogue is not observation-level data ingestion.",
            "Relevant dataflows require DSD inspection, exact dimension keys, units, frequency and time coverage validation.",
            "No canonical indicator mapping is asserted by this discovery script.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "generated_at_utc": payload["generated_at_utc"],
        "endpoints": [{
            "url": item["url"],
            "status": item["status"],
            "http_status": item.get("http_status"),
            "dataflow_count": item.get("dataflow_count"),
            "relevant_dataflows": item.get("relevant_dataflows", [])[:20],
            "error": item.get("error"),
        } for item in results],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
