"""Normalisation helpers for the National Bank of Belgium GDP pilot."""

from __future__ import annotations

import math
import re
from datetime import date
from typing import Any

import pandas as pd

SOURCE_NAME = "National Bank of Belgium (NBB.Stat)"

SERIES_SPECS = {
    "quarterly_real_gdp_chain_linked": {
        "indicator": "real_gdp_level_chain_linked",
        "frequency": "quarterly",
        "price_basis": "chain_linked_volume",
        "unit": "million EUR",
        "reference_year": 2020,
        "adjustment": "seasonally_and_calendar_adjusted",
    },
    "quarterly_nominal_gdp": {
        "indicator": "nominal_gdp_current_prices",
        "frequency": "quarterly",
        "price_basis": "current_prices",
        "unit": "million EUR",
        "reference_year": None,
        "adjustment": "seasonally_and_calendar_adjusted",
    },
    "annual_real_gdp_chain_linked": {
        "indicator": "real_gdp_level_chain_linked",
        "frequency": "annual",
        "price_basis": "chain_linked_volume",
        "unit": "million EUR",
        "reference_year": 2020,
        "adjustment": "seasonally_and_calendar_adjusted",
    },
}


def _period_date(period: str, frequency: str) -> date:
    """Convert SDMX quarterly or annual period labels to ISO period-start dates."""
    if frequency == "quarterly":
        match = re.fullmatch(r"(\\d{4})-Q([1-4])", period)
        if not match:
            raise ValueError(f"Invalid quarterly period: {period}")
        year, quarter = int(match.group(1)), int(match.group(2))
        return date(year, (quarter - 1) * 3 + 1, 1)
    if frequency == "annual":
        if not re.fullmatch(r"\\d{4}", period):
            raise ValueError(f"Invalid annual period: {period}")
        return date(int(period), 1, 1)
    raise ValueError(f"Unsupported frequency: {frequency}")


def normalise_nbb_probe(payload: dict[str, Any]) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Convert the three validated NBB SDMX series into a tidy pilot table."""
    if payload.get("status") != "retrieved_with_records":
        raise ValueError("NBB probe does not report retrieved observations")
    probe_by_label = {item.get("label"): item for item in payload.get("probes", [])}
    rows: list[dict[str, Any]] = []
    retrievals: dict[str, Any] = {}

    for label, spec in SERIES_SPECS.items():
        probe = probe_by_label.get(label)
        if not probe or probe.get("status") != "retrieved_with_records":
            raise ValueError(f"Missing successful NBB series: {label}")
        observations = probe.get("observations")
        if not isinstance(observations, list) or not observations:
            raise ValueError(f"NBB series {label} has no full observation payload")
        if len(observations) != probe.get("row_count"):
            raise ValueError(f"NBB series {label} row count does not match payload")
        seen_periods: set[str] = set()
        for item in observations:
            period = str(item.get("TIME_PERIOD", ""))
            if period in seen_periods:
                raise ValueError(f"Duplicate period {period} in NBB series {label}")
            seen_periods.add(period)
            try:
                value = float(item["OBS_VALUE"])
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(f"Invalid numeric observation in {label}: {item}") from exc
            if not math.isfinite(value):
                raise ValueError(f"Non-finite observation in {label}: {item}")
            expected_key = probe.get("key")
            actual_key = ".".join(
                item.get(dimension, "")
                for dimension in ("FREQ", "ACCOUNT", "INDICATOR", "BRANCH", "PRICES", "ADJUSTMENT")
            )
            if actual_key != expected_key:
                raise ValueError(f"Series key mismatch in {label}: {actual_key} != {expected_key}")
            rows.append({
                "country": "BEL",
                "indicator": spec["indicator"],
                "date": _period_date(period, spec["frequency"]).isoformat(),
                "period": period,
                "frequency": spec["frequency"],
                "value": value,
                "unit": spec["unit"],
                "source": SOURCE_NAME,
                "source_url": probe["url"],
                "series_key": probe["key"],
                "price_basis": spec["price_basis"],
                "reference_year": spec["reference_year"],
                "adjustment": spec["adjustment"],
            })
        ordered = sorted(seen_periods)
        retrievals[label] = {
            "series_key": probe["key"],
            "http_status": probe.get("http_status"),
            "content_type": probe.get("content_type"),
            "observation_count": len(observations),
            "first_period": ordered[0],
            "last_period": ordered[-1],
            "unique_period_count": len(seen_periods),
        }

    frame = pd.DataFrame(rows).sort_values(
        ["indicator", "frequency", "date"]
    ).reset_index(drop=True)
    if frame.duplicated(["country", "indicator", "frequency", "date"]).any():
        raise ValueError("Duplicate country-indicator-frequency-date observations")
    metadata = {
        "dataset_name": "heterosignal_nbb_belgium_gdp_pilot",
        "provider": SOURCE_NAME,
        "provider_standard": "SDMX 2.1 Generic XML",
        "country": "BEL",
        "dataflow_id": "DF_QNA_DISS",
        "datastructure_id": "DS_QNA_DISS",
        "status": "official_source_extracted_and_committed_not_merged_to_canonical_wdi_panel",
        "observation_count": len(frame),
        "series_count": len(retrievals),
        "retrievals": retrievals,
        "methodology": {
            "real_gdp_level_chain_linked": "Chain-linked volume GDP level, million EUR, reference year 2020.",
            "nominal_gdp_current_prices": "GDP at current prices, million EUR.",
            "adjustment": "Y: working-day and seasonally adjusted.",
            "date": "ISO date represents the start of the annual or quarterly observation period; original SDMX period is retained.",
        },
        "limitations": [
            "The pilot is a source-specific dataset and does not overwrite the canonical World Bank panel.",
            "Quarterly and annual GDP levels are retained at their original frequencies and are not mixed.",
            "Chain-linked volume levels and current-price levels are different concepts and must not be compared directly.",
            "NBB levels in million EUR are not directly comparable to WDI growth rates or GDP levels in another currency.",
            "The source may revise historical observations; retrieval timestamps and series keys should be retained when refreshing.",
        ],
    }
    return frame, metadata
