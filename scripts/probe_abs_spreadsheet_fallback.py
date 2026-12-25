"""Probe ABS official XLSX downloads as a fallback to the intermittently failing SDMX API."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin

import requests
from openpyxl import load_workbook

OUT = Path("data/processed")
TIMEOUT = 45
HEADERS = {"User-Agent": "HeteroSignal/0.1 (official statistics research)"}
PAGES = [
    {
        "name": "cpi_table_1",
        "page": "https://www.abs.gov.au/statistics/economy/price-indexes-and-inflation/consumer-price-index-australia/latest-release",
        "anchor_text": "TABLE 1. CPI: All Groups, Index numbers and Percentage change",
        "direct_candidates": [
            "https://www.abs.gov.au/statistics/economy/price-indexes-and-inflation/consumer-price-index-australia/latest-release/640101.xlsx"
        ],
    },
    {
        "name": "labour_force_table_001",
        "page": "https://www.abs.gov.au/statistics/labour/employment-and-unemployment/labour-force-australia/latest-release",
        "anchor_text": "Table 001. Labour force status by Sex, Australia",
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


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    results = []
    for item in PAGES:
        record = {"name": item["name"], "page": item["page"], "status": "failed"}
        try:
            matches = list(item.get("direct_candidates", []))
            page_error = None
            try:
                page = session.get(item["page"], headers=HEADERS, timeout=TIMEOUT)
                page.raise_for_status()
                parser = Links()
                parser.feed(page.text)
                matches.extend(
                    urljoin(item["page"], href)
                    for href, label in parser.items
                    if href and ".xlsx" in href.casefold()
                )
            except requests.RequestException as exc:
                page_error = f"{type(exc).__name__}: {exc}"
            matches = list(dict.fromkeys(matches))
            if not matches:
                raise ValueError(f"No direct or page-discovered XLSX links; page error: {page_error}")
            downloads = []
            # Inspect official spreadsheet candidates before selecting a series.
            for index, url in enumerate(matches[:4], start=1):
                response = session.get(url, headers=HEADERS, timeout=TIMEOUT)
                response.raise_for_status()
                if not response.content.startswith(b"PK"):
                    raise ValueError(f"Download is not an XLSX payload: {response.headers.get('Content-Type')}")
                filename = f"abs_{item['name']}_{index}.xlsx"
                path = OUT / filename
                path.write_bytes(response.content)
                workbook = load_workbook(path, read_only=True, data_only=True)
                sheets = []
                for sheet in workbook.worksheets:
                    preview = []
                    for row in sheet.iter_rows(min_row=1, max_row=14, values_only=True):
                        preview.append([None if value is None else str(value) for value in row[:12]])
                    sheets.append({
                        "title": sheet.title,
                        "max_row": sheet.max_row,
                        "max_column": sheet.max_column,
                        "preview_first_14_rows_12_cols": preview,
                    })
                workbook.close()
                downloads.append({
                    "download_url": url,
                    "http_status": response.status_code,
                    "bytes": len(response.content),
                    "filename": filename,
                    "sheets": sheets,
                })
            record.update({
                "status": "downloaded_and_opened",
                "candidate_count": len(matches),
                "topic_page_error": page_error,
                "inspected_downloads": downloads,
            })
        except (requests.RequestException, OSError, ValueError, KeyError) as exc:
            record["error"] = f"{type(exc).__name__}: {exc}"
        results.append(record)

    summary = {
        "provider": "Australian Bureau of Statistics",
        "probed_at_utc": datetime.now(timezone.utc).isoformat(),
        "results": results,
        "purpose": "Inspect official XLSX download routes and workbook layouts before implementing a production parser.",
    }
    output = OUT / "abs_spreadsheet_fallback_probe.json"
    output.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if not any(result["status"] == "downloaded_and_opened" for result in results):
        raise RuntimeError("No ABS XLSX download could be opened; see probe metadata.")


if __name__ == "__main__":
    main()
