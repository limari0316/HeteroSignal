"""Small, auditable client for the Banco Central do Brasil SGS OData API.

This module performs discovery and bounded observation probes only. It does not
assign units or admit any BCB series to the canonical national panel.
"""
from __future__ import annotations

from datetime import date
from typing import Any

import requests

BASE_URL = "https://www3.bcb.gov.br/sgspub/rest/odata"
TIMEOUT_SECONDS = 30
PAGE_SIZE = 100
SEARCH_TERMS = ("IPCA", "IBC-Br", "PIB", "desemprego", "Selic")


class BCBAPIError(RuntimeError):
    """Raised when the BCB OData API returns an unusable response."""


def _get_json(session: requests.Session, url: str, params: dict[str, Any] | None = None) -> dict:
    response = session.get(
        url,
        params=params,
        timeout=TIMEOUT_SECONDS,
        headers={"Accept": "application/json", "User-Agent": "HeteroSignal/0.1"},
    )
    response.raise_for_status()
    try:
        payload = response.json()
    except ValueError as exc:
        raise BCBAPIError(f"Expected JSON from {response.url}") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("value"), list):
        raise BCBAPIError(f"Unexpected OData response shape from {response.url}")
    return payload


def search_series(session: requests.Session, term: str, limit: int = 100) -> list[dict]:
    """Search the official /Series catalogue by a literal name fragment."""
    escaped = term.lower().replace("'", "''")
    params = {
        "$filter": f"contains(tolower(Nome),'{escaped}')",
        "$orderby": "Codigo asc",
        "$top": min(limit, PAGE_SIZE),
        "$format": "json",
    }
    payload = _get_json(session, f"{BASE_URL}/Series", params=params)
    rows = payload["value"]
    return rows[:limit]


def fetch_latest_values(session: requests.Session, series_code: int, limit: int = 3) -> list[dict]:
    """Fetch a small newest-first sample; no unit/concept inference is performed."""
    params = {
        "$filter": f"CodigoSerie eq {int(series_code)}",
        "$orderby": "Data desc",
        "$top": int(limit),
        "$format": "json",
    }
    payload = _get_json(session, f"{BASE_URL}/Valores", params=params)
    rows = payload["value"]
    return rows[:limit]


def run_discovery(session: requests.Session | None = None) -> dict:
    """Discover relevant catalogue entries and test a bounded sample of values."""
    session = session or requests.Session()
    checked_at = date.today().isoformat()
    catalogue: list[dict] = []
    errors: list[dict] = []
    seen: set[int] = set()

    for term in SEARCH_TERMS:
        try:
            rows = search_series(session, term, limit=100)
            for row in rows:
                code = row.get("Codigo")
                if code is None:
                    continue
                try:
                    code_int = int(code)
                except (TypeError, ValueError):
                    continue
                if code_int in seen:
                    continue
                seen.add(code_int)
                catalogue.append({
                    "search_term": term,
                    "code": code_int,
                    "name": row.get("Nome"),
                    "status": row.get("Situacao"),
                    "frequency": row.get("Periodicidade"),
                    "last_value_date": row.get("DataUltimoValor"),
                })
        except (requests.RequestException, BCBAPIError) as exc:
            errors.append({"stage": "catalogue", "search_term": term, "error": str(exc)})

    samples: list[dict] = []
    for item in catalogue:
        # Keep the initial probe deliberately small. The catalogue itself is
        # retained in full; only active series with a known last-value date
        # receive a three-observation endpoint probe.
        if str(item.get("status", "")).casefold() not in {"ativa", "active"}:
            continue
        if not item.get("last_value_date"):
            continue
        try:
            values = fetch_latest_values(session, item["code"], limit=3)
            samples.append({
                **item,
                "sample_status": "observations_returned" if values else "empty",
                "sample_count": len(values),
                "sample_values": values,
            })
        except (requests.RequestException, BCBAPIError) as exc:
            samples.append({**item, "sample_status": "request_error", "sample_error": str(exc)})

    return {
        "provider": "Banco Central do Brasil — Sistema Gerenciador de Séries Temporais (SGS)",
        "country": "BRA",
        "api": "OData",
        "base_url": BASE_URL,
        "checked_at": checked_at,
        "search_terms": list(SEARCH_TERMS),
        "catalogue_count": len(catalogue),
        "catalogue": catalogue,
        "sampled_series_count": len(samples),
        "samples": samples,
        "errors": errors,
        "interpretation": (
            "Discovery and three-observation transport probes only. Series names, "
            "frequency and latest date are copied from BCB metadata. Values are "
            "not admitted to canonical datasets until concept, unit, seasonal "
            "adjustment, date coverage and methodology are manually validated."
        ),
    }
