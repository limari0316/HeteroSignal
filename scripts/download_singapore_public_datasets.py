"""Download verified Singapore SingStat table time series and metadata."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

from heterosignal.singapore_official import SINGSTAT_API_BASE, TABLES

RAW = Path("data/raw/singapore")
LIMIT = 3000


def fetch_json(session: requests.Session, url: str, params: dict[str, str] | None = None) -> dict[str, Any]:
    response = session.get(url, params=params or {}, timeout=60)
    response.raise_for_status()
    payload = response.json()
    if payload.get("StatusCode") != 200:
        raise RuntimeError(f"SingStat API returned StatusCode={payload.get('StatusCode')}: {payload.get('Message')}")
    return payload


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (compatible; HeteroSignal/0.1; official statistics research)",
        "Accept": "application/json",
    })
    manifest_tables = {}
    for name, resource_id in TABLES.items():
        metadata_url = f"{SINGSTAT_API_BASE}/metadata/{resource_id}"
        tabledata_url = f"{SINGSTAT_API_BASE}/tabledata/{resource_id}"
        metadata = fetch_json(session, metadata_url)
        tabledata = fetch_json(
            session,
            tabledata_url,
            {"seriesNoORrowNo": "1", "limit": str(LIMIT)},
        )
        data = tabledata.get("Data") or {}
        rows = data.get("row") or []
        if len(rows) != 1 or str(rows[0].get("seriesNo")) != "1":
            raise RuntimeError(f"SingStat {resource_id} did not return exactly one seriesNo=1 row")
        columns = rows[0].get("columns") or []
        if not columns:
            raise RuntimeError(f"SingStat {resource_id} returned no period columns")
        if len(columns) >= LIMIT:
            raise RuntimeError(f"SingStat {resource_id} reached the {LIMIT}-period request limit")
        metadata_path = RAW / f"singstat_{name}_metadata.json"
        tabledata_path = RAW / f"singstat_{name}_tabledata.json"
        metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tabledata_path.write_text(json.dumps(tabledata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        manifest_tables[name] = {
            "resource_id": resource_id,
            "title": data.get("title"),
            "frequency": data.get("frequency"),
            "data_last_updated": data.get("dataLastUpdated"),
            "period_count": len(columns),
            "first_period": columns[0].get("key"),
            "last_period": columns[-1].get("key"),
            "row_text": rows[0].get("rowText"),
            "unit": rows[0].get("uoM"),
            "metadata_file": str(metadata_path),
            "tabledata_file": str(tabledata_path),
            "http_status": 200,
        }
    manifest = {
        "country": "SGP",
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
        "provider": "Singapore Department of Statistics (SingStat) Table Builder API",
        "authentication": "No API key was required for the verified public API calls",
        "request_limit": LIMIT,
        "rate_limit_note": "Official API documentation specifies 100 requests per minute; this workflow makes 14 requests.",
        "tables": manifest_tables,
    }
    manifest_path = RAW / "singapore_singstat_download_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
