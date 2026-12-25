"""Normalize downloaded Singapore SingStat CPI, labour and GDP tables."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from heterosignal.singapore_official import (
    TABLES,
    normalize_singapore_cpi,
    normalize_singapore_cpi_yoy,
    normalize_singapore_gdp,
    normalize_singapore_lfpr,
    normalize_singapore_unemployment,
    write_singapore_dataset,
)

RAW = Path("data/raw/singapore")
OUT = Path("data/processed")


def load_table(name: str, manifest: dict[str, Any]) -> dict[str, Any]:
    table = manifest["tables"][name]
    path = RAW / f"singstat_{name}_tabledata.json"
    if not path.exists():
        raise FileNotFoundError(f"Missing SingStat table file: {path}")
    payload = json.loads(path.read_text(encoding="utf-8"))
    data = payload.get("Data") or {}
    if len((data.get("row") or [])) != 1:
        raise ValueError(f"SingStat table {TABLES[name]} does not have one selected row")
    columns = data["row"][0].get("columns") or []
    if len(columns) != int(table["period_count"]):
        raise ValueError(f"SingStat table {TABLES[name]} period count differs from manifest")
    return payload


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
    manifest_path = RAW / "singapore_singstat_download_manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Missing SingStat manifest: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    frames = {
        "cpi_monthly": normalize_singapore_cpi(load_table("cpi_monthly", manifest)),
        "cpi_monthly_sa": normalize_singapore_cpi(
            load_table("cpi_monthly_sa", manifest), seasonally_adjusted=True
        ),
        "cpi_yoy_monthly": normalize_singapore_cpi_yoy(load_table("cpi_yoy_monthly", manifest)),
        "unemployment_quarterly_sa": normalize_singapore_unemployment(
            load_table("unemployment_quarterly_sa", manifest)
        ),
        "lfpr_annual": normalize_singapore_lfpr(load_table("lfpr_annual", manifest)),
        "real_gdp_quarterly_sa": normalize_singapore_gdp(
            load_table("real_gdp_quarterly_sa", manifest), real=True
        ),
        "nominal_gdp_quarterly": normalize_singapore_gdp(
            load_table("nominal_gdp_quarterly", manifest), real=False
        ),
    }
    filenames = {
        "cpi_monthly": "singapore_cpi_monthly_integrated.csv",
        "cpi_monthly_sa": "singapore_cpi_monthly_sa_integrated.csv",
        "cpi_yoy_monthly": "singapore_cpi_inflation_yoy_monthly_integrated.csv",
        "unemployment_quarterly_sa": "singapore_unemployment_quarterly_sa_integrated.csv",
        "lfpr_annual": "singapore_labour_force_participation_annual_integrated.csv",
        "real_gdp_quarterly_sa": "singapore_real_gdp_quarterly_sa_integrated.csv",
        "nominal_gdp_quarterly": "singapore_nominal_gdp_quarterly_integrated.csv",
    }

    summaries = {}
    for key, frame in frames.items():
        path = OUT / filenames[key]
        frame.to_csv(path, index=False, date_format="%Y-%m-%d")
        summaries[key] = summarize(frame, path)

    metadata = {
        "country": "SGP",
        "extracted_at_utc": datetime.now(timezone.utc).isoformat(),
        "provider": "Singapore Department of Statistics (SingStat) Table Builder API",
        "authentication": "No API key required for the verified public API calls",
        "tables": manifest["tables"],
        "series": summaries,
        "notes": [
            "CPI All Items is indexed to 2024=100. Both original monthly and seasonally adjusted monthly index series are retained separately.",
            "Monthly CPI inflation is taken from the official SingStat year-on-year percent-change table; it is not derived by HeteroSignal.",
            "Quarterly unemployment is the Total Unemployment Rate, seasonally adjusted, from SingStat table M182342.",
            "Labour-force participation is the resident population aged 15 years and over, measured at end-June each year; it is not the total-population LFPR.",
            "Real GDP uses the 2015 chained-dollar series and is seasonally adjusted. Nominal GDP uses current market prices; the selected table does not state seasonal adjustment.",
            "All raw API responses and normalized CSVs are CI artifacts at this stage; they have not been merged into the global international_indicators.csv panel or Knowledge Graph.",
        ],
    }
    (OUT / "singapore_official_integrated.metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(metadata, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
