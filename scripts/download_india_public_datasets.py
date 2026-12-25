"""Download India official macroeconomic series from the unauthenticated MoSPI eSankhyiki API."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

RAW = Path("data/raw/india")
BASE = "https://api.mospi.gov.in"
LIMIT = 100

CPI_BASE_PARAMS = {
    "base_year": "2024",
    "state_code": "1",
    "sector_code": "3",
    "division_code": "0",
    "limit": str(LIMIT),
    "format": "JSON",
}
PLFS_ANNUAL_USUAL_PARAMS = {
    "year_type_code": "1",
    "frequency_code": "1",
    "indicator_code": "3",
    "state_code": "99",
    "gender_code": "3",
    "sector_code": "3",
    "age_code": "1",
    "weekly_status_code": "1",
    "limit": str(LIMIT),
    "format": "JSON",
}
PLFS_CALENDAR_CWS_PARAMS = {
    "year_type_code": "2",
    "frequency_code": "1",
    "indicator_code": "3",
    "state_code": "99",
    "gender_code": "3",
    "sector_code": "3",
    "age_code": "1",
    "weekly_status_code": "2",
    "limit": str(LIMIT),
    "format": "JSON",
}
NAS_QUARTERLY_PARAMS = {
    "account_type": "national",
    "base_year": "2022-23",
    "series": "Current",
    "frequency_code": "2",
    "indicator_code": "5",
    "approach_code": "1",
    "limit": str(LIMIT),
    "format": "JSON",
}


def fetch_paginated(
    session: requests.Session,
    name: str,
    url: str,
    params: dict[str, str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    all_rows: list[dict[str, Any]] = []
    pages: list[dict[str, Any]] = []
    page = 1
    total_pages = None
    total_records = None
    while total_pages is None or page <= total_pages:
        response = session.get(url, params={**params, "page": str(page)}, timeout=60)
        response.raise_for_status()
        payload = response.json()
        if payload.get("msg") != "Data fetched successfully":
            raise RuntimeError(f"{name} API page {page} failed: {payload.get('msg') or payload}")
        metadata = payload.get("meta_data") or {}
        if not metadata:
            raise RuntimeError(f"{name} API page {page} has no pagination metadata")
        reported_page = int(metadata.get("page", page))
        reported_pages = int(metadata.get("totalPages", 0))
        reported_records = int(metadata.get("totalRecords", -1))
        if reported_page != page:
            raise RuntimeError(f"{name} API returned page {reported_page} when page {page} was requested")
        if reported_pages < 1 or reported_records < 1:
            raise RuntimeError(f"{name} API returned invalid pagination metadata: {metadata}")
        if total_pages is None:
            total_pages = reported_pages
            total_records = reported_records
        elif total_pages != reported_pages or total_records != reported_records:
            raise RuntimeError(f"{name} pagination metadata changed during download")
        rows = payload.get("data")
        if not isinstance(rows, list):
            raise RuntimeError(f"{name} API page {page} has no data list")
        if not rows:
            raise RuntimeError(f"{name} API page {page} unexpectedly contains no rows")
        raw_path = RAW / f"{name}_page_{page}.json"
        raw_path.parent.mkdir(parents=True, exist_ok=True)
        raw_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        all_rows.extend(rows)
        pages.append({
            "page": page,
            "rows": len(rows),
            "total_pages": total_pages,
            "total_records": total_records,
            "raw_file": str(raw_path),
            "http_status": response.status_code,
        })
        page += 1
    if len(all_rows) != total_records:
        raise RuntimeError(
            f"{name} downloaded {len(all_rows)} rows but API reports {total_records}"
        )
    return all_rows, pages, {"total_records": total_records, "total_pages": total_pages}


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers.update({
        "User-Agent": "HeteroSignal/0.1 (MoSPI open API data extraction)",
        "Accept": "application/json",
    })
    downloads = {}

    for series in ("Back", "Current"):
        params = {**CPI_BASE_PARAMS, "series": series}
        rows, pages, summary = fetch_paginated(
            session, f"india_cpi_{series.lower()}", f"{BASE}/api/cpi/getCPIData", params
        )
        downloads[f"cpi_{series.lower()}"] = {**summary, "pages": pages}

    rows, pages, summary = fetch_paginated(
        session, "india_plfs_annual_usual_ur", f"{BASE}/api/plfs/getData", PLFS_ANNUAL_USUAL_PARAMS
    )
    downloads["plfs_annual_usual_ur"] = {**summary, "pages": pages}

    for code, label in (("1", "lfpr"), ("2", "wpr"), ("3", "ur")):
        params = {"frequency_code": "3", "indicator_code": code, "limit": str(LIMIT), "format": "JSON"}
        rows, pages, summary = fetch_paginated(
            session, f"india_plfs_monthly_{label}", f"{BASE}/api/plfs/getData", params
        )
        downloads[f"plfs_monthly_{label}"] = {**summary, "pages": pages}

    rows, pages, summary = fetch_paginated(
        session, "india_plfs_calendar_cws_ur", f"{BASE}/api/plfs/getData", PLFS_CALENDAR_CWS_PARAMS
    )
    downloads["plfs_calendar_cws_ur"] = {**summary, "pages": pages}

    rows, pages, summary = fetch_paginated(
        session, "india_nas_quarterly_gdp", f"{BASE}/api/nas/getNASData", NAS_QUARTERLY_PARAMS
    )
    downloads["nas_quarterly_gdp"] = {**summary, "pages": pages}

    manifest = {
        "country": "IND",
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
        "provider": "MoSPI eSankhyiki public APIs",
        "authentication": "No API key required according to the official API manuals",
        "page_size": LIMIT,
        "datasets": downloads,
    }
    manifest_path = RAW / "india_mospi_api_download_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
