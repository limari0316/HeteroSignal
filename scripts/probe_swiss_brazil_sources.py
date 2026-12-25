"""Probe official Swiss FSO CPI workbook and Brazil BCB SGS OData metadata.

The Swiss workbook is preserved as a raw source artifact and its workbook
structure is described separately. No observations are normalized until the
source schema and index-base semantics have been explicitly mapped.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests
from openpyxl import load_workbook

OUT = Path("data/processed")
OUT.mkdir(parents=True, exist_ok=True)
TIMEOUT = 45
HEADERS = {"User-Agent": "HeteroSignal/0.1 (official-statistics research)"}


def save_json(name: str, payload: dict) -> None:
    (OUT / name).write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\\n",
        encoding="utf-8",
    )


def inspect_swiss_workbook(path: Path) -> dict:
    """Capture sheet dimensions and a small header/sample window."""
    workbook = load_workbook(path, read_only=True, data_only=True)
    sheets = []
    for ws in workbook.worksheets:
        preview = []
        for row in ws.iter_rows(min_row=1, max_row=min(ws.max_row or 1, 12),
                                min_col=1, max_col=min(ws.max_column or 1, 12),
                                values_only=True):
            preview.append([None if value is None else str(value) for value in row])
        sheets.append({
            "sheet_name": ws.title,
            "max_row": ws.max_row,
            "max_column": ws.max_column,
            "preview_first_12_rows_12_columns": preview,
        })
    workbook.close()
    return {
        "country": "CHE",
        "provider": "Swiss Federal Statistical Office",
        "source_file": str(path),
        "inspected_at_utc": datetime.now(timezone.utc).isoformat(),
        "sheets": sheets,
        "note": "Preview only; values are not yet mapped or normalized.",
    }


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
            try:
                schema = inspect_swiss_workbook(raw)
                save_json("swiss_fso_cpi_workbook_schema.json", schema)
                result["workbook_inspection"] = "success"
                result["sheet_count"] = len(schema["sheets"])
            except Exception as exc:
                result["workbook_inspection"] = "error"
                result["workbook_inspection_error"] = str(exc)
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
        "note": "Metadata probe only; no series IDs or observations inferred. HTTP 403 indicates runner-side access rejection, not proof of global API unavailability.",
    }
    save_json("bcb_sgs_odata_probe.json", payload)
    return payload


def probe_ibge_sidra() -> dict:
    """Check the official IBGE SIDRA historical IPCA index endpoint."""
    url = "https://apisidra.ibge.gov.br/values/t/1737/n1/all/v/2266/p/last%2012"
    payload = {
        "country": "BRA",
        "provider": "Brazilian Institute of Geography and Statistics (IBGE)",
        "dataset": "SIDRA table 1737 — historical IPCA index",
        "variable": "2266 — IPCA index number (December 1993 = 100)",
        "source_url": url,
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    try:
        response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        payload.update(
            http_status=response.status_code,
            content_type=response.headers.get("Content-Type"),
            final_url=response.url,
        )
        if response.ok:
            try:
                rows = response.json()
                if isinstance(rows, list) and rows:
                    payload.update(
                        status="reachable_with_data" if len(rows) > 1 else "reachable_header_only",
                        response_rows=max(len(rows) - 1, 0),
                        response_fields=list(rows[0].keys()) if isinstance(rows[0], dict) else [],
                        first_observation=rows[1] if len(rows) > 1 else None,
                        last_observation=rows[-1] if len(rows) > 1 else None,
                    )
                else:
                    payload.update(status="unexpected_json_shape", response_preview=str(rows)[:1000])
            except ValueError:
                payload.update(status="non_json_response", body_preview=response.text[:1000])
        else:
            payload.update(status="http_error", body_preview=response.text[:1000])
    except requests.RequestException as exc:
        payload.update(status="request_error", error=str(exc))
    save_json("ibge_sidra_ipca_probe.json", payload)
    return payload


if __name__ == "__main__":
    outputs = [probe_swiss(), probe_brazil(), probe_ibge_sidra()]
    print(json.dumps(outputs, ensure_ascii=False, indent=2))
    if outputs[0].get("status") == "request_error":
        sys.exit(1)
