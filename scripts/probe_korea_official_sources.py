"""Probe public South Korean statistical source pages without requiring API credentials."""
from __future__ import annotations

import html
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import requests

OUT = Path("data/processed/korea_official_source_probe.json")
SOURCES = {
    "kosis_current_cpi_listing": "https://kosis.kr/serviceInfo/newContrainDataDetail.do?boardIdx=1964001&boardOrgId=101",
    "kosis_labour_national_table": "https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1DA7001S&language=en",
    "kosis_cpi_2025_base_table": "https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1M25003&language=en",
    "kosis_statistical_trend_rss": "https://kosis.kr/rss/trendRss.do?menuId=B",
    "kosis_open_api_guide": "https://kosis.kr/serviceInfo/openAPIGuide.do",
    "kosis_download_guide": "https://kosis.kr/eng/guide/How%20to%20View%20Statistical%20Tables.pdf",
    "bok_ecos_api_portal": "https://ecos.bok.or.kr/api/",
}

TABLE_ID_RE = re.compile(r"DT_[A-Z0-9_]+")
TABLE_URL_RE = re.compile(
    r"(?:https?://[^\s\"'<>]+)?/statHtml/statHtml\.do\?[^\s\"'<>]*?tblId=([A-Z0-9_]+)",
    re.IGNORECASE,
)


def inspect_response(name: str, url: str, response: requests.Response) -> dict:
    content_type = response.headers.get("Content-Type", "")
    body = response.text if "text" in content_type.lower() or "html" in content_type.lower() else ""
    title_match = re.search(r"<title[^>]*>(.*?)</title>", body, flags=re.IGNORECASE | re.DOTALL)
    title = html.unescape(re.sub(r"\s+", " ", title_match.group(1)).strip()) if title_match else None
    ids = sorted(set(TABLE_ID_RE.findall(body)))
    linked_ids = sorted(set(TABLE_URL_RE.findall(body)))
    text_only = html.unescape(re.sub(r"<[^>]+>", " ", body))
    text_only = re.sub(r"\s+", " ", text_only).strip()
    return {
        "name": name,
        "requested_url": url,
        "final_url": response.url,
        "http_status": response.status_code,
        "content_type": content_type,
        "bytes": len(response.content),
        "title": title,
        "table_ids_found": ids[:100],
        "linked_table_ids_found": linked_ids[:100],
        "text_excerpt": text_only[:700],
    }


def main() -> None:
    session = requests.Session()
    session.headers.update({
        "User-Agent": "HeteroSignal/0.1 (official statistics source verification)",
        "Accept": "text/html,application/pdf,application/json,*/*",
    })
    results = {}
    for name, url in SOURCES.items():
        try:
            response = session.get(url, timeout=60, allow_redirects=True)
            results[name] = inspect_response(name, url, response)
        except requests.RequestException as exc:
            results[name] = {
                "name": name,
                "requested_url": url,
                "error": f"{type(exc).__name__}: {exc}",
            }
    payload = {
        "country": "KOR",
        "probed_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "public source-page access only; no API key or statistical data request",
        "results": results,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
