"""Probe Statistics Canada's official full-table CSV downloads for priority indicators."""
from __future__ import annotations

import csv
import io
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import requests

OUT = Path("data/processed")
BASE = "https://www150.statcan.gc.ca/t1/wds/rest"
TABLES = {
    "cpi_monthly": {"pid": "18100004", "table": "18-10-0004-01"},
    "labour_monthly": {"pid": "14100287", "table": "14-10-0287-01"},
    "gdp_quarterly": {"pid": "36100104", "table": "36-10-0104-01"},
}
DIMENSION_CANDIDATES = [
    "GEO", "Geography", "Products and product groups", "Products",
    "Labour force characteristics", "Gender", "Age group", "Prices",
    "Estimates", "Seasonal adjustment",
]


def inspect_csv(binary_stream) -> dict:
    """Inspect a large CSV incrementally without loading its full contents into memory."""
    text = io.TextIOWrapper(binary_stream, encoding="utf-8-sig", newline="")
    reader = csv.DictReader(text)
    fields = reader.fieldnames or []
    counts = {name: set() for name in DIMENSION_CANDIDATES if name in fields}
    rows = 0
    first = None
    last = None
    for row in reader:
        rows += 1
        if first is None:
            first = row
        last = row
        for name in counts:
            value = row.get(name, "")
            if value and len(counts[name]) < 100:
                counts[name].add(value)
    return {
        "columns": fields,
        "rows_scanned": rows,
        "first_row": first,
        "last_row": last,
        "dimension_samples": {k: sorted(v)[:100] for k, v in counts.items()},
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers.update({"User-Agent": "HeteroSignal/0.1 (official statistics research)"})
    result = {
        "country": "CAN",
        "provider": "Statistics Canada",
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "method": "WDS getFullTableDownloadCSV",
        "tables": {},
    }
    for key, spec in TABLES.items():
        pid = spec["pid"]
        endpoint = f"{BASE}/getFullTableDownloadCSV/{pid}/en"
        item = {"pid": pid, "table_number": spec["table"], "request_url": endpoint}
        try:
            response = session.get(endpoint, timeout=60)
            item["http_status"] = response.status_code
            response.raise_for_status()
            payload = response.json()
            item["wds_response"] = payload
            if payload.get("status") != "SUCCESS" or not payload.get("object"):
                raise ValueError(f"WDS did not return SUCCESS: {payload}")
            download_url = payload["object"]
            item["download_url"] = download_url
            archive_response = session.get(download_url, timeout=120)
            item["download_http_status"] = archive_response.status_code
            archive_response.raise_for_status()
            archive = archive_response.content
            if not zipfile.is_zipfile(io.BytesIO(archive)):
                raise ValueError("Full-table response is not a ZIP archive")
            archive_path = OUT / f"statcan_{key}_source.zip"
            archive_path.write_bytes(archive)
            with zipfile.ZipFile(io.BytesIO(archive)) as zf:
                names = zf.namelist()
                data_files = [n for n in names if n.lower().endswith(".csv") and "metadata" not in n.lower()]
                metadata_files = [n for n in names if n.lower().endswith(".csv") and "metadata" in n.lower()]
                if not data_files:
                    raise ValueError(f"No data CSV found in archive: {names}")
                with zf.open(data_files[0]) as data_stream:
                    inspection = inspect_csv(data_stream)
                item.update({
                    "status": "downloaded_and_inspected",
                    "archive": archive_path.name,
                    "archive_bytes": len(archive),
                    "archive_members": names,
                    "data_file": data_files[0],
                    "metadata_files": metadata_files,
                    "inspection": inspection,
                })
        except Exception as exc:
            item.update({"status": "error", "error": f"{type(exc).__name__}: {exc}"})
        result["tables"][key] = item
    path = OUT / "statcan_canada_source_probe.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
