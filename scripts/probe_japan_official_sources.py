"""Probe public Japan official statistical downloads and API access requirements."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

OUT = Path("data/processed")
SOURCES = {
    "japan_cpi": "https://www.stat.go.jp/english/data/cpi/",
    "japan_labour": "https://www.stat.go.jp/english/data/roudou/results/month/",
    "japan_gdp_archive": "https://www.esri.cao.go.jp/en/sna/data/sokuhou/files/2026/toukei_2026.html",
    "japan_boj_help": "https://www.stat-search.boj.or.jp/info/nme_aphelp_en.html",
    "estat_api_faq": "https://www.e-stat.go.jp/api/en/api-dev/faq",
}
KEYWORDS = ("historical", "excel", "csv", "download", "time series", "labour force", "consumer price", "quarterly")


def inspect_page(session: requests.Session, key: str, url: str) -> dict:
    item = {"url": url}
    try:
        response = session.get(url, timeout=60)
        item["http_status"] = response.status_code
        item["final_url"] = response.url
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        item["title"] = soup.title.get_text(" ", strip=True) if soup.title else ""
        links = []
        for anchor in soup.find_all("a", href=True):
            label = anchor.get_text(" ", strip=True)
            href = urljoin(response.url, anchor["href"])
            combined = (label + " " + href).lower()
            if any(word in combined for word in KEYWORDS):
                links.append({"label": label[:180], "url": href})
        item["links"] = links[:100]
        item["content_type"] = response.headers.get("Content-Type", "")
        item["status"] = "page_retrieved"
    except Exception as exc:
        item.update({"status": "error", "error": f"{type(exc).__name__}: {exc}"})
    return item


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers.update({"User-Agent": "HeteroSignal/0.1 (official statistics research)"})
    result = {
        "country": "JPN",
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "sources": {key: inspect_page(session, key, url) for key, url in SOURCES.items()},
        "estat_api": {
            "status": "registration_required",
            "note": "e-Stat requires user registration and an issued application ID; public download alternatives are being tested.",
        },
    }
    output = OUT / "japan_official_source_probe.json"
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
