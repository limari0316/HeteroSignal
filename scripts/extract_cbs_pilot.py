"""Extract and harmonise a Netherlands CBS monthly pilot (2000-2025).

Raw monthly observations are retained separately. Annual values are derived using
explicit aggregation rules and are NOT automatically merged into the canonical
cross-country panel.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode, urljoin

import pandas as pd

from heterosignal.sdmx import SDMXClient

BASE = "https://opendata.cbs.nl/ODataApi/OData"
START_YEAR = 2000
END_YEAR = 2025
TABLES = {
    "unemployment_rate": {
        "table": "80590ned",
        "start": "2003MM01",
        "filter": "Geslacht eq 'T001038' and Leeftijd eq '52052   '",
        "select": ["Geslacht", "Leeftijd", "Perioden", "Seizoengecorrigeerd_8"],
        "value": "Seizoengecorrigeerd_8",
        "unit": "%",
        "aggregation": "annual arithmetic mean of seasonally adjusted monthly rate",
    },
    "hicp": {
        "table": "86144NED",
        "start": "2000MM01",
        "filter": "Bestedingscategorieen eq 'T001112  '",
        "select": ["Bestedingscategorieen", "Perioden", "HICP_1", "JaarmutatieHICP_5"],
        "value": "HICP_1",
        "unit": "2025=100",
        "yoy": "JaarmutatieHICP_5",
        "aggregation": "annual mean index; annual inflation is percentage change in annual mean index",
    },
    "cpi": {
        "table": "86141NED",
        "start": "2009MM12",
        "filter": "Bestedingscategorieen eq 'T001112  '",
        "select": ["Bestedingscategorieen", "Perioden", "CPI_1", "JaarmutatieCPI_5"],
        "value": "CPI_1",
        "unit": "2025=100",
        "yoy": "JaarmutatieCPI_5",
        "aggregation": "annual mean index; annual inflation is percentage change in annual mean index",
    },
}


def fetch_collection(client: SDMXClient, url: str) -> list[dict]:
    """Fetch an OData collection, following any server-provided next links."""
    rows: list[dict] = []
    next_url: str | None = url
    seen: set[str] = set()
    while next_url:
        if next_url in seen:
            raise RuntimeError(f"OData pagination loop detected: {next_url}")
        seen.add(next_url)
        payload, _ = client.fetch_json(next_url, accept="application/json")
        if not isinstance(payload, dict) or not isinstance(payload.get("value"), list):
            raise ValueError(f"Unexpected OData collection response: {next_url}")
        rows.extend(payload["value"])
        next_url = payload.get("odata.nextLink") or payload.get("@odata.nextLink")
    return rows


def query_url(table: str, entity: str, params: dict[str, str]) -> str:
    return f"{BASE}/{table}/{entity}?{urlencode(params)}"


def extract_table(client: SDMXClient, name: str, spec: dict) -> tuple[pd.DataFrame, dict]:
    table = spec["table"]
    # CBS occasionally returns HTTP 500 for combined dimension/period filters.
    # Filter only on the selected series at the API, then apply the period range
    # locally after retrieving this single monthly series.
    filter_expr = spec["filter"]
    params = {
        "$filter": filter_expr,
        "$select": ",".join(spec["select"]),
        "$format": "json",
    }
    rows = fetch_collection(client, query_url(table, "TypedDataSet", params))
    frame = pd.DataFrame(rows)
    required = set(spec["select"])
    missing_columns = required - set(frame.columns)
    if missing_columns:
        raise ValueError(f"{name}: missing expected columns: {sorted(missing_columns)}")
    if frame.empty:
        raise ValueError(f"{name}: CBS returned no observations")
    frame["Perioden"] = frame["Perioden"].astype(str).str.strip()
    # CBS includes annual summary keys such as YYYYJJ00 alongside monthly keys.
    # This pilot intentionally retains monthly observations only.
    monthly_key = frame["Perioden"].str.fullmatch(r"\d{4}MM\d{2}")
    frame = frame[
        monthly_key
        & (frame["Perioden"] >= spec["start"])
        & (frame["Perioden"] <= f"{END_YEAR}MM12")
    ].copy()
    if frame.empty:
        raise ValueError(f"{name}: no observations within configured period range")
    frame["year"] = frame["Perioden"].str[:4].astype(int)
    frame["month"] = frame["Perioden"].str[6:8].astype(int)
    frame["value"] = pd.to_numeric(frame[spec["value"]], errors="coerce")
    frame["indicator"] = name
    frame["country_code"] = "NLD"
    frame["unit"] = spec["unit"]
    frame["source_table"] = table
    frame["retrieved_at_utc"] = datetime.now(timezone.utc).isoformat()

    if frame.duplicated(["Perioden"]).any():
        duplicates = frame.loc[frame.duplicated(["Perioden"], keep=False), "Perioden"].tolist()
        raise ValueError(f"{name}: duplicate periods returned: {duplicates[:10]}")
    if frame["value"].isna().any():
        bad = frame.loc[frame["value"].isna(), "Perioden"].tolist()
        raise ValueError(f"{name}: missing values for periods: {bad[:10]}")
    if (frame["year"] > END_YEAR).any():
        raise ValueError(f"{name}: observation later than {END_YEAR} found")

    # Retrieve period status labels from the CBS dimension dictionary.
    period_params = {
        "$filter": f"Key ge '{spec['start']}' and Key le '{END_YEAR}MM12'",
        "$select": "Key,Title,Status",
        "$format": "json",
    }
    try:
        period_rows = fetch_collection(client, query_url(table, "Perioden", period_params))
        period_status = pd.DataFrame(period_rows)
        if not period_status.empty and {"Key", "Status"}.issubset(period_status.columns):
            period_status["Key"] = period_status["Key"].astype(str).str.strip()
            frame = frame.merge(
                period_status[["Key", "Status"]].rename(columns={"Key": "Perioden"}),
                on="Perioden", how="left", validate="one_to_one",
            )
    except Exception as exc:
        # Keep the observations, but record the status-dictionary limitation.
        frame["Status"] = pd.NA
        status_error = f"{type(exc).__name__}: {exc}"[:300]
    else:
        status_error = None

    frame = frame.sort_values(["year", "month"]).reset_index(drop=True)
    metadata = {
        "table_id": table,
        "indicator": name,
        "source_period_start": str(frame["Perioden"].iloc[0]),
        "source_period_end": str(frame["Perioden"].iloc[-1]),
        "monthly_rows": int(len(frame)),
        "missing_values": int(frame["value"].isna().sum()),
        "annual_aggregation": spec["aggregation"],
        "status_dictionary_error": status_error,
    }
    return frame, metadata


def annualise(name: str, frame: pd.DataFrame, spec: dict) -> pd.DataFrame:
    grouped = frame.groupby("year", as_index=False).agg(
        annual_value=("value", "mean"),
        monthly_observations=("value", "count"),
    )
    # Do not publish partial-year averages as full annual observations.
    grouped = grouped[grouped["monthly_observations"] == 12].copy()
    grouped["country_code"] = "NLD"
    grouped["indicator"] = name
    grouped["unit"] = spec["unit"] if name == "unemployment_rate" else "2025=100"
    grouped["aggregation"] = "mean of 12 monthly observations"
    if name in {"hicp", "cpi"}:
        # Compare only adjacent calendar years. pandas pct_change() would
        # otherwise compare consecutive rows even when a calendar year is absent.
        annual_values = dict(zip(grouped["year"].astype(int), grouped["annual_value"]))
        grouped["annual_inflation_pct"] = grouped.apply(
            lambda row: (
                (row["annual_value"] / annual_values[int(row["year"]) - 1] - 1) * 100
                if int(row["year"]) - 1 in annual_values
                else pd.NA
            ),
            axis=1,
        )
        grouped["inflation_method"] = "percentage change in annual mean index; requires previous calendar year"
    return grouped.reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    client = SDMXClient(timeout=90)
    monthly_frames = []
    annual_frames = []
    metadata = {
        "dataset_name": "heterosignal_cbs_netherlands_pilot",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "coverage_target": f"{START_YEAR}-{END_YEAR}",
        "status": "official_source_extracted_and_committed_not_merged_to_canonical_wdi_panel",
        "aggregation_policy": {
            "unemployment_rate": "mean of 12 monthly seasonally adjusted rates",
            "hicp_and_cpi": "annual mean index; annual inflation calculated as year-on-year percentage change in annual mean index",
        },
        "sources": [],
        "limitations": [
            "CBS monthly observations are retained separately from annual aggregates.",
            "Only complete calendar years with 12 monthly observations are annualised.",
            "HICP and CPI are separate indicators and must not be conflated.",
            "CBS status labels are preserved where the API exposes them.",
            "This pilot covers the Netherlands only and is not yet part of the canonical panel.",
        ],
    }
    for name, spec in TABLES.items():
        monthly, source_meta = extract_table(client, name, spec)
        annual = annualise(name, monthly, spec)
        monthly_frames.append(monthly)
        annual_frames.append(annual)
        metadata["sources"].append(source_meta)
    monthly_all = pd.concat(monthly_frames, ignore_index=True, sort=False)
    annual_all = pd.concat(annual_frames, ignore_index=True, sort=False)
    monthly_all.to_csv(args.output_dir / "cbs_nld_monthly_raw.csv", index=False)
    annual_all.to_csv(args.output_dir / "cbs_nld_annual_pilot.csv", index=False)
    (args.output_dir / "cbs_nld_pilot_metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "monthly_rows": len(monthly_all),
        "annual_rows": len(annual_all),
        "sources": metadata["sources"],
        "output_files": [
            "cbs_nld_monthly_raw.csv",
            "cbs_nld_annual_pilot.csv",
            "cbs_nld_pilot_metadata.json",
        ],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
