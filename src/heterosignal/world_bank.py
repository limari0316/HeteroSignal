"""Client for the World Bank Indicators API v2.

The client retrieves annual indicator observations and normalises them to
HeteroSignal's long-form economic observation schema. It does not cache data.
"""

from __future__ import annotations

import json
import re
from time import sleep
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import urlopen

import pandas as pd

API_ROOT = "https://api.worldbank.org/v2"
OUTPUT_COLUMNS = ["country", "indicator", "date", "value", "unit", "source"]


def download_world_bank_indicators(
    country_code: str,
    indicator_codes: list[str],
    start_year: int,
    end_year: int,
    *,
    timeout: int = 60,
) -> pd.DataFrame:
    """Download annual observations for one ISO3 country and indicators.

    Null-valued observations are omitted; callers should record retrieval
    dates and review indicator metadata before research use.
    """
    if not re.fullmatch(r"[A-Za-z]{3}", country_code):
        raise ValueError("country_code must be a three-letter ISO3 code")
    if not indicator_codes or any(
        not re.fullmatch(r"[A-Za-z0-9.]+", code) for code in indicator_codes
    ):
        raise ValueError("indicator_codes must contain valid non-empty API codes")
    if start_year < 1960 or end_year < start_year or end_year > 2100:
        raise ValueError("invalid year range")
    if timeout <= 0:
        raise ValueError("timeout must be positive")

    country = quote(country_code.upper(), safe="")
    indicators = ";".join(quote(code, safe=".") for code in indicator_codes)
    rows: list[dict[str, object]] = []
    page = 1
    total_pages = 1

    while page <= total_pages:
        # Keep the World Bank's documented date-range colon literal.
        # Some API gateways reject the percent-encoded form (%3A).
        query = (
            f"date={start_year}:{end_year}&format=json"
            f"&per_page=20000&page={page}&source=2"
        )
        url = f"{API_ROOT}/country/{country}/indicator/{indicators}?{query}"
        for attempt in range(3):
            try:
                with urlopen(url, timeout=timeout) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                break
            except (TimeoutError, URLError):
                if attempt == 2:
                    raise
                sleep(attempt + 1)

        if (
            not isinstance(payload, list)
            or len(payload) != 2
            or not isinstance(payload[0], dict)
        ):
            preview = json.dumps(payload, ensure_ascii=False)[:1200]
            raise ValueError(
                "Unexpected World Bank API response structure; "
                f"response preview: {preview}"
            )
        metadata, records = payload
        total_pages = int(metadata.get("pages", 1))
        if records is None:
            records = []
        if not isinstance(records, list):
            raise ValueError("Unexpected World Bank observations payload")

        for record in records:
            value = record.get("value")
            if value is None:
                continue
            country_meta = record.get("country") or {}
            indicator_meta = record.get("indicator") or {}
            source_meta = record.get("source") or {}
            rows.append(
                {
                    "country": record.get("countryiso3code") or country_meta.get("id"),
                    "indicator": indicator_meta.get("id"),
                    "date": f"{record.get('date')}-01-01",
                    "value": float(value),
                    "unit": record.get("unit") or "",
                    "source": f"World Bank: {source_meta.get('value') or 'World Development Indicators (WDI)'}",
                }
            )
        page += 1

    result = pd.DataFrame(rows, columns=OUTPUT_COLUMNS)
    if not result.empty:
        result = result.sort_values(["country", "indicator", "date"]).reset_index(drop=True)
    return result


def download_world_bank_countries(
    country_codes: list[str],
    indicator_codes: list[str],
    start_year: int,
    end_year: int,
    *,
    timeout: int = 60,
) -> pd.DataFrame:
    """Download and combine the same annual indicators for several ISO3 countries."""
    if not country_codes:
        raise ValueError("country_codes must contain at least one ISO3 code")
    normalised = [code.upper() for code in country_codes]
    if len(set(normalised)) != len(normalised):
        raise ValueError("country_codes must not contain duplicates")
    # Use the efficient multi-indicator endpoint first. If the API rejects
    # the request, retry one indicator at a time to identify the exact failing
    # country/series pair rather than hiding it behind a generic API error.
    frames: list[pd.DataFrame] = []
    for country_code in normalised:
        try:
            frames.append(
                download_world_bank_indicators(
                    country_code, indicator_codes, start_year, end_year, timeout=timeout
                )
            )
        except ValueError as combined_error:
            for indicator_code in indicator_codes:
                try:
                    frames.append(
                        download_world_bank_indicators(
                            country_code, [indicator_code], start_year, end_year,
                            timeout=timeout,
                        )
                    )
                except ValueError as exc:
                    raise ValueError(
                        f"World Bank retrieval failed for country {country_code} "
                        f"and indicator {indicator_code}: {exc}"
                    ) from exc
    combined = pd.concat(frames, ignore_index=True)
    if not combined.empty:
        combined = combined.sort_values(
            ["country", "indicator", "date"]
        ).reset_index(drop=True)
    return combined
