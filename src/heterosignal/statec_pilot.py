"""STATEC Luxembourg pilot extraction and annual harmonisation."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import pandas as pd

from heterosignal.sdmx import SDMXClient

BASE = "https://lustat.statec.lu/rest/data/LU1"
CSV_ACCEPT = "application/vnd.sdmx.data+csv;urn=true;file=true;labels=both"

SERIES = {
    "unemployment_rate": {
        "dataflow": "DF_B3019",
        "key": "C11.M",
        "frequency": "monthly",
        "unit": "percent",
        "definition": "Unemployment rate, seasonally adjusted",
    },
    "hicp_index": {
        "dataflow": "DSD_ECOICOP_PRIX@DF_E5400",
        "key": "IND.IPCH.M.CP00.2015._Z",
        "frequency": "monthly",
        "unit": "index_2015_100",
        "definition": "HICP all items, ECOICOP v1, 2015=100",
    },
    "real_gdp_growth": {
        "dataflow": "DF_E2102",
        "key": "A.L24",
        "frequency": "annual",
        "unit": "percent_change_chain_linked_volumes",
        "definition": "GDP at market prices, annual change in chain-linked volumes",
    },
}


def _find_column(frame: pd.DataFrame, prefix: str) -> str:
    matches = [column for column in frame.columns if column == prefix or column.startswith(prefix + ":")]
    if len(matches) != 1:
        raise ValueError(f"Expected one {prefix} column, found {matches}")
    return matches[0]


def normalise_sdmx_csv(frame: pd.DataFrame, indicator: str) -> pd.DataFrame:
    """Return a consistent long-form observation table while retaining source labels."""
    period_col = _find_column(frame, "TIME_PERIOD")
    value_col = _find_column(frame, "OBS_VALUE")
    result = pd.DataFrame({
        "period": frame[period_col].astype(str),
        "value": pd.to_numeric(frame[value_col], errors="coerce"),
    })
    result["indicator"] = indicator
    result["year"] = result["period"].str[:4].astype(int)
    result["source_label"] = ""
    for column in frame.columns:
        if column.startswith(("SPECIFICATION:", "MEASURE:", "LABELS:")):
            result["source_label"] = frame[column].fillna("").astype(str)
            break
    if result["value"].isna().any():
        raise ValueError(f"{indicator} contains missing or non-numeric observations")
    if result["period"].duplicated().any():
        raise ValueError(f"{indicator} contains duplicate periods")
    return result


def build_annual_panel(raw: pd.DataFrame) -> pd.DataFrame:
    """Aggregate monthly series by calendar-year mean; retain direct annual GDP growth."""
    required = {"period", "value", "indicator", "year"}
    if not required.issubset(raw.columns):
        raise ValueError(f"raw observations missing columns: {sorted(required - set(raw.columns))}")

    monthly = raw[raw["indicator"].isin(["unemployment_rate", "hicp_index"])].copy()
    counts = monthly.groupby(["indicator", "year"])["value"].count().unstack("indicator")
    monthly_annual = monthly.groupby(["indicator", "year"])["value"].mean().unstack("indicator")
    monthly_annual["unemployment_months"] = counts.get("unemployment_rate")
    monthly_annual["hicp_months"] = counts.get("hicp_index")

    # Year-on-year inflation is calculated from monthly HICP index levels.
    hicp = raw[raw["indicator"] == "hicp_index"].sort_values("period").copy()
    hicp["inflation_yoy"] = hicp["value"].pct_change(12) * 100
    inflation = hicp.groupby("year")["inflation_yoy"].mean().rename("hicp_inflation_yoy_mean")

    gdp = raw[raw["indicator"] == "real_gdp_growth"][["year", "value"]].rename(
        columns={"value": "real_gdp_growth"}
    )
    if gdp["year"].duplicated().any():
        raise ValueError("real GDP growth must have one direct annual observation per year")

    annual = monthly_annual.join(inflation, how="outer").reset_index()
    annual = annual.merge(gdp, on="year", how="outer")
    annual.insert(0, "country", "LUX")
    annual = annual.rename(columns={
        "unemployment_rate": "unemployment_rate_mean",
        "hicp_index": "hicp_index_mean_2015_100",
    })
    annual["unemployment_months"] = annual["unemployment_months"].fillna(0).astype(int)
    annual["hicp_months"] = annual["hicp_months"].fillna(0).astype(int)
    annual["complete_unemployment_year"] = annual["unemployment_months"].eq(12)
    annual["complete_hicp_year"] = annual["hicp_months"].eq(12)
    annual = annual.sort_values("year").reset_index(drop=True)
    return annual


def extract_statec(client: SDMXClient | None = None) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Download validated candidate series from STATEC as SDMX-CSV."""
    client = client or SDMXClient(timeout=120)
    observations = []
    retrievals = {}
    for indicator, spec in SERIES.items():
        url = f"{BASE},{spec['dataflow']}/{spec['key']}?startPeriod=2000&endPeriod=2025&detail=full"
        frame, response = client.fetch_csv(url, accept=CSV_ACCEPT)
        normalised = normalise_sdmx_csv(frame, indicator)
        observations.append(normalised)
        retrievals[indicator] = {
            "url": response.url,
            "http_status": response.status_code,
            "content_type": response.content_type,
            "row_count": len(normalised),
            "first_period": normalised["period"].min(),
            "last_period": normalised["period"].max(),
            "series": spec,
        }
    raw = pd.concat(observations, ignore_index=True).sort_values(["indicator", "period"])
    annual = build_annual_panel(raw)
    metadata = {
        "dataset_name": "heterosignal_statec_luxembourg_pilot",
        "provider": "STATEC LUSTAT",
        "provider_standard": "SDMX REST / SDMX-CSV",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "coverage_target": "2000-2025",
        "status": "official_source_extracted_and_committed_not_merged_to_canonical_wdi_panel",
        "raw_observations": len(raw),
        "annual_rows": len(annual),
        "retrievals": retrievals,
        "aggregation": {
            "unemployment_rate_mean": "Arithmetic mean of 12 monthly seasonally adjusted observations; incomplete years retained and flagged.",
            "hicp_index_mean_2015_100": "Arithmetic mean of 12 monthly all-items HICP index levels; incomplete years retained and flagged.",
            "hicp_inflation_yoy_mean": "Mean of monthly year-on-year percentage changes calculated from HICP index levels; first 12 months have no derived rate.",
            "real_gdp_growth": "Direct annual percentage change in chain-linked volumes; never aggregated from nominal GDP or contributions.",
        },
        "limitations": [
            "The annual table is a provider-specific pilot, not yet merged into the canonical WDI panel.",
            "STATEC HICP uses 2015=100 and ECOICOP v1; methodology and base-year differences must be reconciled before cross-country modelling.",
            "Derived monthly HICP year-on-year rates are not a provider-published annual rate series.",
            "Annual unemployment is the mean of monthly seasonally adjusted rates; retain source frequency and aggregation method.",
        ],
    }
    return raw, metadata
