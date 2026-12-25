"""Normalize downloaded India MoSPI CPI, PLFS and National Accounts API payloads."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from heterosignal.india_official import (
    normalize_india_cpi,
    normalize_india_nas,
    normalize_india_plfs,
    normalize_india_plfs_calendar_cws,
    normalize_india_plfs_monthly,
    write_india_dataset,
)

RAW = Path("data/raw/india")
OUT = Path("data/processed")


def load_pages(dataset_name: str, manifest: dict[str, Any]) -> list[dict[str, Any]]:
    dataset = manifest["datasets"][dataset_name]
    payloads = []
    for page in range(1, int(dataset["total_pages"]) + 1):
        path = RAW / f"india_{dataset_name}_page_{page}.json"
        if not path.exists():
            raise FileNotFoundError(f"Missing India source API page: {path}")
        payloads.append(json.loads(path.read_text(encoding="utf-8")))
    return payloads


def summarize(frame, output_path: Path) -> dict[str, Any]:
    return {
        "observations": len(frame),
        "first_date": frame["date"].min().strftime("%Y-%m-%d"),
        "last_date": frame["date"].max().strftime("%Y-%m-%d"),
        "first_value": float(frame.iloc[0]["value"]),
        "last_value": float(frame.iloc[-1]["value"]),
        "minimum": float(frame["value"].min()),
        "maximum": float(frame["value"].max()),
        "duplicate_dates": int(frame["date"].duplicated().sum()),
        "missing_date_or_value": int(frame[["date", "value"]].isna().any(axis=1).sum()),
        "output_file": str(output_path),
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    manifest_path = RAW / "india_mospi_api_download_manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Missing India download manifest: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    cpi_index, cpi_inflation, cpi_metadata = normalize_india_cpi(
        load_pages("cpi_back", manifest),
        load_pages("cpi_current", manifest),
    )
    annual_pages = load_pages("plfs_annual_usual_ur", manifest)
    annual_payload = {
        **annual_pages[0],
        "data": [row for page in annual_pages for row in page.get("data", [])],
    }
    plfs_annual, plfs_annual_metadata = normalize_india_plfs(annual_payload)
    monthly_rows = {}
    for code, label in (("1", "lfpr"), ("2", "wpr"), ("3", "ur")):
        monthly_rows[code] = [
            row
            for payload in load_pages(f"plfs_monthly_{label}", manifest)
            for row in payload.get("data", [])
        ]
    plfs_monthly = normalize_india_plfs_monthly(monthly_rows)
    plfs_calendar_cws, plfs_calendar_metadata = normalize_india_plfs_calendar_cws(
        load_pages("plfs_calendar_cws_ur", manifest)[0]
    )
    gdp_real, gdp_nominal, gdp_metadata = normalize_india_nas(
        load_pages("nas_quarterly_gdp", manifest)[0]
    )

    datasets = {
        "cpi_index": (cpi_index, "india_cpi_monthly_integrated.csv"),
        "cpi_inflation_derived": (cpi_inflation, "india_cpi_inflation_monthly_integrated.csv"),
        "plfs_annual_usual_ur": (plfs_annual, "india_unemployment_annual_usual_status_integrated.csv"),
        "plfs_annual_cws_ur": (plfs_calendar_cws, "india_unemployment_annual_cws_integrated.csv"),
        "plfs_monthly_lfpr": (
            plfs_monthly["labour_force_participation_rate_plfs_monthly_15plus"],
            "india_labour_force_participation_monthly_integrated.csv",
        ),
        "plfs_monthly_wpr": (
            plfs_monthly["worker_population_ratio_plfs_monthly_15plus"],
            "india_worker_population_ratio_monthly_integrated.csv",
        ),
        "plfs_monthly_ur": (
            plfs_monthly["unemployment_rate_plfs_monthly_cws_15plus"],
            "india_unemployment_monthly_cws_integrated.csv",
        ),
        "gdp_real": (gdp_real, "india_real_gdp_quarterly_integrated.csv"),
        "gdp_nominal": (gdp_nominal, "india_nominal_gdp_quarterly_integrated.csv"),
    }

    summaries = {}
    for key, (frame, filename) in datasets.items():
        path = OUT / filename
        write_india_dataset(frame, path)
        summaries[key] = summarize(frame, path)

    metadata = {
        "country": "IND",
        "extracted_at_utc": datetime.now(timezone.utc).isoformat(),
        "provider": "Ministry of Statistics and Programme Implementation (MoSPI), eSankhyiki",
        "method": "Unauthenticated official REST API; page size 100; all response pages downloaded and checked against totalRecords.",
        "series": summaries,
        "cpi": cpi_metadata,
        "plfs_annual_usual_status": plfs_annual_metadata,
        "plfs_annual_calendar_cws": plfs_calendar_metadata,
        "nas": gdp_metadata,
        "notes": [
            "CPI All-items index uses the 2024=100 base. The official Back series (2013-01 to 2024-12) and Current series (2025-01 onward) are preserved in the series_variant column and have no overlapping months.",
            "CPI YoY inflation is calculated from the continuous index as 100 * (index[t] / index[t-12] - 1). The API's own inflation field is missing for 2025; calculated values reconcile with non-null API values within 0.20 percentage points.",
            "PLFS annual usual-status unemployment is PS+SS, age 15+, All India, person, rural+urban, July-June agriculture year. Do not splice with calendar-year CWS or monthly CWS series.",
            "PLFS calendar-year CWS annual unemployment and monthly CWS LFPR/WPR/UR are separate series. The survey design and reporting cycle changed from January 2025; the monthly API currently returns observations from 2025-04 through 2026-11; no Jan-Mar 2025 rows were returned.",
            "PLFS monthly records are retrieved without demographic filters and filtered locally to All India, persons, age 15+, rural+urban to avoid the API filter combination returning no data.",
            "NAS GDP is national quarterly GDP under the 2022-23 base series. Real GDP uses constant_price; nominal GDP uses current_price. Units are INR crore. Seasonal adjustment is not stated by the API and is not assumed.",
            "All normalized outputs are CI artifacts at this stage; they have not been merged into international_indicators.csv or the Knowledge Graph.",
        ],
    }
    (OUT / "india_official_integrated.metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(metadata, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
