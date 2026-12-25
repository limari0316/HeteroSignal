"""Inspect public portal JavaScript bundles for documented API/download route patterns."""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

import requests

OUT = Path("data/processed/india_official_asset_probe.json")
ASSETS = {
    "esankhyiki_main": "https://esankhyiki.mospi.gov.in/static/js/main.2728754a.js",
    "mospi_site_main": "https://www.mospi.gov.in/assets/index-B5WvATca.js",
    "mospi_di_lab_main": "https://datainnovation.mospi.gov.in/static/js/main.55d4a37a.js",
    "rbi_dbie_main": "https://data.rbi.org.in/DBIE/main.e7a41dff0d3feae3.js",
}

API_PATTERN = re.compile(
    r"""(?:"|')((?:https?://[^"'\s]+)?[^"'\s]{0,80}(?:/api/|api/|download|export|\.csv|\.xlsx)[^"'\s]{0,120})(?:"|')""",
    re.IGNORECASE,
)
DOMAIN_PATTERN = re.compile(r"https?://[A-Za-z0-9._-]+(?:/[A-Za-z0-9._/-]+)?", re.IGNORECASE)


def main() -> None:
    session = requests.Session()
    session.headers.update({"User-Agent": "HeteroSignal/0.1 (official source route discovery)"})
    results = {}
    for name, url in ASSETS.items():
        try:
            response = session.get(url, timeout=30)
            body = response.text
            api_matches = sorted({\n                match.split("?")[0].split("#")[0]\n                for match in API_PATTERN.findall(body)\n                if not re.search(r"token|secret|key=", match, re.IGNORECASE)\n            })
            domains = sorted(set(DOMAIN_PATTERN.findall(body)))
            results[name] = {
                "requested_url": url,
                "final_url": response.url,
                "http_status": response.status_code,
                "content_type": response.headers.get("Content-Type", ""),
                "bytes": len(response.content),
                "api_or_download_patterns": api_matches[:150],
                "domains": domains[:80],
            }
        except requests.RequestException as exc:
            results[name] = {"requested_url": url, "error": f"{type(exc).__name__}: {exc}"}
    payload = {
        "country": "IND",
        "probed_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "public JavaScript asset inspection; no statistical observations requested",
        "results": results,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
