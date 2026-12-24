"""Inspect the National Bank of Belgium SDMX dataflow and DSD metadata.

This is a metadata-only discovery step. It deliberately does not download
observations until dimension order and series keys have been verified.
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

BASE = "https://nsidisseminate-stat.nbb.be/rest/v2"
AGENCY = "BE2"
FLOW = "DF_QNA_DISS"
HEADERS = {"Origin": "https://dataexplorer.nbb.be"}
ACCEPT = "application/vnd.sdmx.structure+xml;version=2.1, application/xml"


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def ref_id(element: ET.Element) -> str | None:
    for node in element.iter():
        if local(node.tag) == "Ref":
            return node.attrib.get("id")
    return None


def names(element: ET.Element) -> list[dict[str, str | None]]:
    return [
        {
            "lang": child.attrib.get("{http://www.w3.org/XML/1998/namespace}lang"),
            "name": (child.text or "").strip(),
        }
        for child in element
        if local(child.tag) == "Name" and (child.text or "").strip()
    ]


def fetch_xml(client: SDMXClient, url: str) -> tuple[ET.Element, Any]:
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            return client.fetch_xml(url, accept=ACCEPT, headers=HEADERS)
        except (OSError, urllib.error.URLError, ValueError) as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(4 * (attempt + 1))
    raise last_error  # type: ignore[misc]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    client = SDMXClient(timeout=90)

    flow_url = f"{BASE}/structure/dataflow/{AGENCY}/{FLOW}/latest?references=all"
    payload: dict[str, Any] = {
        "dataset_name": "heterosignal_nbb_belgium_schema_probe",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "provider": "National Bank of Belgium",
        "country": "BEL",
        "dataflow_id": FLOW,
        "status": "metadata_probe",
        "flow_url": flow_url,
    }
    try:
        flow_root, flow_response = fetch_xml(client, flow_url)
        payload["flow_http_status"] = flow_response.status_code
        payload["flow_content_type"] = flow_response.content_type
        flow_record = None
        for element in flow_root.iter():
            if local(element.tag) == "Dataflow" and element.attrib.get("id") == FLOW:
                flow_record = element
                break
        if flow_record is None:
            raise ValueError(f"Dataflow {FLOW} was not present in the SDMX response")

        flow_names = []
        for element in flow_record.iter():
            if local(element.tag) == "Name" and (element.text or "").strip():
                flow_names.append({
                    "lang": element.attrib.get("{http://www.w3.org/XML/1998/namespace}lang"),
                    "name": (element.text or "").strip(),
                })
        payload["dataflow_names"] = flow_names
        dsd_id = None
        for element in flow_record.iter():
            if local(element.tag) in {"Structure", "DataStructure"}:
                dsd_id = ref_id(element)
                if dsd_id:
                    break
        if not dsd_id:
            for element in flow_root.iter():
                if local(element.tag) == "DataStructure":
                    dsd_id = element.attrib.get("id")
                    if dsd_id:
                        break
        payload["datastructure_id"] = dsd_id
        if not dsd_id:
            raise ValueError("Could not resolve the data structure reference from the dataflow response")

        dsd_url = f"{BASE}/structure/datastructure/{AGENCY}/{dsd_id}/latest?references=all"
        payload["datastructure_url"] = dsd_url
        dsd_root, dsd_response = fetch_xml(client, dsd_url)
        payload["dsd_http_status"] = dsd_response.status_code
        components = []
        for element in dsd_root.iter():
            tag = local(element.tag)
            if tag not in {"Dimension", "TimeDimension", "MeasureDimension", "PrimaryMeasure", "Attribute"}:
                continue
            component_id = element.attrib.get("id")
            if not component_id:
                continue
            codelist_id = None
            for child in element.iter():
                if local(child.tag) == "Enumeration":
                    codelist_id = ref_id(child)
                    break
            components.append({
                "type": tag,
                "id": component_id,
                "position": element.attrib.get("position"),
                "codelist_id": codelist_id,
                "concept_id": next((ref_id(child) for child in element if local(child.tag) == "ConceptIdentity"), None),
            })
        payload["components"] = components
        payload["ordered_dimensions"] = [
            item["id"] for item in sorted(
                [c for c in components if c["type"] in {"Dimension", "TimeDimension"}],
                key=lambda c: int(c["position"]) if str(c.get("position", "")).isdigit() else 999,
            )
        ]

        codelists = []
        for element in dsd_root.iter():
            if local(element.tag) != "Codelist":
                continue
            codes = []
            for code in element:
                if local(code.tag) != "Code":
                    continue
                code_names = names(code)
                codes.append({"id": code.attrib.get("id"), "names": code_names})
            codelists.append({
                "id": element.attrib.get("id"),
                "code_count": len(codes),
                "codes_preview": codes[:15],
                "codes": codes[:500],
                "truncated": len(codes) > 500,
            })
        payload["codelists"] = codelists
        payload["status"] = "structure_retrieved"
    except Exception as exc:
        payload["status"] = "error"
        payload["error"] = f"{type(exc).__name__}: {exc}"[:1500]

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": payload["status"],
        "flow_http_status": payload.get("flow_http_status"),
        "dsd_http_status": payload.get("dsd_http_status"),
        "datastructure_id": payload.get("datastructure_id"),
        "ordered_dimensions": payload.get("ordered_dimensions"),
        "codelist_count": len(payload.get("codelists", [])),
        "error": payload.get("error"),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
