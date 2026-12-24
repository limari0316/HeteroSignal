"""Discover and validate official Istat RSS links from its public directory."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urljoin
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

CATALOGUE_URL = "https://www.istat.it/en/announcement-and-analisys/press-releases/"


class RSSLinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[dict[str, str]] = []
        self._current: dict[str, str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = {key.lower(): value or "" for key, value in attrs}
        if tag.lower() == "a" and attributes.get("href"):
            self._current = {
                "href": attributes["href"],
                "text": "",
                "rss_marker": "",
            }
        elif self._current is not None and tag.lower() in {"img", "svg"}:
            marker = " ".join(
                attributes.get(key, "") for key in ("src", "alt", "title", "class")
            )
            if "rss" in marker.casefold() or "feed" in marker.casefold():
                self._current["rss_marker"] = marker[:200]

    def handle_data(self, data: str) -> None:
        if self._current is not None:
            self._current["text"] += data.strip() + " "

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "a" and self._current is not None:
            marker = self._current["rss_marker"]
            href = self._current["href"]
            if marker or "rss" in href.casefold() or "feed" in href.casefold():
                self.links.append({
                    "label": " ".join(self._current["text"].split())[:200],
                    "url": href,
                    "marker": marker,
                })
            self._current = None


def fetch(url: str, timeout: int = 35) -> tuple[bytes, str]:
    request = Request(url, headers={"User-Agent": "HeteroSignal/0.1 (+https://github.com/limari0316/HeteroSignal)"})
    with urlopen(request, timeout=timeout) as response:
        return response.read(), response.headers.get("Content-Type", "")


def discover(output: Path) -> dict[str, object]:
    page, content_type = fetch(CATALOGUE_URL)
    parser = RSSLinkParser()
    parser.feed(page.decode("utf-8", errors="replace"))
    unique: dict[str, dict[str, str]] = {}
    for item in parser.links:
        absolute = urljoin(CATALOGUE_URL, item["url"])
        unique.setdefault(absolute, {**item, "url": absolute})

    results = []
    for item in unique.values():
        result: dict[str, object] = dict(item)
        try:
            payload, feed_type = fetch(item["url"])
            root = ET.fromstring(payload)
            local_root = root.tag.rsplit("}", 1)[-1].lower()
            entry_count = sum(
                1 for node in root.iter()
                if node.tag.rsplit("}", 1)[-1].lower() in {"item", "entry"}
            )
            result.update({
                "status": "validated_xml",
                "content_type": feed_type,
                "root_element": local_root,
                "entry_count": entry_count,
            })
        except Exception as exc:
            result.update({
                "status": "error",
                "error_type": type(exc).__name__,
                "error": str(exc)[:300],
            })
        results.append(result)

    document: dict[str, object] = {
        "dataset_name": "heterosignal_istat_rss_catalogue_discovery",
        "catalogue_url": CATALOGUE_URL,
        "catalogue_http_content_type": content_type,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "candidate_count": len(results),
        "feeds": results,
        "note": "Official RSS link discovery and XML endpoint validation only; feeds are not yet ingested into the project dataset.",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\\n", encoding="utf-8")
    print(json.dumps({
        "candidate_count": len(results),
        "feeds": [{
            "label": item.get("label"),
            "url": item.get("url"),
            "status": item.get("status"),
            "entry_count": item.get("entry_count"),
            "error": item.get("error"),
        } for item in results],
    }, indent=2, ensure_ascii=False))
    return document


if __name__ == "__main__":
    discover(Path("data/processed/istat_rss_catalogue.json"))
