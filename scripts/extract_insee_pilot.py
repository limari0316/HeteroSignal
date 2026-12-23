"""Extract validated France pilot series from INSEE BDM by IDBANK.

Raw observations are retained with provider metadata and observation status.
Quarterly and annual GDP growth are kept distinct; monthly HICP index and
year-on-year rate are also kept as separate measures.
"""
from __future__ import annotations

import argparse
import csv
import json
import time
import urllib.error
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from heterosignal.sdmx import SDMXClient

BASE = "https://bdm.insee.fr/series/sdmx/data/SERIES_BDM"
END_YEAR = 2025
SERIES = {
    "unemployment_rate": {
        "idbank": "011818543",
        "frequency": "quarterly",
        "unit": "%",
        "start_period": "2000",
        "aggregation": "mean of four quarterly seasonally adjusted ILO unemployment rates",
    },
    "real_gdp_growth_quarterly": {
        "idbank": "011794844",
        "frequency": "quarterly",
        "unit": "%",
        "start_period": "2000",
        "aggregation": "quarterly growth rate; retained at quarterly frequency",
    },
    "real_gdp_growth_annual": {
        "idbank": "011779995",
        "frequency": "annual",
        "unit": "%",
        "start_period": "2000",
        "aggregation": "direct annual real GDP volume growth rate from INSEE annual national accounts",
    },
    "hicp_index": {
        "idbank": "011812231",
        "frequency": "monthly",
        "unit": "index (2025=100)",
        "start_period": "1999-01",
        "aggregation": "mean of 12 monthly all-items HICP index values",
    },
    "hicp_inflation_yoy": {
        "idbank": "011812232",
        "frequency": "monthly",
        "unit": "%",
        "start_period": "2000-01",
        "aggregation": "mean of 12 monthly year-on-year HICP rates",
    },
}
RAW_FIELDS = [
    "country_code", "indicator", "idbank", "title_en", "title_fr",
    "frequency", "period", "year", "value", "unit", "observation_status",
    "observation_quality", "observation_type", "is_revision",
    "last_update", "source_url", "retrieved_at_utc",
]


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_period(period: str) -> tuple[int, str | None]:
    value = period.strip()
    year = int(value[:4])
    if len(value) == 4:
        return year, None
    if "-Q" in value:
        return year, value[-2:]
    if len(value) == 7 and value[4] == "-":
        return year, value[-2:]
    raise ValueError(f"Unsupported INSEE period format: {period}")


def fetch_series(client: SDMXClient, indicator: str, spec: dict[str, str]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    start = spec["start_period"]
    url = f"{BASE}/{spec['idbank']}?startPeriod={start}&endPeriod={END_YEAR}"
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            root, response = client.fetch_xml(
                url,
                accept="application/vnd.sdmx.structurespecificdata+xml;version=2.1, application/xml",
            )
            last_error = None
            break
        except (OSError, urllib.error.URLError) as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(5 * (attempt + 1))
    if last_error is not None:
        raise last_error

    series_element = next((node for node in root.iter() if local(node.tag) == "Series"), None)
    if series_element is None:
        raise ValueError(f"INSEE response for {spec['idbank']} contains no Series element")
    attributes = dict(series_element.attrib)
    rows: list[dict[str, Any]] = []
    retrieved = datetime.now(timezone.utc).isoformat()
    for obs in series_element:
        if local(obs.tag) != "Obs":
            continue
        attrs = dict(obs.attrib)
        period = attrs.get("TIME_PERIOD")
        if not period:
            continue
        year, _ = parse_period(period)
        if year > END_YEAR:
            continue
        raw_value = attrs.get("OBS_VALUE")
        try:
            value = float(raw_value) if raw_value not in (None, "", "NaN", "nan") else None
        except ValueError as exc:
            raise ValueError(f"Non-numeric INSEE value {raw_value!r} for {period}") from exc
        rows.append({
            "country_code": "FRA",
            "indicator": indicator,
            "idbank": spec["idbank"],
            "title_en": attributes.get("TITLE_EN", ""),
            "title_fr": attributes.get("TITLE_FR", ""),
            "frequency": spec["frequency"],
            "period": period,
            "year": year,
            "value": value,
            "unit": spec["unit"],
            "observation_status": attrs.get("OBS_STATUS"),
            "observation_quality": attrs.get("OBS_QUAL"),
            "observation_type": attrs.get("OBS_TYPE"),
            "is_revision": attrs.get("OBS_REV"),
            "last_update": attributes.get("LAST_UPDATE"),
            "source_url": url,
            "retrieved_at_utc": retrieved,
        })
    rows.sort(key=lambda row: row["period"])
    if not rows:
        raise ValueError(f"INSEE returned no observations for {indicator}")
    meta = {
        "idbank": spec["idbank"],
        "url": url,
        "http_status": response.status_code,
        "frequency": spec["frequency"],
        "title_en": attributes.get("TITLE_EN"),
        "title_fr": attributes.get("TITLE_FR"),
        "last_update": attributes.get("LAST_UPDATE"),
        "observations": len(rows),
        "first_period": rows[0]["period"],
        "last_period": rows[-1]["period"],
        "missing_values": sum(row["value"] is None for row in rows),
    }
    return rows, meta


def annualize(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build annual comparison measures without mixing frequencies."""
    by_indicator: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_indicator[row["indicator"]].append(row)

    annual: list[dict[str, Any]] = []
    for indicator in ("unemployment_rate", "real_gdp_growth_annual"):
        group = by_indicator.get(indicator, [])
        by_year: dict[int, list[dict[str, Any]]] = defaultdict(list)
        for row in group:
            by_year[row["year"]].append(row)
        for year, values in sorted(by_year.items()):
            expected = 4 if indicator == "unemployment_rate" else 1
            if len(values) != expected or any(v["value"] is None for v in values):
                continue
            if indicator == "unemployment_rate":
                periods = {v["period"][-2:] for v in values}
                if periods != {"Q1", "Q2", "Q3", "Q4"}:
                    continue
                value = sum(v["value"] for v in values) / 4
                aggregation = "mean of four quarterly seasonally adjusted rates"
            else:
                value = values[0]["value"]
                aggregation = "direct annual real GDP volume growth rate"
            annual.append({
                "year": year, "country_code": "FRA", "indicator": indicator,
                "annual_value": value, "unit": "%", "observations": expected,
                "aggregation": aggregation,
            })

    hicp_index = by_indicator.get("hicp_index", [])
    hicp_yoy = by_indicator.get("hicp_inflation_yoy", [])
    index_by_year: dict[int, list[dict[str, Any]]] = defaultdict(list)
    yoy_by_year: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for row in hicp_index:
        index_by_year[row["year"]].append(row)
    for row in hicp_yoy:
        yoy_by_year[row["year"]].append(row)

    annual_index: dict[int, float] = {}
    for year, values in sorted(index_by_year.items()):
        if year > END_YEAR or len(values) != 12 or any(v["value"] is None for v in values):
            continue
        months = {v["period"][-2:] for v in values}
        if months != {f"{month:02d}" for month in range(1, 13)}:
            continue
        mean_index = sum(v["value"] for v in values) / 12
        annual_index[year] = mean_index
        annual.append({
            "year": year, "country_code": "FRA", "indicator": "hicp_index_mean",
            "annual_value": mean_index, "unit": "index (2025=100)",
            "observations": 12, "aggregation": "mean of 12 monthly all-items HICP index values",
        })
    for year, values in sorted(yoy_by_year.items()):
        if year > END_YEAR or len(values) != 12 or any(v["value"] is None for v in values):
            continue
        months = {v["period"][-2:] for v in values}
        if months != {f"{month:02d}" for month in range(1, 13)}:
            continue
        annual.append({
            "year": year, "country_code": "FRA", "indicator": "hicp_inflation_yoy_mean",
            "annual_value": sum(v["value"] for v in values) / 12, "unit": "%",
            "observations": 12, "aggregation": "mean of 12 monthly year-on-year HICP rates",
        })
    previous_years = sorted(annual_index)
    for year in previous_years:
        previous = annual_index.get(year - 1)
        if previous is None:
            continue
        annual.append({
            "year": year, "country_code": "FRA",
            "indicator": "hicp_inflation_from_annual_mean_index",
            "annual_value": (annual_index[year] / previous - 1) * 100,
            "unit": "%",
            "observations": 24,
            "aggregation": "percentage change in annual mean HICP index versus previous year",
        })
    return sorted(annual, key=lambda row: (row["year"], row["indicator"]))


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract the France INSEE pilot series.")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    client = SDMXClient(timeout=90)
    all_rows: list[dict[str, Any]] = []
    source_metadata = []
    for indicator, spec in SERIES.items():
        rows, metadata = fetch_series(client, indicator, spec)
        all_rows.extend(rows)
        metadata["indicator"] = indicator
        source_metadata.append(metadata)

    annual_rows = annualize(all_rows)
    write_csv(args.output_dir / "insee_fr_monthly_quarterly_raw.csv", all_rows, RAW_FIELDS)
    write_csv(
        args.output_dir / "insee_fr_annual_pilot.csv",
        annual_rows,
        ["year", "country_code", "indicator", "annual_value", "unit", "observations", "aggregation"],
    )
    metadata = {
        "dataset_name": "heterosignal_insee_france_pilot",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "coverage_target": "2000-2025",
        "status": "official_series_extracted_not_yet_merged_to_canonical_panel",
        "provider": "INSEE BDM",
        "provider_standard": "SDMX 2.1",
        "sources": source_metadata,
        "annual_indicators": sorted({row["indicator"] for row in annual_rows}),
        "annual_rows": len(annual_rows),
        "limitations": [
            "Quarterly unemployment is annualised as the mean of four seasonally adjusted quarterly rates.",
            "Quarterly GDP growth and annual GDP growth are kept as separate series.",
            "HICP index and monthly year-on-year inflation rate are retained separately.",
            "Only complete years are annualised for monthly and quarterly aggregates.",
            "This France pilot is not yet merged into the canonical HeteroSignal panel.",
        ],
    }
    (args.output_dir / "insee_fr_pilot_metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "monthly_quarterly_rows": len(all_rows),
        "annual_rows": len(annual_rows),
        "sources": source_metadata,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
