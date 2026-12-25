"""Probe ABS official time-series directory metadata and XLSX downloads."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin

import requests
from openpyxl import load_workbook
from xml.etree import ElementTree as ET

OUT = Path("data/processed")
TIMEOUT = 45
HEADERS = {"User-Agent": "HeteroSignal/0.1 (official statistics research)"}
DIRECTORY_URL = "https://abs.gov.au/servlet/TSSearchServlet"
PAGES = [
    {
        "name": "cpi_table_1",
        "catalogue": "6401.0",
        "table_query": '"table 1"',
        "page": "https://www.abs.gov.au/statistics/economy/price-indexes-and-inflation/consumer-price-index-australia/latest-release",
        "direct_candidates": [
            "https://www.abs.gov.au/statistics/economy/price-indexes-and-inflation/consumer-price-index-australia/latest-release/640101.xlsx"
        ],
    },
    {
        "name": "labour_force_table_001",
        "catalogue": "6202.0",
        "table_query": '"table 001"',
        "page": "https://www.abs.gov.au/statistics/labour/employment-and-unemployment/labour-force-australia/latest-release",
        "direct_candidates": [
            "https://www.abs.gov.au/statistics/labour/employment-and-unemployment/labour-force-australia/latest-release/6202001.xlsx"
        ],
    },
]


class Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.items: list[tuple[str, str]] = []
        self.href: str | None = None
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.href = dict(attrs).get("href")
            self.parts = []

    def handle_data(self, data: str) -> None:
        if self.href is not None:
            self.parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.href is not None:
            self.items.append((self.href, " ".join(" ".join(self.parts).split())))
            self.href = None
            self.parts = []


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def query_time_series_directory(session: requests.Session, item: dict) -> dict:
    response = session.get(
        DIRECTORY_URL,
        params={"catno": item["catalogue"], "ttitle": item["table_query"]},
        headers={**HEADERS, "Accept": "application/xml,text/xml,*/*"},
        timeout=TIMEOUT,
    )
    response.raise_for_status()
    root = ET.fromstring(response.content)
    records = []
    candidate_urls = []
    for node in root.iter():
        if local_name(node.tag) != "Series":
            continue
        row = {}
        for child in node:
            key = local_name(child.tag)
            if child.text and child.text.strip():
                row[key] = child.text.strip()
        if row:
            records.append(row)
            for key in ("TableURL", "ProductURL"):
                value = row.get(key)
                if value:
                    candidate_urls.append(urljoin("https://www.abs.gov.au", value))
    return {
        "http_status": response.status_code,
        "series_count_returned": len(records),
        "series_metadata": records[:30],
        "candidate_urls": list(dict.fromkeys(candidate_urls)),
    }


def inspect_xlsx(session: requests.Session, url: str, name: str, index: int) -> dict:
    response = session.get(url, headers=HEADERS, timeout=TIMEOUT)
    response.raise_for_status()
    if not response.content.startswith(b"PK"):
        raise ValueError(f"Download is not an XLSX payload: {response.headers.get('Content-Type')}")
    filename = f"abs_{name}_{index}.xlsx"
    path = OUT / filename
    path.write_bytes(response.content)
    workbook = load_workbook(path, read_only=True, data_only=True)
    sheets = []
    for sheet in workbook.worksheets:
        preview = []
        for row in sheet.iter_rows(min_row=1, max_row=16, values_only=True):
            preview.append([None if value is None else str(value) for value in row[:14]])
        sheets.append({
            "title": sheet.title,
            "max_row": sheet.max_row,
            "max_column": sheet.max_column,
            "preview_first_16_rows_14_cols": preview,
        })
    workbook.close()
    return {
        "download_url": url,
        "http_status": response.status_code,
        "bytes": len(response.content),
        "filename": filename,
        "sheets": sheets,
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    results = []
    for item in PAGES:
        record = {
            "name": item["name"],
            "catalogue": item["catalogue"],
            "page": item["page"],
            "status": "failed",
        }
        candidate_urls = list(item.get("direct_candidates", []))
        try:
            try:
                directory = query_time_series_directory(session, item)
                record["time_series_directory"] = {
                    key: value for key, value in directory.items()
                    if key != "candidate_urls"
                }
                candidate_urls.extend(directory["candidate_urls"])
            except (requests.RequestException, ET.ParseError, ValueError) as exc:
                record["directory_error"] = f"{type(exc).__name__}: {exc}"

            page_error = None
            try:
                page = session.get(item["page"], headers=HEADERS, timeout=TIMEOUT)
                page.raise_for_status()
                parser = Links()
                parser.feed(page.text)
                candidate_urls.extend(
                    urljoin(item["page"], href)
                    for href, label in parser.items
                    if href and ".xlsx" in href.casefold()
                )
            except requests.RequestException as exc:
                page_error = f"{type(exc).__name__}: {exc}"

            candidate_urls = list(dict.fromkeys(candidate_urls))
            inspected = []
            errors = []
            for index, url in enumerate(candidate_urls[:8], start=1):
                try:
                    inspected.append(inspect_xlsx(session, url, item["name"], index))
                except (requests.RequestException, OSError, ValueError) as exc:
                    errors.append({"url": url, "error": f"{type(exc).__name__}: {exc}"})
            record.update({
                "candidate_count": len(candidate_urls),
                "topic_page_error": page_error,
                "download_errors": errors,
                "inspected_downloads": inspected,
                "status": "downloaded_and_opened" if inspected else "metadata_only" if record.get("time_series_directory") else "failed",
            })
        except (requests.RequestException, OSError, ValueError, KeyError) as exc:
            record["error"] = f"{type(exc).__name__}: {exc}"
        results.append(record)

    summary = {
        "provider": "Australian Bureau of Statistics",
        "probed_at_utc": datetime.now(timezone.utc).isoformat(),
        "time_series_directory_url": DIRECTORY_URL,
        "results": results,
        "purpose": "Discover official ABS series metadata and spreadsheet URLs before implementing production extraction.",
    }
    output = OUT / "abs_spreadsheet_fallback_probe.json"
    output.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if not any(result["status"] in {"downloaded_and_opened", "metadata_only"} for result in results):
        raise RuntimeError("ABS Time Series Directory and XLSX probes returned no usable metadata; see probe metadata.")


if __name__ == "__main__":
    main()
