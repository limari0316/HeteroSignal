"""Probe documented public statistical API discovery endpoints."""

from __future__ import annotations

import argparse
import csv
import io
import json
from datetime import datetime, timezone
from pathlib import Path

from heterosignal.sdmx import SDMXClient


def _content_type_matches(actual: str, expected: list[str]) -> bool:
    if not expected:
        return True
    normalized = actual.split(";", 1)[0].strip().lower()
    return any(
        normalized == item.strip().lower()
        or normalized.startswith(item.strip().lower() + "+")
        for item in expected
    )


def _inspect_ons_mm23_csv(body: bytes) -> dict[str, object]:
    text = body.decode("utf-8-sig")
    reader = csv.reader(io.StringIO(text))
    header = next(reader, [])
    target = "CPI INDEX 00: ALL ITEMS 2015=100"
    matching_columns = [index for index, name in enumerate(header) if name.strip() == target]
    if len(matching_columns) != 1:
        raise ValueError(
            f"Expected one ONS CPI all-items index column {target!r}; "
            f"found {len(matching_columns)}"
        )
    column = matching_columns[0]
    first_label = None
    last_label = None
    first_value = None
    last_value = None
    row_count = 0
    sample_rows = []
    for row in reader:
        if not row:
            continue
        if len(row) <= column:
            raise ValueError("ONS MM23 CSV contains a row shorter than its header")
        if not row[0].strip():
            continue
        row_count += 1
        if len(sample_rows) < 20:
            sample_rows.append({"label": row[0].strip(), "value": row[column].strip()})
        if first_label is None:
            first_label, first_value = row[0].strip(), row[column].strip()
        last_label, last_value = row[0].strip(), row[column].strip()
    if row_count == 0:
        raise ValueError("ONS MM23 CSV contains no data rows")
    return {
        "column_count": len(header),
        "data_rows": row_count,
        "date_label_column": header[0],
        "first_row_label": first_label,
        "last_row_label": last_label,
        "first_index_value": first_value,
        "last_index_value": last_value,
        "sample_rows": sample_rows,
        "selected_series_column": target,
    }


def _select_ine_national_overall_cpi_series(body: bytes) -> list[dict[str, object]]:
    payload = json.loads(body.decode("utf-8-sig"))
    if not isinstance(payload, list):
        raise ValueError("INE CPI series catalogue must be a JSON list")
    matches = []
    for item in payload:
        name = str(item.get("Nombre", "")).strip()
        if not name.startswith("National. Overall index."):
            continue
        matches.append({
            "series_id": str(item.get("COD", "")),
            "name": name,
            "unit": str(item.get("T3_Unidad", "")),
            "frequency": str(item.get("T3_Periodicidad", "")),
            "base": str(item.get("T3_Clasificacion", "")),
        })
    return matches


def probe_sources(config_path: Path, output_path: Path) -> dict[str, object]:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    client = SDMXClient(timeout=45)
    results: list[dict[str, object]] = []
    for source in config["sources"]:
        record: dict[str, object] = {
            "source_id": source["source_id"],
            "organization": source["organization"],
            "country": source["country"],
            "protocol": source["protocol"],
            "url": source["discovery_url"],
        }
        try:
            response = client.get(
                source["discovery_url"],
                accept=source.get("accept", "*/*"),
                headers=source.get("headers"),
            )
            expected_types = source.get("expected_content_types", [])
            type_matches = _content_type_matches(response.content_type, expected_types)
            status = (
                "reachable"
                if 200 <= response.status_code < 300 and type_matches
                else "unexpected_content_type"
                if 200 <= response.status_code < 300
                else "http_error"
            )
            record.update(
                {
                    "status": status,
                    "http_status": response.status_code,
                    "content_type": response.content_type,
                    "expected_content_types": expected_types,
                    "content_type_matches": type_matches,
                    "response_bytes": len(response.body),
                    "response_preview": response.body[:50000].decode("utf-8", errors="replace"),
                }
            )
            if source["source_id"] == "gbr_ons_mm23_current_csv" and status == "reachable":
                record["ons_csv_inspection"] = _inspect_ons_mm23_csv(response.body)
            elif source["source_id"].startswith("esp_ine_ipc_series_page") and status == "reachable":
                record["matched_series"] = _select_ine_national_overall_cpi_series(response.body)
        except Exception as exc:  # Keep one provider outage from blocking other probes.
            record.update(
                {
                    "status": "error",
                    "error_type": type(exc).__name__,
                    "error": str(exc)[:500],
                }
            )
        results.append(record)

    metadata: dict[str, object] = {
        "dataset_name": "heterosignal_public_api_probe",
        "probed_at_utc": datetime.now(timezone.utc).isoformat(),
        "configured_sources": len(results),
        "reachable_sources": sum(item["status"] == "reachable" for item in results),
        "failed_sources": sum(item["status"] != "reachable" for item in results),
        "results": results,
        "note": (
            "Reachability is not proof of a complete data integration. "
            "Provider-specific dataflow/table selection, pagination, schema mapping, "
            "licensing and reproducibility checks remain separate steps."
        ),
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(metadata, indent=2, ensure_ascii=False))
    return metadata


def main() -> None:
    parser = argparse.ArgumentParser(description="Probe documented official statistical API endpoints.")
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    probe_sources(args.config, args.output)


if __name__ == "__main__":
    main()
