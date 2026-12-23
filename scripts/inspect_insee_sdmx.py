"""Inspect INSEE BDM SDMX dataflow structures for the France pilot.

This stage downloads structural metadata only. It resolves dimensions, codelist
references and code labels; it does not yet claim that a series is a valid
canonical indicator mapping.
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

DATAFLOWS = {
    "CHOMAGE-TRIM-NATIONAL": "unemployment_rate",
    "CNT-2020-PIB-EQB-RF": "real_gdp_growth",
    "CNA-2020-PIB": "real_gdp_growth_annual_candidate",
    "IPCH-2015": "hicp",
    "IPCH-2025": "hicp_current_base_candidate",
}
SERIES_FILTERS = {
    "CHOMAGE-TRIM-NATIONAL": {"INDICATEUR": "CTTXC"},
    "CNT-2020-PIB-EQB-RF": {
        "INDICATEUR": "CNT-EQUILIBRE_PIB",
    },
    "IPCH-2015": {"INDICATEUR": "IPCH", "COICOP2016": "00"},
    "IPCH-2025": {"INDICATEUR": "IPCH", "COICOP2018": "00"},
}
BASE = "https://bdm.insee.fr/series/sdmx"
MATCH_TERMS = ("chômage", "chomage", "unemployment", "taux", "pib", "gross domestic product", "gdp", "produit intérieur brut", "all items", "ensemble", "france", "indice", "index", "year-on-year", "glissement annuel", "évolution", "growth")


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def text_of(element: ET.Element) -> str:
    return " ".join((node.text or "").strip() for node in element.iter() if (node.text or "").strip())


def ref_id(element: ET.Element) -> str | None:
    for node in element.iter():
        if local(node.tag) == "Ref":
            return node.attrib.get("id")
    return None


def inspect_structure(client: SDMXClient, flow_id: str, indicator: str) -> dict[str, Any]:
    url = f"{BASE}/datastructure/FR1/{flow_id}/1.0?references=all"
    record: dict[str, Any] = {
        "dataflow_id": flow_id,
        "proposed_indicator": indicator,
        "structure_url": url,
    }
    try:
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                root, response = client.fetch_xml(
                    url,
                    accept="application/vnd.sdmx.structure+xml;version=2.1, application/xml",
                )
                last_error = None
                break
            except (OSError, urllib.error.URLError) as exc:
                last_error = exc
                if attempt < 2:
                    time.sleep(5 * (attempt + 1))
        if last_error is not None:
            raise last_error
        record["http_status"] = response.status_code
        record["root_element"] = local(root.tag)

        dimensions: list[dict[str, Any]] = []
        for element in root.iter():
            tag = local(element.tag)
            if tag not in {"Dimension", "TimeDimension", "MeasureDimension", "Attribute"}:
                continue
            if not element.attrib.get("id"):
                continue
            concept = None
            enumeration = None
            for node in element.iter():
                node_tag = local(node.tag)
                if node_tag == "ConceptIdentity":
                    concept = ref_id(node)
                elif node_tag == "Enumeration":
                    enumeration = ref_id(node)
            dimensions.append({
                "component_type": tag,
                "id": element.attrib.get("id"),
                "position": element.attrib.get("position"),
                "concept_id": concept,
                "codelist_id": enumeration,
            })
        record["components"] = dimensions

        codelists: list[dict[str, Any]] = []
        for element in root.iter():
            if local(element.tag) != "Codelist":
                continue
            codes = []
            for code in element:
                if local(code.tag) != "Code":
                    continue
                names = [
                    {"lang": child.attrib.get("{http://www.w3.org/XML/1998/namespace}lang"),
                     "name": (child.text or "").strip()}
                    for child in code
                    if local(child.tag) == "Name" and (child.text or "").strip()
                ]
                codes.append({"id": code.attrib.get("id"), "names": names})
            matched_codes = [
                code for code in codes
                if any(
                    term in (
                        code.get("id", "") + " " + " ".join(
                            name.get("name", "") for name in code.get("names", [])
                        )
                    ).casefold()
                    for term in MATCH_TERMS
                )
            ]
            codelists.append({
                "id": element.attrib.get("id"),
                "name": text_of(element),
                "code_count": len(codes),
                "codes_preview": codes[:8],
                "matched_codes": matched_codes[:250],
                "matched_codes_truncated": len(matched_codes) > 250,
            })
        record["codelists"] = codelists
        record["codelist_count"] = len(codelists)

        # Query only series keys and series attributes for the relevant
        # indicator dimensions. This reveals exact IDBANKs and labels without
        # downloading full observation histories or unrelated series.
        ordered_dimensions = [
            item["id"] for item in dimensions
            if item["component_type"] in {"Dimension", "MeasureDimension"}
        ]
        filter_values = SERIES_FILTERS.get(flow_id, {})
        key_parts = [filter_values.get(dimension, "") for dimension in ordered_dimensions]
        key = ".".join(key_parts)
        series_url = f"{BASE}/data/{flow_id}/{key}?detail=nodata"
        try:
            series_error: Exception | None = None
            for attempt in range(3):
                try:
                    series_root, series_response = client.fetch_xml(
                        series_url,
                        accept="application/vnd.sdmx.structurespecificdata+xml;version=2.1, application/xml",
                    )
                    series_error = None
                    break
                except (OSError, urllib.error.URLError) as exc:
                    series_error = exc
                    if attempt < 2:
                        time.sleep(5 * (attempt + 1))
            if series_error is not None:
                raise series_error
            series = [
                dict(element.attrib)
                for element in series_root.iter()
                if local(element.tag) == "Series"
            ]
            record["series_key_probe"] = {
                "url": series_url,
                "http_status": series_response.status_code,
                "dimensions_order": ordered_dimensions,
                "filters": filter_values,
                "series_count": len(series),
                "series": series[:1000],
                "truncated": len(series) > 1000,
            }
        except Exception as exc:
            record["series_key_probe"] = {
                "url": series_url,
                "filters": filter_values,
                "error": f"{type(exc).__name__}: {exc}"[:1000],
            }
    except Exception as exc:
        record["error"] = f"{type(exc).__name__}: {exc}"[:1000]
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect INSEE BDM SDMX structures.")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    client = SDMXClient(timeout=90)
    flows = [
        inspect_structure(client, flow_id, indicator)
        for flow_id, indicator in DATAFLOWS.items()
    ]
    payload = {
        "dataset_name": "heterosignal_insee_france_schema_probe",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "sdmx_structure_inspection_only_not_observation_extraction",
        "provider": "INSEE BDM",
        "provider_standard": "SDMX 2.1",
        "coverage_target": "2000-2025",
        "dataflows": flows,
        "limitations": [
            "Dataflow labels and DSD dimensions do not alone validate indicator equivalence.",
            "Exact series keys, units, frequency, observation status and historical coverage must be checked before extraction.",
            "Quarterly and annual GDP series must remain separate until an aggregation policy is chosen.",
            "IPCH/HICP and national CPI are distinct measures."
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "generated_at_utc": payload["generated_at_utc"],
        "dataflows": [{
            "dataflow_id": item["dataflow_id"],
            "http_status": item.get("http_status"),
            "components": item.get("components"),
            "codelist_count": item.get("codelist_count"),
            "series_key_probe": {
                "http_status": item.get("series_key_probe", {}).get("http_status"),
                "series_count": item.get("series_key_probe", {}).get("series_count"),
                "error": item.get("series_key_probe", {}).get("error"),
            },
            "error": item.get("error"),
        } for item in flows],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
