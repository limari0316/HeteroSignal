"""Probe real quarterly and annual GDP observations from NBB SDMX."""
from __future__ import annotations

import argparse
import json
import time
import urllib.error
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from heterosignal.sdmx import SDMXClient

BASE = "https://nsidisseminate-stat.nbb.be/rest/v2"
FLOW = "DF_QNA_DISS"
AGENCY = "BE2"
HEADERS = {
    "Origin": "https://dataexplorer.nbb.be",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
}
ACCEPT = "application/vnd.sdmx.genericdata+xml;version=2.1"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    client = SDMXClient(timeout=90)
    probes = [
        {
            "label": "quarterly_real_gdp_chain_linked",
            "key": "Q.2.B1GM.VZ.L.Y",
            "startPeriod": "2000-Q1",
            "endPeriod": "2025-Q4",
        },
        {
            "label": "quarterly_nominal_gdp",
            "key": "Q.2.B1GM.VZ.V.Y",
            "startPeriod": "2000-Q1",
            "endPeriod": "2025-Q4",
        },
        {
            "label": "annual_real_gdp_chain_linked",
            "key": "A.2.B1GM.VZ.L.Y",
            "startPeriod": "2000",
            "endPeriod": "2025",
        },
    ]
    results: list[dict[str, Any]] = []
    for index, probe in enumerate(probes):
        if index:
            time.sleep(3)
        url = (
            f"https://nsidisseminate-stat.nbb.be/rest/data/{FLOW}/{probe['key']}"
            f"?startPeriod={probe['startPeriod']}&endPeriod={probe['endPeriod']}"
        )
        record: dict[str, Any] = {
            "label": probe["label"],
            "key": probe["key"],
            "url": url,
            "status": "not_retrieved",
        }
        try:
            root, response = client.fetch_xml(url, accept=ACCEPT, headers=HEADERS)
            series_nodes = [node for node in root.iter() if node.tag.rsplit("}", 1)[-1] == "Series"]
            observations = []
            for series in series_nodes:
                series_key = {}
                for child in series:
                    if child.tag.rsplit("}", 1)[-1] == "SeriesKey":
                        for value in child:
                            if value.tag.rsplit("}", 1)[-1] == "Value":
                                series_key[value.attrib.get("id", "")] = value.attrib.get("value", "")
                for obs in series:
                    if obs.tag.rsplit("}", 1)[-1] != "Obs":
                        continue
                    item = dict(series_key)
                    for value in obs:
                        tag = value.tag.rsplit("}", 1)[-1]
                        if tag == "ObsDimension":
                            item["TIME_PERIOD"] = value.attrib.get("value")
                        elif tag == "ObsValue":
                            item["OBS_VALUE"] = value.attrib.get("value")
                    if "OBS_VALUE" in item:
                        observations.append(item)
            record.update({
                "http_status": response.status_code,
                "content_type": response.content_type,
                "final_url": response.url,
                "series_count": len(series_nodes),
                "row_count": len(observations),
                "first_period": min((item.get("TIME_PERIOD", "") for item in observations), default=None),
                "last_period": max((item.get("TIME_PERIOD", "") for item in observations), default=None),
                "unique_period_count": len({item.get("TIME_PERIOD") for item in observations}),
                "preview": observations[:5],
                "observations": observations,
                "status": "retrieved_with_records" if observations else "no_observations",
            })
        except Exception as exc:
            record.update({
                "status": "error",
                "error": f"{type(exc).__name__}: {exc}"[:1200],
            })
        results.append(record)

    payload = {
        "dataset_name": "heterosignal_nbb_belgium_gdp_observation_probe",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "provider": "National Bank of Belgium",
        "country": "BEL",
        "dataflow_id": FLOW,
        "datastructure_id": "DS_QNA_DISS",
        "period": "2000-2025",
        "status": (
            "retrieved_with_records"
            if any(item.get("status") == "retrieved_with_records" for item in results)
            else "provider_error"
            if any(item.get("status") == "error" for item in results)
            else "no_observations"
        ),
        "probes": results,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": payload["status"],
        "probes": [
            {k: item.get(k) for k in ("label", "status", "http_status", "row_count", "columns", "error")}
            for item in results
        ],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
