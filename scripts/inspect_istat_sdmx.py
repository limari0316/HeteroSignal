"""Inspect Istat SDMX dataflows and selected data structures.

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
DATAFLOW_URL = f"{BASE}/rest/v1/dataflow/IT1/all/latest"

# One representative structure per core macroeconomic domain. These are
# official DSD IDs referenced by the matching Istat dataflows.
STRUCTURE_TARGETS = {
    "gdp_national_accounts": "DCCN_PILQ",
    "gdp_quarterly_aggregates": "DCCN_QNA1",
    "gdp_expenditure_components": "DCCN_SQCQ",
    "consumer_prices": "DCSP_NIC1B2025",
    "unemployment": "DCCV_TAXDISOCCUMENS1",
    "employment": "DCCV_TAXOCCUMENS1",
}

MATCH_TERMS = {
    "gdp_national_accounts": (
        "gross domestic product", "gdp", "national accounts", "quarterly accounts",
        "annual accounts", "prodotto interno lordo", "conti nazionali",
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


def refs_below(element: ET.Element) -> list[dict[str, str]]:
    refs = []
    for node in element.iter():
        if local(node.tag).casefold() == "ref":
            refs.append({
                key: value for key, value in node.attrib.items()
                if key in {"id", "agencyID", "version", "class"}
            })
    return refs


def inspect_dataflows(client: SDMXClient) -> dict[str, Any]:
    response = client.get(
        DATAFLOW_URL,
        accept="application/vnd.sdmx.structure+xml;version=2.1, application/xml",
    )
    root = ET.fromstring(response.body)
    dataflows = []
    for element in root.iter():
        if local(element.tag).casefold() != "dataflow":
            continue
        names = child_texts(element, "Name")
        title = " ".join(item["text"] for item in names)
        groups = [
            group for group, terms in MATCH_TERMS.items()
            if any(term in title.casefold() for term in terms)
        ]
        dataflows.append({
            "id": element.attrib.get("id", ""),
            "agency_id": element.attrib.get("agencyID", ""),
            "version": element.attrib.get("version", ""),
            "names": names,
            "matched_topics": groups,
            "structure_references": refs_below(element)[:5],
        })
    return {
        "url": DATAFLOW_URL,
        "status": "reachable",
        "http_status": response.status_code,
        "content_type": response.content_type,
        "root_element": local(root.tag),
        "response_bytes": len(response.body),
        "dataflow_count": len(dataflows),
        "relevant_dataflows": [item for item in dataflows if item["matched_topics"]],
        "dataflows_preview": dataflows[:15],
    }


def inspect_structure(client: SDMXClient, domain: str, resource_id: str) -> dict[str, Any]:
    url = f"{BASE}/rest/datastructure/IT1/{resource_id}/latest"
    record: dict[str, Any] = {"domain": domain, "resource_id": resource_id, "url": url}
    try:
        response = client.get(
            url,
            accept="application/vnd.sdmx.structure+xml;version=2.1, application/xml",
        )
        root = ET.fromstring(response.body)
        structures = [
            node for node in root.iter()
            if local(node.tag).casefold() == "datastructure"
        ]
        if not structures:
            raise ValueError("The SDMX response contains no DataStructure element")
        structure = structures[0]
        components = next(
            (node for node in structure if local(node.tag).casefold() == "datastructurecomponents"),
            None,
        )
        dimensions: list[dict[str, Any]] = []
        attributes: list[dict[str, Any]] = []
        measures: list[dict[str, Any]] = []
        if components is not None:
            for section in components:
                section_name = local(section.tag).casefold()
                target = (
                    dimensions if section_name == "dimensionlist"
                    else attributes if section_name == "attributelist"
                    else measures if section_name == "measurelist"
                    else None
                )
                if target is None:
                    continue
                for component in section:
                    item = {
                        "component_type": local(component.tag),
                        "id": component.attrib.get("id", ""),
                        "concept_references": refs_below(component),
                        "codelist_references": [],
                    }
                    for node in component.iter():
                        if local(node.tag).casefold() == "enumeration":
                            item["codelist_references"] = refs_below(node)
                            break
                    target.append(item)
        record.update({
            "status": "reachable",
            "http_status": response.status_code,
            "content_type": response.content_type,
            "structure_id": structure.attrib.get("id", resource_id),
            "structure_version": structure.attrib.get("version", ""),
            "dimensions_in_order": dimensions,
            "attributes": attributes,
            "measures": measures,
        })
    except Exception as exc:
        record.update({
            "status": "error",
            "error_type": type(exc).__name__,
            "error": str(exc)[:700],
        })
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect Istat SDMX metadata.")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    client = SDMXClient(timeout=75)
    dataflow_record: dict[str, Any]
    try:
        dataflow_record = inspect_dataflows(client)
    except Exception as exc:
        dataflow_record = {
            "url": DATAFLOW_URL,
            "status": "error",
            "error_type": type(exc).__name__,
            "error": str(exc)[:700],
        }

    structures = []
    for index, (domain, resource_id) in enumerate(STRUCTURE_TARGETS.items()):
        # Istat documents a strict limit of five requests per minute per IP.
        # Space the DSD requests to respect Istat's strict five-requests-per-minute limit.
        time.sleep(16)
        structures.append(inspect_structure(client, domain, resource_id))

    payload = {
        "dataset_name": "heterosignal_istat_sdmx_dataflow_discovery",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "provider": "Istat",
        "protocol": "SDMX REST",
        "agency_id": "IT1",
        "status": "metadata_discovery_only",
        "dataflow_catalogue": dataflow_record,
        "selected_data_structures": structures,
        "limitations": [
            "A reachable dataflow catalogue or DSD is not observation-level data ingestion.",
            "Exact series keys, units, frequency, time coverage and values still require validation.",
            "No canonical indicator mapping is asserted by this discovery script.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "generated_at_utc": payload["generated_at_utc"],
        "dataflow_catalogue": {
            "status": dataflow_record.get("status"),
            "http_status": dataflow_record.get("http_status"),
            "dataflow_count": dataflow_record.get("dataflow_count"),
            "relevant_dataflows_count": len(dataflow_record.get("relevant_dataflows", [])),
            "error": dataflow_record.get("error"),
        },
        "selected_data_structures": [{
            "domain": item["domain"],
            "resource_id": item["resource_id"],
            "status": item["status"],
            "dimensions": [dimension["id"] for dimension in item.get("dimensions_in_order", [])],
            "error": item.get("error"),
        } for item in structures],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
