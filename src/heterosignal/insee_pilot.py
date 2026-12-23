"""Pure annual aggregation helpers for the INSEE France pilot."""
from __future__ import annotations

from collections import defaultdict
from typing import Any

END_YEAR = 2025


def annualize(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build annual comparison measures without mixing source frequencies."""
    by_indicator: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_indicator[row["indicator"]].append(row)

    annual: list[dict[str, Any]] = []
    for indicator in ("unemployment_rate", "real_gdp_growth_annual"):
        by_year: dict[int, list[dict[str, Any]]] = defaultdict(list)
        for row in by_indicator.get(indicator, []):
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

    index_by_year: dict[int, list[dict[str, Any]]] = defaultdict(list)
    yoy_by_year: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for row in by_indicator.get("hicp_index", []):
        index_by_year[row["year"]].append(row)
    for row in by_indicator.get("hicp_inflation_yoy", []):
        yoy_by_year[row["year"]].append(row)

    annual_index: dict[int, float] = {}
    for year, values in sorted(index_by_year.items()):
        if year > END_YEAR or len(values) != 12 or any(v["value"] is None for v in values):
            continue
        if {v["period"][-2:] for v in values} != {f"{m:02d}" for m in range(1, 13)}:
            continue
        mean_index = sum(v["value"] for v in values) / 12
        annual_index[year] = mean_index
        if year >= 2000:
            annual.append({
                "year": year, "country_code": "FRA", "indicator": "hicp_index_mean",
                "annual_value": mean_index, "unit": "index (2025=100)",
                "observations": 12, "aggregation": "mean of 12 monthly all-items HICP index values",
            })
    for year, values in sorted(yoy_by_year.items()):
        if year > END_YEAR or len(values) != 12 or any(v["value"] is None for v in values):
            continue
        if {v["period"][-2:] for v in values} != {f"{m:02d}" for m in range(1, 13)}:
            continue
        annual.append({
            "year": year, "country_code": "FRA", "indicator": "hicp_inflation_yoy_mean",
            "annual_value": sum(v["value"] for v in values) / 12, "unit": "%",
            "observations": 12, "aggregation": "mean of 12 monthly year-on-year HICP rates",
        })
    for year in sorted(annual_index):
        previous = annual_index.get(year - 1)
        if previous is None:
            continue
        annual.append({
            "year": year, "country_code": "FRA",
            "indicator": "hicp_inflation_from_annual_mean_index",
            "annual_value": (annual_index[year] / previous - 1) * 100,
            "unit": "%", "observations": 24,
            "aggregation": "percentage change in annual mean HICP index versus previous year",
        })
    return sorted(annual, key=lambda row: (row["year"], row["indicator"]))
