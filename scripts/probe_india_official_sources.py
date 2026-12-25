"""Probe public Indian official statistics portals and discover download/API link surfaces."""
from __future__ import annotations

import html
import json
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin

import requests

OUT = Path("data/processed/india_official_source_probe.json")
SOURCES = {
    "mospi_esankhyiki_portal": "https://esankhyiki.mospi.gov.in/",
    "mospi_download_tables": "https://www.mospi.gov.in/download-tables-data",
    "mospi_faq": "https://mospi.gov.in/faq",
    "mospi_data_innovation_catalogue": "https://datainnovation.mospi.gov.in/mospi-mcp",
    "rbi_dbie_portal": "https://data.rbi.org.in/DBIE/",
    "rbi_dbie_documentation": "https://www.rbi.org.in/scripts/aboutusdisplay.aspx/AboutUsDisplay.aspx?pg=AllPublications.htm",
}


class PageLinks(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[str] = []
        self.scripts: list[str] = []
        self.title_parts: list[str] = []
        self.in_title = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag.lower() == "a" and values.get("href"):
            self.links.append(str(values["href"]))
        if tag.lower() == "script" and values.get("src"):
            self.scripts.append(str(values["src"]))
        if tag.lower() == "title":
            self.in_title = True

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "title":
            self.in_title = False

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)


def inspect_response(name: str, url: str, response: requests.Response) -> dict:
    content_type = response.headers.get("Content-Type", "")
    body = response.text if any(x in content_type.lower() for x in ("text", "html", "json")) else ""
    parser = PageLinks()
    if "html" in content_type.lower():
        parser.feed(body)
    title = html.unescape(re.sub(r"\s+", " ", " ".join(parser.title_parts)).strip()) or None
    selected_links = []
    for href in parser.links:
        absolute = urljoin(response.url, href)
        if re.search(r"csv|xlsx|xls|download|api|data|catalog|plfs|cpi|nas|\.json", absolute, re.I):
            selected_links.append(absolute)
    script_urls = [urljoin(response.url, src) for src in parser.scripts]
    return {
        "name": name,
        "requested_url": url,
        "final_url": response.url,
        "http_status": response.status_code,
        "content_type": content_type,
        "bytes": len(response.content),
        "title": title,
        "link_count": len(parser.links),
        "selected_links": sorted(set(selected_links))[:100],
        "script_urls": sorted(set(script_urls))[:50],
        "text_excerpt": re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body))[:600],
    }


def main() -> None:
    session = requests.Session()
    session.headers.update({
        "User-Agent": "HeteroSignal/0.1 (official statistics source verification)",
        "Accept": "text/html,application/json,*/*",
    })
    results = {}
    for name, url in SOURCES.items():
        try:
            response = session.get(url, timeout=20, allow_redirects=True)
            results[name] = inspect_response(name, url, response)
        except requests.RequestException as exc:
            results[name] = {
                "name": name,
                "requested_url": url,
                "error": f"{type(exc).__name__}: {exc}",
            }
    payload = {
        "country": "IND",
        "probed_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "public portal-page access and link discovery only; no API key or statistical data request",
        "results": results,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
