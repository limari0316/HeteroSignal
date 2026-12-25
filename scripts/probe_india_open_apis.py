"""Verify unauthenticated MoSPI CPI, PLFS and NAS APIs using conservative sample queries."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

OUT = Path("data/processed/india_open_api_probe.json")
RAW_DIR = Path("data/raw/india/api_probe")
BASE = "https://api.mospi.gov.in"
REQUESTS = {
    "cpi_2024_base_unfiltered": {
        "url": f"{BASE}/api/cpi/getCPIData",
        "params": {"base_year": "2024", "limit": "100", "format": "JSON"},
    },
    "cpi_2024_base_back_series": {
        "url": f"{BASE}/api/cpi/getCPIData",
        "params": {
            "base_year": "2024",
            "series": "Back",
            "state_code": "1",
            "sector_code": "3",
            "division_code": "0",
            "limit": "100",
            "format": "JSON",
        },
    },
    "cpi_2024_base_back_series_page2": {
        "url": f"{BASE}/api/cpi/getCPIData",
        "params": {
            "base_year": "2024",
            "series": "Back",
            "state_code": "1",
            "sector_code": "3",
            "division_code": "0",
            "limit": "100",
            "page": "2",
            "format": "JSON",
        },
    },
    "cpi_2024_base_all_india_code_1": {
        "url": f"{BASE}/api/cpi/getCPIData",
        "params": {
            "base_year": "2024",
            "series": "Current",
            "state_code": "1",
            "sector_code": "3",
            "division_code": "0",
            "limit": "100",
            "format": "JSON",
        },
    },
    "cpi_2024_base_all_india_code_00_2025": {
        "url": f"{BASE}/api/cpi/getCPIData",
        "params": {
            "base_year": "2024",
            "series": "Current",
            "year": "2025",
            "state_code": "00",
            "sector_code": "3",
            "division_code": "0",
            "limit": "100",
            "format": "JSON",
        },
    },
    "plfs_annual_ur_all_india_total": {
        "url": f"{BASE}/api/plfs/getData",
        "params": {
            "year_type_code": "1",
            "frequency_code": "1",
            "indicator_code": "3",
            "state_code": "99",
            "gender_code": "3",
            "sector_code": "3",
            "age_code": "1",
            "weekly_status_code": "1",
            "religion_code": "1",
            "social_group_code": "1",
            "general_education_code": "0",
            "limit": "100",
            "format": "JSON",
        },
    },
    "plfs_monthly_lfpr_minimal": {
        "url": f"{BASE}/api/plfs/getData",
        "params": {"frequency_code": "3", "indicator_code": "1", "limit": "100", "format": "JSON"},
    },
    "plfs_monthly_wpr_minimal": {
        "url": f"{BASE}/api/plfs/getData",
        "params": {"frequency_code": "3", "indicator_code": "2", "limit": "100", "format": "JSON"},
    },
    "plfs_monthly_ur_minimal": {
        "url": f"{BASE}/api/plfs/getData",
        "params": {"frequency_code": "3", "indicator_code": "3", "limit": "100", "format": "JSON"},
    },
    "plfs_monthly_ur_all_india_latest_month": {
        "url": f"{BASE}/api/plfs/getData",
        "params": {
            "year_type_code": "2",
            "frequency_code": "3",
            "indicator_code": "3",
            "state_code": "99",
            "gender_code": "3",
            "sector_code": "3",
            "age_code": "1",
            "weekly_status_code": "2",
            "month_code": "11",
            "limit": "100",
            "format": "JSON",
        },
    },
    "plfs_calendar_year_ur_all_india": {
        "url": f"{BASE}/api/plfs/getData",
        "params": {
            "year_type_code": "2",
            "frequency_code": "1",
            "indicator_code": "3",
            "state_code": "99",
            "gender_code": "3",
            "sector_code": "3",
            "age_code": "1",
            "weekly_status_code": "2",
            "limit": "100",
            "format": "JSON",
        },
    },
    "plfs_monthly_ur_all_india": {
        "url": f"{BASE}/api/plfs/getData",
        "params": {
            "year_type_code": "2",
            "frequency_code": "3",
            "indicator_code": "3",
            "state_code": "99",
            "gender_code": "3",
            "sector_code": "3",
            "age_code": "1",
            "weekly_status_code": "2",
            "religion_code": "1",
            "social_group_code": "1",
            "general_education_code": "0",
            "limit": "100",
            "format": "JSON",
        },
    },
    "nas_quarterly_gdp_back_series": {
        "url": f"{BASE}/api/nas/getNASData",
        "params": {
            "account_type": "national",
            "base_year": "2022-23",
            "series": "Back",
            "frequency_code": "2",
            "indicator_code": "5",
            "approach_code": "1",
            "limit": "100",
            "format": "JSON",
        },
    },
    "nas_quarterly_gdp_constant_price": {
        "url": f"{BASE}/api/nas/getNASData",
        "params": {
            "account_type": "national",
            "base_year": "2022-23",
            "series": "Current",
            "frequency_code": "2",
            "indicator_code": "5",
            "approach_code": "1",
            "limit": "100",
            "format": "JSON",
        },
    },
}


def summarize_payload(payload: Any) -> dict:
    if isinstance(payload, list):
        return {
            "top_level_type": "list",
            "row_count": len(payload),
            "keys": sorted(payload[0].keys()) if payload and isinstance(payload[0], dict) else [],
            "sample": payload[:3],
        }
    if isinstance(payload, dict):
        summary = {"top_level_type": "object", "keys": sorted(payload.keys())}
        for key, value in payload.items():
            if isinstance(value, list):
                summary["data_key"] = key
                summary["row_count"] = len(value)
                summary["row_keys"] = sorted(value[0].keys()) if value and isinstance(value[0], dict) else []
                summary["sample"] = value[:3]
                break
        for key in ("meta_data", "msg", "message", "error", "statusCode"):
            if key in payload:
                summary[key] = payload[key]
        return summary
    return {"top_level_type": type(payload).__name__, "sample": str(payload)[:500]}


def main() -> None:
    session = requests.Session()
    session.headers.update({
        "User-Agent": "HeteroSignal/0.1 (official MoSPI API verification)",
        "Accept": "application/json",
    })
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    results = {}
    for name, spec in REQUESTS.items():
        try:
            response = session.get(spec["url"], params=spec["params"], timeout=45)
            record = {
                "url": response.url,
                "http_status": response.status_code,
                "content_type": response.headers.get("Content-Type", ""),
                "bytes": len(response.content),
            }
            try:
                payload = response.json()
                raw_path = RAW_DIR / f"{name}.json"
                raw_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                record["payload_summary"] = summarize_payload(payload)
                record["raw_file"] = str(raw_path)
            except ValueError:
                record["body_excerpt"] = response.text[:1000]
            results[name] = record
        except requests.RequestException as exc:
            results[name] = {"error": f"{type(exc).__name__}: {exc}"}
    output = {
        "country": "IND",
        "probed_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "unauthenticated sample API calls; limited response samples, not yet validated national datasets",
        "results": results,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
