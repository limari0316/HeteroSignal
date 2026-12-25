"""Probe official Reserve Bank of Australia statistical table downloads.

This is discovery only: it records candidate URLs and workbook structure without
assuming that similarly named RBA tables contain equivalent ABS indicators.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin

import requests
from openpyxl import load_workbook

OUT = Path("data/processed")
BASE = "https://www.rba.gov.au/statistics/tables/"
TIMEOUT = 45
HEADERS = {"User-Agent": "HeteroSignal/0.1 (official statistics research)"}
TARGETS = {
    "inflation_g1": ("G1", "Consumer Price Inflation"),
    "labour_h5": ("H5", "Labour Force"),
}


class AnchorParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.href = None
        self.text = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.href = dict(attrs).get("href")
            self.text = []

    def handle_data(self, data):
        if self.href is not None:
            self.text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.href is not None:
            self.links.append((self.href, " ".join(" ".join(self.text).split())))
            self.href = None
            self.text = []


def inspect_download(session, url, key, index):
    response = session.get(url, headers=HEADERS, timeout=TIMEOUT)
    response.raise_for_status()
    content_type = response.headers.get("Content-Type", "")
    if not response.content.startswith(b"PK"):
        return {
            "url": url,
            "http_status": response.status_code,
            "content_type": content_type,
            "bytes": len(response.content),
            "status": "not_xlsx",
            "body_preview": response.text[:300] if "text" in content_type else "",
        }
    path = OUT / f"rba_{key}_{index}.xlsx"
    path.write_bytes(response.content)
    workbook = load_workbook(path, read_only=True, data_only=True)
    sheets = []
    for sheet in workbook.worksheets:
        preview = []
        for row in sheet.iter_rows(min_row=1, max_row=14, values_only=True):
            preview.append([None if v is None else str(v) for v in row[:12]])
        sheets.append({
            "title": sheet.title,
            "max_row": sheet.max_row,
            "max_column": sheet.max_column,
            "preview": preview,
        })
    workbook.close()
    return {
        "url": url,
        "http_status": response.status_code,
        "content_type": content_type,
        "bytes": len(response.content),
        "filename": path.name,
        "status": "downloaded_and_opened",
        "sheets": sheets,
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    result = {
        "provider": "Reserve Bank of Australia",
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "index_url": BASE,
        "targets": {},
    }
    page = session.get(BASE, headers=HEADERS, timeout=TIMEOUT)
    page.raise_for_status()
    parser = AnchorParser()
    parser.feed(page.text)
    all_links = [(urljoin(BASE, href), label) for href, label in parser.links if href]
    for key, (code, title) in TARGETS.items():
        relevant = []
        for url, label in all_links:
            haystack = f"{url} {label}".casefold()
            if code.casefold() in haystack or title.casefold() in haystack:
                relevant.append({"url": url, "label": label})
        # Probe conventional table-data filenames only as candidates, never as assumed endpoints.
        candidates = [
            f"https://www.rba.gov.au/statistics/tables/xls/{code.casefold()}.xlsx",
            f"https://www.rba.gov.au/statistics/tables/{code.casefold()}.html",
        ]
        for item in relevant:
            if item["url"].lower().endswith((".xlsx", ".xls", ".csv")):
                candidates.append(item["url"])
        candidates = list(dict.fromkeys(candidates))
        downloads, errors = [], []
        for i, url in enumerate(candidates, 1):
            try:
                downloads.append(inspect_download(session, url, key, i))
            except (requests.RequestException, OSError, ValueError) as exc:
                errors.append({"url": url, "error": f"{type(exc).__name__}: {exc}"})
        result["targets"][key] = {
            "table_code": code,
            "table_title": title,
            "matching_index_links": relevant[:50],
            "candidate_count": len(candidates),
            "downloads": downloads,
            "errors": errors,
        }
    output = OUT / "rba_australia_tables_probe.json"
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
