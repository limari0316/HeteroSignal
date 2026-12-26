"""Probe documented public statistical API discovery endpoints."""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import re
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from openpyxl import load_workbook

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
    monthly: list[tuple[datetime, float]] = []
    for row in reader:
        if not row or len(row) <= column:
            continue
        label = row[0].strip()
        try:
            period = datetime.strptime(label, "%Y %b")
        except ValueError:
            continue
        raw_value = row[column].strip()
        if not raw_value:
            continue
        try:
            value = float(raw_value)
        except ValueError as exc:
            raise ValueError(f"ONS CPI value is not numeric for {label}: {raw_value!r}") from exc
        if not math.isfinite(value):
            raise ValueError(f"ONS CPI value is not finite for {label}")
        monthly.append((period, value))
    if not monthly:
        raise ValueError("ONS MM23 CSV contains no monthly CPI all-items observations")
    monthly.sort(key=lambda item: item[0])
    labels = [period.strftime("%Y-%m") for period, _ in monthly]
    first = monthly[0][0]
    last = monthly[-1][0]
    expected_months = (last.year - first.year) * 12 + last.month - first.month + 1
    unique_months = len(set(labels))
    return {
        "column_count": len(header),
        "monthly_observations": len(monthly),
        "first_month": labels[0],
        "last_month": labels[-1],
        "first_index_value": monthly[0][1],
        "last_index_value": monthly[-1][1],
        "duplicate_months": len(labels) - unique_months,
        "missing_months_within_range": expected_months - unique_months,
        "selected_series_column": target,
    }


def _inspect_austria_vpi_csv(body: bytes) -> dict[str, object]:
    reader = csv.DictReader(
        io.StringIO(body.decode("utf-8-sig")),
        delimiter=";",
    )
    required = {
        "C-VPIZR-0",
        "C-VPICOICOP18_5-0",
        "F-VPIMZBM",
        "F-VPIPZVM",
        "F-VPIPZVJM",
    }
    missing = sorted(required - set(reader.fieldnames or []))
    if missing:
        raise ValueError(f"Statistics Austria VPI CSV missing columns: {missing}")

    observations = []
    for row in reader:
        if row["C-VPICOICOP18_5-0"].strip() != "VPICOICOP18-0":
            continue
        period_code = row["C-VPIZR-0"].strip()
        if not period_code.startswith("VPIZR-"):
            raise ValueError(f"Unexpected Austria VPI period code: {period_code!r}")
        month_code = period_code.removeprefix("VPIZR-")
        if len(month_code) != 6 or not month_code.isdigit():
            continue
        period = datetime.strptime(month_code, "%Y%m")
        values = {}
        for column in ("F-VPIMZBM", "F-VPIPZVM", "F-VPIPZVJM"):
            raw = row[column].strip()
            try:
                value = float(raw.replace(",", "."))
            except ValueError as exc:
                raise ValueError(f"Non-numeric Austria VPI value for {period_code}: {raw!r}") from exc
            if not math.isfinite(value):
                raise ValueError(f"Non-finite Austria VPI value for {period_code}")
            values[column] = value
        observations.append((period, values))

    if not observations:
        raise ValueError("Statistics Austria VPI CSV has no all-items observations")
    observations.sort(key=lambda item: item[0])
    labels = [period.strftime("%Y-%m") for period, _ in observations]
    unique = len(set(labels))
    first, last = observations[0], observations[-1]
    expected = (last[0].year - first[0].year) * 12 + last[0].month - first[0].month + 1
    return {
        "monthly_observations": len(observations),
        "first_month": labels[0],
        "last_month": labels[-1],
        "first_index_value": first[1]["F-VPIMZBM"],
        "last_index_value": last[1]["F-VPIMZBM"],
        "first_monthly_change_percent": first[1]["F-VPIPZVM"],
        "last_monthly_change_percent": last[1]["F-VPIPZVM"],
        "first_annual_change_percent": first[1]["F-VPIPZVJM"],
        "last_annual_change_percent": last[1]["F-VPIPZVJM"],
        "duplicate_months": len(labels) - unique,
        "missing_months_within_range": expected - unique,
        "selected_coicop_code": "VPICOICOP18-0",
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



def _request_source(source: dict[str, object], client: SDMXClient):
    method = str(source.get("method", "GET")).upper()
    if method == "GET":
        return client.get(
            source["discovery_url"],
            accept=source.get("accept", "*/*"),
            headers=source.get("headers"),
        )
    if method != "POST":
        raise ValueError(f"Unsupported probe method: {method}")

    body = json.dumps(source.get("body_json", {})).encode("utf-8")
    headers = {
        "Accept": source.get("accept", "application/json"),
        "Content-Type": source.get("content_type", "application/json"),
        "User-Agent": "HeteroSignal public API probe/1.0",
    }
    headers.update(source.get("headers", {}))
    request = Request(
        source["discovery_url"], data=body, headers=headers, method="POST"
    )
    try:
        with urlopen(request, timeout=45) as response:
            return SimpleNamespace(
                status_code=response.status,
                content_type=response.headers.get_content_type(),
                body=response.read(),
            )
    except HTTPError as exc:
        return SimpleNamespace(
            status_code=exc.code,
            content_type=exc.headers.get_content_type() if exc.headers else "",
            body=exc.read(),
        )


def _inspect_bls_v1_response(body: bytes) -> dict[str, object]:
    payload = json.loads(body.decode("utf-8-sig"))
    if payload.get("status") != "REQUEST_SUCCEEDED":
        raise ValueError(
            f"BLS API did not succeed: {payload.get('status')}; "
            f"{payload.get('message', [])}"
        )
    series_items = payload.get("Results", {}).get("series", [])
    inspected = {}
    for series in series_items:
        series_id = str(series.get("seriesID", ""))
        monthly = []
        for item in series.get("data", []):
            period_code = str(item.get("period", ""))
            if len(period_code) != 3 or not period_code.startswith("M"):
                continue
            month = int(period_code[1:])
            if not 1 <= month <= 12:
                continue
            period = datetime(int(item["year"]), month, 1)
            raw = str(item.get("value", "")).strip()
            if raw in {"", "-", "N.A."}:
                continue
            value = float(raw.replace(",", ""))
            if not math.isfinite(value):
                raise ValueError(f"BLS {series_id}: non-finite value for {period:%Y-%m}")
            monthly.append((period, value))
        monthly.sort(key=lambda pair: pair[0])
        if not monthly:
            raise ValueError(f"BLS {series_id}: no monthly observations")
        labels = [period.strftime("%Y-%m") for period, _ in monthly]
        unique = len(set(labels))
        first, last = monthly[0][0], monthly[-1][0]
        expected = (last.year - first.year) * 12 + last.month - first.month + 1
        present = set(labels)
        missing_months = []
        year, month = first.year, first.month
        while (year, month) <= (last.year, last.month):
            label = f"{year:04d}-{month:02d}"
            if label not in present:
                missing_months.append(label)
            month += 1
            if month == 13:
                month = 1
                year += 1
        inspected[series_id] = {
            "monthly_observations": len(monthly),
            "first_month": labels[0],
            "last_month": labels[-1],
            "first_value": monthly[0][1],
            "last_value": monthly[-1][1],
            "duplicate_months": len(labels) - unique,
            "missing_months_within_range": expected - unique,
            "missing_months": missing_months,
        }
    if not inspected:
        raise ValueError("BLS API response contains no series")
    return {"series": inspected}


def _inspect_eurostat_jsonstat(body: bytes) -> dict[str, object]:
    payload = json.loads(body.decode("utf-8-sig"))
    dimensions = payload.get("dimension", {})
    summaries = {}
    for dimension_id in payload.get("id", []):
        dimension = dimensions.get(dimension_id, {})
        category = dimension.get("category", {})
        index = category.get("index", {})
        labels = category.get("label", {})
        ordered = sorted(index.items(), key=lambda item: item[1])
        summaries[dimension_id] = {
            "label": dimension.get("label", ""),
            "category_count": len(ordered),
            "first_categories": [
                {"code": code, "label": labels.get(code, "")}
                for code, _ in ordered[:15]
            ],
            "last_categories": [
                {"code": code, "label": labels.get(code, "")}
                for code, _ in ordered[-3:]
            ],
        }
    values = payload.get("value", {})
    value_count = len(values) if isinstance(values, (dict, list)) else 0
    return {
        "dataset_label": payload.get("label", ""),
        "dataset_updated": payload.get("updated", ""),
        "dimension_ids": payload.get("id", []),
        "dimension_sizes": payload.get("size", []),
        "dimensions": summaries,
        "value_count": value_count,
        "first_values": list(values.items())[:8] if isinstance(values, dict) else values[:8],
    }


def _inspect_oecd_sdmx_json(body: bytes) -> dict[str, object]:
    payload = json.loads(body.decode("utf-8-sig"))
    data = payload.get("data", {})
    structures = data.get("structures", [])
    datasets = data.get("dataSets", [])
    if not structures or not datasets:
        raise ValueError("OECD SDMX-JSON response has no structure or dataset")
    observation_dimensions = (
        structures[0].get("dimensions", {}).get("observation", [])
    )
    dimension_summary = []
    time_values = []
    for dimension in observation_dimensions:
        values = dimension.get("values", [])
        summary = {
            "id": dimension.get("id", ""),
            "name": dimension.get("name", ""),
            "count": len(values),
            "first_values": [
                {"id": item.get("id", ""), "name": item.get("name", "")}
                for item in values[:8]
            ],
        }
        dimension_summary.append(summary)
        if dimension.get("id") in {"TIME_PERIOD", "TIME"}:
            time_values = [item.get("id", "") for item in values]
    observations = datasets[0].get("observations", {})
    first = list(observations.items())[:5]
    return {
        "dimension_summary": dimension_summary,
        "observation_count": len(observations),
        "time_count": len(time_values),
        "first_time_periods": time_values[:3],
        "last_time_periods": time_values[-3:],
        "first_observations": first,
    }


def _inspect_cbr_category_json(body: bytes) -> dict[str, object]:
    payload = json.loads(body.decode("utf-8-sig"))
    rows = payload.get("category", payload if isinstance(payload, list) else [])
    matches = []
    for row in rows:
        text_value = " ".join(
            str(row.get(key, "")) for key in ("category_name", "indicator_name", "link")
        ).lower()
        if any(term in text_value for term in ("инфляц", "ставк", "inflation", "key rate")):
            matches.append(row)
    return {
        "category_rows": len(rows),
        "matching_indicators": matches,
    }


def _inspect_cbr_inflation_html(body: bytes) -> dict[str, object]:
    html = body.decode("utf-8", errors="replace")
    links = re.findall(
        r"""href=["']([^"']*DownloadExcel[^"']*)["']""",
        html,
        flags=re.IGNORECASE,
    )
    table_dates = re.findall(r">((?:[0-3]?[0-9]\.[01]?[0-9]\.20[0-9]{2}|[01]?[0-9]\.20[0-9]{2}))<", html)
    return {
        "xlsx_links": links[:5],
        "table_date_labels": table_dates[:5],
        "table_date_label_count": len(table_dates),
        "has_rosstat_source": "rosstat" in html.lower(),
    }


def _inspect_cbr_xlsx(body: bytes) -> dict[str, object]:
    workbook = load_workbook(BytesIO(body), read_only=True, data_only=True)
    sheets = {}
    for worksheet in workbook.worksheets:
        if hasattr(worksheet, "reset_dimensions"):
            worksheet.reset_dimensions()
        rows = []
        row_count = 0
        for row in worksheet.iter_rows(values_only=True):
            row_count += 1
            if len(rows) < 6:
                rows.append([None if value is None else str(value) for value in row[:8]])
        sheets[worksheet.title] = {
            "row_count": row_count,
            "first_rows": rows,
        }
    workbook.close()
    return {"sheet_names": list(sheets), "sheets": sheets}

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
            "method": str(source.get("method", "GET")).upper(),
        }
        try:
            response = _request_source(source, client)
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
            if source["source_id"] == "cbr_statistics_categories" and status == "reachable":
                record["cbr_category_inspection"] = _inspect_cbr_category_json(response.body)
            elif source["source_id"] == "cbr_inflation_key_rate_page" and status == "reachable":
                record["cbr_page_inspection"] = _inspect_cbr_inflation_html(response.body)
            elif source["source_id"].startswith("cbr_inflation_xlsx") and status == "reachable":
                record["cbr_xlsx_inspection"] = _inspect_cbr_xlsx(response.body)
            elif source["source_id"].startswith("oecd_") and status == "reachable":
                record["oecd_inspection"] = _inspect_oecd_sdmx_json(response.body)
            elif source["source_id"].startswith("eurostat_") and status == "reachable":
                record["eurostat_inspection"] = _inspect_eurostat_jsonstat(response.body)
            elif source["source_id"].startswith("usa_bls_api") and status == "reachable":
                record["bls_api_inspection"] = _inspect_bls_v1_response(response.body)
            elif source["source_id"] == "gbr_ons_mm23_current_csv" and status == "reachable":
                record["ons_csv_inspection"] = _inspect_ons_mm23_csv(response.body)
            elif source["source_id"].startswith("aut_statistik_vpi") and source["source_id"].endswith("_csv") and status == "reachable":
                record["austria_vpi_inspection"] = _inspect_austria_vpi_csv(response.body)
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
