"""U.S. Bureau of Labor Statistics Public Data API v1 connector."""

from __future__ import annotations

import json
from urllib.request import Request, urlopen

import pandas as pd

BLS_API_URL = "https://api.bls.gov/publicAPI/v1/timeseries/data/"
BLS_SOURCE = "U.S. Bureau of Labor Statistics Public Data API v1"
OUTPUT_COLUMNS = [
    "country",
    "indicator",
    "date",
    "value",
    "unit",
    "source",
    "source_series_id",
    "series_name",
    "frequency",
    "status",
    "footnotes",
]


def download_bls_monthly_indicators(
    series_definitions: list[dict[str, str]],
    start_year: int,
    end_year: int,
    *,
    timeout: int = 30,
) -> pd.DataFrame:
    """Download up to 25 monthly BLS series for a range of at most 10 years.

    Annual-average period M13 is excluded. Empty or dot-valued observations
    remain missing and are not imputed.
    """
    if not series_definitions:
        raise ValueError("At least one BLS series definition is required")
    if len(series_definitions) > 25:
        raise ValueError("BLS API v1 accepts at most 25 series per request")
    if start_year < 1900 or end_year < start_year or end_year - start_year > 9:
        raise ValueError("BLS API v1 requires a valid range of at most 10 calendar years")
    if timeout <= 0:
        raise ValueError("timeout must be positive")

    required = {"series_id", "indicator", "name", "unit"}
    for definition in series_definitions:
        missing = required.difference(definition)
        if missing:
            raise ValueError(f"BLS series definition is missing fields: {sorted(missing)}")
    series_ids = [item["series_id"] for item in series_definitions]
    if len(set(series_ids)) != len(series_ids):
        raise ValueError("BLS series IDs must be unique")

    body = json.dumps(
        {
            "seriesid": series_ids,
            "startyear": str(start_year),
            "endyear": str(end_year),
        }
    ).encode("utf-8")
    request = Request(
        BLS_API_URL,
        data=body,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "HeteroSignal/0.1 (+https://github.com/limari0316/HeteroSignal)",
        },
        method="POST",
    )
    with urlopen(request, timeout=timeout) as response:
        payload = json.loads(response.read().decode("utf-8"))

    if payload.get("status") != "REQUEST_SUCCEEDED":
        message = "; ".join(str(item) for item in payload.get("message", []))
        raise ValueError(f"BLS API request failed: {message or payload.get('status')}")

    results = payload.get("Results", {}).get("series", [])
    if not isinstance(results, list):
        raise ValueError("Unexpected BLS API response structure")
    definitions_by_id = {item["series_id"]: item for item in series_definitions}
    returned_ids = {item.get("seriesID") for item in results}
    missing_ids = set(series_ids).difference(returned_ids)
    if missing_ids:
        raise ValueError(f"BLS API response omitted requested series: {sorted(missing_ids)}")

    rows: list[dict[str, str | float]] = []
    for result in results:
        series_id = result["seriesID"]
        definition = definitions_by_id[series_id]
        for observation in result.get("data", []):
            period = str(observation.get("period", ""))
            if len(period) != 3 or not period.startswith("M") or not period[1:].isdigit():
                continue
            month = int(period[1:])
            if not 1 <= month <= 12:
                continue

            raw_value = str(observation.get("value", "")).strip()
            if not raw_value or raw_value == ".":
                continue
            value = float(raw_value)
            footnotes = [
                str(note.get("text", "")).strip()
                for note in observation.get("footnotes", [])
                if note and note.get("text")
            ]
            status = (
                "preliminary"
                if any("preliminary" in note.lower() for note in footnotes)
                else "observed"
            )
            rows.append(
                {
                    "country": "USA",
                    "indicator": definition["indicator"],
                    "date": f"{observation['year']}-{month:02d}-01",
                    "value": value,
                    "unit": definition["unit"],
                    "source": BLS_SOURCE,
                    "source_series_id": series_id,
                    "series_name": definition["name"],
                    "frequency": "monthly",
                    "status": status,
                    "footnotes": " | ".join(footnotes),
                }
            )

    if not rows:
        raise ValueError("BLS API returned no usable monthly observations")
    return pd.DataFrame(rows, columns=OUTPUT_COLUMNS).sort_values(
        ["country", "indicator", "date"]
    ).reset_index(drop=True)
