"""Inspect selected Singapore SingStat CPI, labour and GDP time-series tables."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

import requests

OUT = Path("data/processed/singapore_selected_tables_probe.json")
BASE = "https://tablebuilder.singstat.gov.sg/api/table"
TABLES = {
    "cpi_monthly_2024_base": "M213751",
    "cpi_monthly_sa_2024_base": "M213752",
    "cpi_yoy_monthly_2024_base": "M213781",
    "unemployment_quarterly_sa": "M182342",
    "lfpr_annual_residents_15plus": "M182201",
    "real_gdp_quarterly_sa_2015_chained": "M014812",
    "nominal_gdp_quarterly_current_prices": "M014871",
}
SEARCHES = {
    "nominal_gdp_quarterly_sa": "expenditure on gross domestic product at current prices quarterly seasonally adjusted",
    "cpi_yoy_monthly_sa": "percent change in consumer price index over corresponding period previous year monthly seasonally adjusted",
    "unemployment_monthly_sa": "unemployment rate monthly seasonally adjusted",
}


def main() -> None:
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (compatible; HeteroSignal/0.1; official statistics research)",
        "Accept": "application/json",
    })
    results = {}
    for name, resource_id in TABLES.items():
        record = {"resource_id": resource_id}
        for kind, url, params in (
            ("metadata", f"{BASE}/metadata/{resource_id}", {}),
            ("tabledata", f"{BASE}/tabledata/{resource_id}", {"seriesNoORrowNo": "1", "limit": "3000"}),
        ):
            try:
                response = session.get(url, params=params, timeout=30)
                response.raise_for_status()
                payload = response.json()
                data = payload.get("Data", {})
                record[f"{kind}_http_status"] = response.status_code
                record[f"{kind}_status_code"] = payload.get("StatusCode")
                record[f"{kind}_message"] = payload.get("Message")
                if kind == "metadata":
                    record["metadata_data"] = data
                else:
                    rows = data.get("row", []) if isinstance(data, dict) else []
                    row = rows[0] if rows else {}
                    columns = row.get("columns", [])
                    record.update({
                        "title": data.get("title") if isinstance(data, dict) else None,
                        "frequency": data.get("frequency") if isinstance(data, dict) else None,
                        "data_last_updated": data.get("dataLastUpdated") if isinstance(data, dict) else None,
                        "row_count": len(rows),
                        "series_no": row.get("seriesNo"),
                        "row_text": row.get("rowText"),
                        "unit": row.get("uoM"),
                        "footnote": row.get("footnote"),
                        "period_count": len(columns),
                        "first_periods": columns[:4],
                        "last_periods": columns[-4:],
                    })
            except (requests.RequestException, ValueError) as exc:
                record[f"{kind}_error"] = f"{type(exc).__name__}: {exc}"
        results[name] = record

    searches = {}
    for name, keyword in SEARCHES.items():
        url = f"{BASE}/resourceid?keyword={quote(keyword)}&searchOption=title"
        try:
            response = session.get(url, timeout=30)
            response.raise_for_status()
            payload = response.json()
            data = payload.get("Data", {})
            searches[name] = {
                "http_status": response.status_code,
                "status_code": payload.get("StatusCode"),
                "records": (data.get("records", []) if isinstance(data, dict) else [])[:30],
            }
        except (requests.RequestException, ValueError) as exc:
            searches[name] = {"error": f"{type(exc).__name__}: {exc}"}

    output = {
        "country": "SGP",
        "probed_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "public table metadata and full-series pagination-capacity checks; no normalized datasets created",
        "tables": results,
        "additional_table_searches": searches,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
