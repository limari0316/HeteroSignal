"""Inspect the official Istat codelists needed for core macroeconomic series."""
from __future__ import annotations

import argparse
import json
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from heterosignal.sdmx import SDMXClient

BASE = "https://esploradati.istat.it/SDMXWS"
CODELIST_IDS = [
    "CL_FREQ", "CL_ITTER107", "CL_TIPO_DATO_PIL_SEC2010", "CL_VAL",
    "CL_CORREZ", "CL_T_BIS", "CL_TIPO_DATO2", "CL_MISURA1",
    "CL_ECOICOP_2", "CL_TIPO_DATO_FOL", "CL_SEXISTAT1", "CL_ETA1",
]


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def names(element: ET.Element) -> list[dict[str, str]]:
    return [
        {
            "language": node.attrib.get("{http://www.w3.org/XML/1998/namespace}lang", ""),
            "text": " ".join((node.text or "").split()),
        }
        for node in element.iter()
        if local(node.tag).casefold() == "name" and (node.text or "").strip()
    ]


def inspect(client: SDMXClient) -> dict[str, Any]:
    joined = "+".join(CODELIST_IDS)
    url = f"{BASE}/rest/v1/codelist/IT1/{joined}/latest"
    response = client.get(
        url,
        accept="application/vnd.sdmx.structure+xml;version=2.1, application/xml",
    )
    root = ET.fromstring(response.body)
    output = []
    for element in root.iter():
        if local(element.tag).casefold() != "codelist":
            continue
        codes = []
        for node in element:
            if local(node.tag).casefold() != "code":
                continue
            codes.append({
                "id": node.attrib.get("id", ""),
                "names": names(node),
            })
        output.append({
            "id": element.attrib.get("id", ""),
            "agency_id": element.attrib.get("agencyID", ""),
            "version": element.attrib.get("version", ""),
            "names": names(element),
            "code_count": len(codes),
            "codes": codes,
        })
    return {
        "url": url,
        "status": "reachable",
        "http_status": response.status_code,
        "content_type": response.content_type,
        "response_bytes": len(response.body),
        "requested_codelists": CODELIST_IDS,
        "codelist_count": len(output),
        "codelists": output,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect Istat SDMX codelists.")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    client = SDMXClient(timeout=75)
    try:
        result = inspect(client)
    except Exception as exc:
        result = {
            "status": "error",
            "error_type": type(exc).__name__,
            "error": str(exc)[:700],
            "requested_codelists": CODELIST_IDS,
        }
    payload = {
        "dataset_name": "heterosignal_istat_sdmx_codelists",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "provider": "Istat",
        "status": "metadata_discovery_only",
        "result": result,
        "limitations": [
            "Codelists define valid codes; they do not prove data availability for a selected series.",
            "Series keys and observation values must be tested separately.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "generated_at_utc": payload["generated_at_utc"],
        "status": result.get("status"),
        "http_status": result.get("http_status"),
        "codelist_count": result.get("codelist_count"),
        "codelists": [{
            "id": item["id"],
            "code_count": item["code_count"],
            "codes_preview": item["codes"][:8],
        } for item in result.get("codelists", [])],
        "error": result.get("error"),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
