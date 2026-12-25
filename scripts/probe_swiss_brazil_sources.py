"""Probe official Swiss FSO CPI workbook and Brazil BCB SGS OData metadata.

This is a discovery/validation probe: it does not normalize observations until
the source workbook/API schema has been inspected and mapped explicitly.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests

OUT = Path("data/processed")
OUT.mkdir(parents=True, exist_ok=True)
TIMEOUT = 45
HEADERS = {"User-Agent": "HeteroSignal/0.1 (official-statistics research)"}


def save_json(name: str, payload: dict) -> None:
    (OUT / name).write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def probe_swiss() -> dict:
    url = "https://dam-api.bfs.admin.ch/hub/api/dam/assets/37071044/master"
    result = {
        "country": "CHE",
        "provider": "Swiss Federal Statistical Office",
        "source_url": url,
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    try:
        response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        result.update(
            http_status=response.status_code,
            content_type=response.headers.get("Content-Type"),
            content_length=len(response.content),
            final_url=response.url,
        )
        if response.ok and response.content[:2] == b"PK":
            raw = OUT / "swiss_fso_cpi_all_bases_source.xlsx"
            raw.write_bytes(response.content)
            result.update(status="downloaded_xlsx", local_file=str(raw))
        else:
            result["status"] = "download_failed_or_unexpected_content"
            result["body_preview"] = response.text[:500]
    except requests.RequestException as exc:
        result.update(status="request_error", error=str(exc))
    save_json("swiss_fso_cpi_download_probe.json", result)
    return result


def probe_brazil() -> dict:
    base = "https://www3.bcb.gov.br/sgspub/rest/odata"
    urls = {
        "service_root": base,
        "service_document": base + "/",
        "metadata": base + "/$metadata",
        "swagger": "https://www3.bcb.gov.br/sgspub/rest/odata-docs",
    }
    results = []
    for label, url in urls.items():
        item = {"label": label, "url": url}
        try:
            response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
            item.update(
                http_status=response.status_code,
                content_type=response.headers.get("Content-Type"),
                content_length=len(response.content),
                final_url=response.url,
                body_preview=response.text[:1200],
                status="reachable" if response.ok else "http_error",
            )
        except requests.RequestException as exc:
            item.update(status="request_error", error=str(exc))
        results.append(item)
    payload = {
        "country": "BRA",
        "provider": "Banco Central do Brasil — SGS OData",
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "checks": results,
        "note": "Metadata probe only; no series IDs or observations inferred.",
    }
    save_json("bcb_sgs_odata_probe.json", payload)
    return payload


if __name__ == "__main__":
    outputs = [probe_swiss(), probe_brazil()]
    print(json.dumps(outputs, ensure_ascii=False, indent=2))
    if any(x.get("status") == "request_error" for x in outputs[:1]):
        sys.exit(1)
