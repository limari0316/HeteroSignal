"""Probe Singapore SingStat and data.gov.sg public data APIs."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

import requests

OUT = Path("data/processed/singapore_official_source_probe.json")
BASE = "https://tablebuilder.singstat.gov.sg/api/table"
SEARCHES = {
    "cpi": "consumer price index",
    "unemployment": "unemployment rate",
    "gdp": "gross domestic product",
    "labour_force": "labour force participation rate",
}


def main() -> None:
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (compatible; HeteroSignal/0.1; official statistics research)",
        "Accept": "application/json",
    })
    results = {}
    for key, keyword in SEARCHES.items():
        url = f"{BASE}/resourceid?keyword={quote(keyword)}&searchOption=title"
        try:
            response = session.get(url, timeout=30)
            response.raise_for_status()
            payload = response.json()
            data = payload.get("Data", {})
            records = data.get("records", []) if isinstance(data, dict) else []
            results[key] = {
                "search_url": response.url,
                "http_status": response.status_code,
                "status_code": payload.get("StatusCode"),
                "message": payload.get("Message"),
                "total": data.get("total") if isinstance(data, dict) else None,
                "records": records[:25],
            }
            for record in records[:25]:
                resource_id = record.get("id")
                if not resource_id:
                    continue
                try:
                    table_response = session.get(
                        f"{BASE}/tabledata/{resource_id}",
                        params={"limit": "2"},
                        timeout=30,
                    )
                    table_response.raise_for_status()
                    table_payload = table_response.json()
                    table_data = table_payload.get("Data", {})
                    results[key].setdefault("table_samples", []).append({
                        "resource_id": resource_id,
                        "title": table_data.get("title") if isinstance(table_data, dict) else None,
                        "frequency": table_data.get("frequency") if isinstance(table_data, dict) else None,
                        "data_last_updated": table_data.get("dataLastUpdated") if isinstance(table_data, dict) else None,
                        "status_code": table_payload.get("StatusCode"),
                        "data_count": table_payload.get("DataCount"),
                        "first_rows": (table_data.get("row") or [])[:2] if isinstance(table_data, dict) else [],
                    })
                except (requests.RequestException, ValueError) as exc:
                    results[key].setdefault("table_errors", []).append({
                        "resource_id": resource_id,
                        "error": f"{type(exc).__name__}: {exc}",
                    })
        except (requests.RequestException, ValueError) as exc:
            results[key] = {"url": url, "error": f"{type(exc).__name__}: {exc}"}

    data_gov = {}
    for name, url in {
        "dataset_search": "https://api-open.data.gov.sg/v1/public/api/datasets?query=consumer%20price%20index",
        "dataset_listing": "https://api-open.data.gov.sg/v1/public/api/datasets",
    }.items():
        try:
            response = session.get(url, timeout=30)
            data_gov[name] = {
                "url": response.url,
                "http_status": response.status_code,
                "content_type": response.headers.get("Content-Type", ""),
                "bytes": len(response.content),
                "body_excerpt": response.text[:500],
            }
        except requests.RequestException as exc:
            data_gov[name] = {"url": url, "error": f"{type(exc).__name__}: {exc}"}

    output = {
        "country": "SGP",
        "probed_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "public API discovery and two-row table samples; no full statistical series extracted",
        "singstat": results,
        "data_gov_sg": data_gov,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
