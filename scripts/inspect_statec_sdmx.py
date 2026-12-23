"""Inspect STATEC LUSTAT SDMX structures and series keys for Luxembourg.

The workflow records metadata and key candidates only; it does not yet
download full observation histories or certify canonical indicator mappings.
"""
from __future__ import annotations

import json
import time
import urllib.error
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from heterosignal.sdmx import SDMXClient

BASE = "https://lustat.statec.lu/rest"
DATAFLOWS = {
    "DF_B3019": "unemployment_rate_candidate",
    "DSD_ECOICOP_PRIX@DF_E5400": "hicp_candidate",
    "DF_E2103": "real_gdp_growth_contribution_candidate",
    "DF_E2102": "real_gdp_growth_rate_candidate",
}
MATCH_TERMS = (
    "unemployment", "jobless", "rate", "chômage", "chomage",
    "gdp", "gross domestic product", "real", "volume", "growth",
    "hicp", "harmonised", "harmonized", "consumer price",
    "all items", "total", "luxembourg", "annual", "quarterly",
    "monthly", "percent", "percentage",
)


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def node_text(element: ET.Element) -> str:
    return " ".join(
        (node.text or "").strip()
        for node in element.iter()
        if (node.text or "").strip()
    )


def fetch_retry(client: SDMXClient, url: str, accept: str):
    last_error = None
    for attempt in range(4):
        try:
            return client.fetch_xml(url, accept=accept)
        except (OSError, urllib.error.URLError, ValueError) as exc:
            last_error = exc
            if attempt < 3:
                time.sleep(4 * (attempt + 1))
    raise last_error  # type: ignore[misc]


def inspect_flow(client: SDMXClient, flow_id: str, proposed: str) -> dict[str, Any]:
    structure_url = f"{BASE}/dataflow/LU1/{flow_id}/?references=all"
    record: dict[str, Any] = {
        "dataflow_id": flow_id,
        "proposed_indicator": proposed,
        "structure_url": structure_url,
    }
    try:
        root, response = fetch_retry(
            client,
            structure_url,
            "application/vnd.sdmx.structure+xml;version=2.1, application/xml",
        )
        record["http_status"] = response.status_code
        record["root_element"] = local(root.tag)

        components = []
        for element in root.iter():
            tag = local(element.tag)
            if tag not in {"Dimension", "TimeDimension", "MeasureDimension", "Attribute"}:
                continue
            if not element.attrib.get("id"):
                continue
            codelist_id = None
            for child in element.iter():
                if local(child.tag) == "Enumeration":
                    for ref in child.iter():
                        if local(ref.tag) == "Ref":
                            codelist_id = ref.attrib.get("id")
                            break
            components.append({
                "component_type": tag,
                "id": element.attrib.get("id"),
                "position": element.attrib.get("position"),
                "codelist_id": codelist_id,
            })
        record["components"] = components

        codelists = []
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
            matched = [
                code for code in codes
                if any(term in (
                    (code.get("id") or "") + " " +
                    " ".join(item["name"] for item in code["names"])
                ).casefold() for term in MATCH_TERMS)
            ]
            codelists.append({
                "id": element.attrib.get("id"),
                "code_count": len(codes),
                "codes_preview": codes[:10],
                "matched_codes": matched[:300],
                "matched_codes_truncated": len(matched) > 300,
            })
        record["codelists"] = codelists
        record["codelist_count"] = len(codelists)

        # The all-key probe asks STATEC for series metadata without observations.
        # This exposes exact dimensional keys and labels for later filtering.
        series_url = f"{BASE}/data/LU1,{flow_id}/all?detail=nodata"
        try:
            series_root, series_response = fetch_retry(
                client,
                series_url,
                "application/vnd.sdmx.data+compact-2.1, application/vnd.sdmx.data+xml;version=2.1, application/xml",
            )
            series = []
            for element in series_root.iter():
                if local(element.tag) in {"Series", "SeriesKey"}:
                    series.append({
                        "element": local(element.tag),
                        "attributes": dict(element.attrib),
                        "children": [
                            {"tag": local(child.tag), "attributes": dict(child.attrib),
                             "text": (child.text or "").strip()}
                            for child in list(element)[:30]
                        ],
                    })
            record["series_key_probe"] = {
                "url": series_url,
                "http_status": series_response.status_code,
                "content_type": series_response.content_type,
                "series_count": len(series),
                "series": series[:2500],
                "truncated": len(series) > 2500,
            }
        except Exception as exc:
            record["series_key_probe"] = {
                "url": series_url,
                "error": f"{type(exc).__name__}: {exc}"[:1200],
            }

        # Fetch exact all-items / total series candidates to verify that the
        # service returns observations and to establish real time coverage.
        target_keys = {
            "DF_B3019": ["C11.M"],
            "DF_E2103": ["r25.A"],
            "DF_E2102": ["A.L24"],
            "DSD_ECOICOP_PRIX@DF_E5400": ["IND.IPCH.M.CP00.2015._Z"],
        }.get(flow_id, [])
        observations = []
        for target_key in target_keys:
            data_url = (
                f"{BASE}/data/LU1,{flow_id}/{target_key}"
                "?startPeriod=2000&endPeriod=2025&detail=full"
            )
            try:
                data_root, data_response = fetch_retry(
                    client,
                    data_url,
                    "application/vnd.sdmx.data+compact-2.1, application/vnd.sdmx.data+xml;version=2.1, application/xml",
                )
                series_rows = []
                for series_element in data_root.iter():
                    if local(series_element.tag) != "Series":
                        continue
                    series_attrs = dict(series_element.attrib)
                    obs_rows = []
                    for obs_element in series_element.iter():
                        if local(obs_element.tag) != "Obs":
                            continue
                        row = dict(obs_element.attrib)
                        for value_element in obs_element.iter():
                            tag = local(value_element.tag)
                            value = value_element.attrib.get("value")
                            if value is not None:
                                if tag in {"ObsDimension", "Time"}:
                                    row["TIME_PERIOD"] = value
                                elif tag in {"ObsValue", "Value"}:
                                    row["OBS_VALUE"] = value
                                elif tag in {"Attributes", "Attribute"}:
                                    attribute_id = value_element.attrib.get("id")
                                    if attribute_id:
                                        row[attribute_id] = value
                        obs_rows.append(row)
                    series_rows.append({
                        "series_attributes": series_attrs,
                        "observation_count": len(obs_rows),
                        "first_observations": obs_rows[:3],
                        "last_observations": obs_rows[-3:],
                        "first_period": next((o.get("TIME_PERIOD") for o in obs_rows if o.get("TIME_PERIOD")), None),
                        "last_period": next((o.get("TIME_PERIOD") for o in reversed(obs_rows) if o.get("TIME_PERIOD")), None),
                    })
                observations.append({
                    "key": target_key,
                    "url": data_url,
                    "http_status": data_response.status_code,
                    "content_type": data_response.content_type,
                    "series": series_rows,
                })

                # Cross-check actual numeric values through STATEC's SDMX-CSV
                # representation; this avoids mistaking observation attributes
                # (for example DECIMALS or OBS_STATUS) for the value itself.
                csv_accept = (
                    "application/vnd.sdmx.data+csv;urn=true;"
                    "file=true;labels=both"
                )
                csv_frame, csv_response = client.fetch_csv(
                    data_url,
                    accept=csv_accept,
                )
                observations.append({
                    "key": target_key,
                    "representation": "sdmx_csv",
                    "url": data_url,
                    "http_status": csv_response.status_code,
                    "content_type": csv_response.content_type,
                    "columns": list(csv_frame.columns),
                    "row_count": len(csv_frame),
                    "first_rows": csv_frame.head(3).where(
                        csv_frame.notna(), None
                    ).to_dict(orient="records"),
                    "last_rows": csv_frame.tail(3).where(
                        csv_frame.notna(), None
                    ).to_dict(orient="records"),
                })
            except Exception as exc:
                observations.append({
                    "key": target_key,
                    "url": data_url,
                    "error": f"{type(exc).__name__}: {exc}"[:1200],
                })
        record["observation_probe"] = observations
    except Exception as exc:
        record["error"] = f"{type(exc).__name__}: {exc}"[:1200]
    return record


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description="Inspect STATEC LUSTAT SDMX structures.")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    client = SDMXClient(timeout=120)
    flows = [inspect_flow(client, flow_id, indicator)
             for flow_id, indicator in DATAFLOWS.items()]
    payload = {
        "dataset_name": "heterosignal_statec_luxembourg_schema_probe",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "sdmx_structure_and_series_key_inspection_only",
        "provider": "STATEC LUSTAT",
        "provider_standard": "SDMX REST",
        "coverage_target": "2000-2025",
        "dataflows": flows,
        "limitations": [
            "Candidate dataflow IDs and labels are not validated indicator mappings.",
            "Exact geography, population, unit, frequency and seasonal adjustment must be resolved from series metadata.",
            "A contribution to GDP growth is not interchangeable with the GDP growth rate.",
            "Monthly, quarterly and annual observations must remain distinct until aggregation rules are tested.",
            "HICP index levels and annual inflation rates must remain separate series."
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
