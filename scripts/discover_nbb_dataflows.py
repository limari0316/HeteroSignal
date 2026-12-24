"""Discover the National Bank of Belgium's available SDMX dataflows."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from heterosignal.sdmx import SDMXClient

BASE = "https://nsidisseminate-stat.nbb.be/rest/v2"
AGENCY = "BE2"
HEADERS = {
    "Origin": "https://dataexplorer.nbb.be",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
}
ACCEPT = "application/vnd.sdmx.structure+xml;version=2.1, application/xml"


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    urls = [
        f"https://nsidisseminate-stat.nbb.be/rest/v1/structure/dataflow/{AGENCY}/all/latest?references=none",
        f"{BASE}/structure/dataflow/{AGENCY}/all/latest?references=none",
    ]
    payload: dict[str, Any] = {
        "dataset_name": "heterosignal_nbb_belgium_dataflow_catalogue",
        "provider": "National Bank of Belgium (NBB.Stat)",
        "agency": AGENCY,
        "catalogue_urls_attempted": urls,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "error",
        "attempts": [],
    }
    try:
        client = SDMXClient(timeout=90)
        root = None
        response = None
        for url in urls:
            try:
                root, response = client.fetch_xml(
                    url, accept=ACCEPT, headers=HEADERS
                )
                payload["catalogue_url"] = url
                payload["attempts"].append({"url": url, "status": "xml_retrieved"})
                break
            except Exception as exc:
                payload["attempts"].append({
                    "url": url,
                    "status": "error",
                    "error": f"{type(exc).__name__}: {exc}"[:1000],
                })
        if root is None or response is None:
            raise RuntimeError("No NBB SDMX dataflow catalogue endpoint returned valid XML")
        flows = []
        for element in root.iter():
            if local(element.tag) != "Dataflow":
                continue
            names = [
                {"language": child.attrib.get("{http://www.w3.org/XML/1998/namespace}lang"),
                 "name": (child.text or "").strip()}
                for child in element
                if local(child.tag) == "Name" and (child.text or "").strip()
            ]
            structure_ref = None
            for child in element.iter():
                if local(child.tag) == "Ref":
                    structure_ref = {
                        key: child.attrib.get(key)
                        for key in ("agencyID", "id", "version", "class")
                    }
                    break
            flows.append({
                "id": element.attrib.get("id"),
                "agency_id": element.attrib.get("agencyID"),
                "version": element.attrib.get("version"),
                "names": names,
                "datastructure_ref": structure_ref,
            })
        payload.update({
            "http_status": response.status_code,
            "content_type": response.content_type,
            "flow_count": len(flows),
            "dataflows": flows,
            "status": "catalogue_retrieved" if flows else "no_dataflows",
        })
    except Exception as exc:
        payload["error"] = f"{type(exc).__name__}: {exc}"[:1500]

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": payload["status"],
        "http_status": payload.get("http_status"),
        "flow_count": payload.get("flow_count"),
        "error": payload.get("error"),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
