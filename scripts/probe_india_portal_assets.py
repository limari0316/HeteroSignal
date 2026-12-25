"""Inspect public portal JavaScript and download official MoSPI API manuals."""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

import requests

OUT = Path("data/processed/india_official_asset_probe.json")
DOC_DIR = Path("data/raw/india/official_api_docs")
ASSETS = {
    "esankhyiki_main": "https://esankhyiki.mospi.gov.in/static/js/main.2728754a.js",
    "mospi_site_main": "https://www.mospi.gov.in/assets/index-B5WvATca.js",
    "mospi_di_lab_main": "https://datainnovation.mospi.gov.in/static/js/main.55d4a37a.js",
    "rbi_dbie_main": "https://data.rbi.org.in/DBIE/main.e7a41dff0d3feae3.js",
}
DOCUMENTS = {
    "PLFS_API_User_Manual.pdf": "https://esankhyiki.mospi.gov.in/API/PLFS_API_User_Manual.pdf",
    "CPI_API_User_Manual.pdf": "https://esankhyiki.mospi.gov.in/API/CPI_API_User_Manual.pdf",
    "NAS_API_User_Manual.pdf": "https://esankhyiki.mospi.gov.in/API/NAS_API_User_Manual.pdf",
    "WPI_API_User_Manual.pdf": "https://esankhyiki.mospi.gov.in/API/WPI_API_User_Manual.pdf",
    "IIP_API_User_Manual.pdf": "https://esankhyiki.mospi.gov.in/API/IIP_API_User_Manual.pdf",
    "plfs_api_metadata.xlsx": "https://esankhyiki.mospi.gov.in/API/plfs_api_metadata.xlsx",
    "cpi_api_Metadata.xlsx": "https://esankhyiki.mospi.gov.in/API/cpi_api_Metadata.xlsx",
    "nas_api_Metadata.xlsx": "https://esankhyiki.mospi.gov.in/API/nas_api_Metadata.xlsx",
}

API_BASE_TOKENS = (
    "https://api.mospi.gov.in/api/esankhyiki/",
    "https://esankhyiki.ai.mospi.gov.in/api",
    "/API/PLFS_API_User_Manual.pdf",
    "/API/CPI_API_User_Manual.pdf",
    "/API/NAS_API_User_Manual.pdf",
)


def main() -> None:
    session = requests.Session()
    session.headers.update({"User-Agent": "HeteroSignal/0.1 (official source route discovery)"})
    results = {}
    esankhyiki_js = ""
    for name, url in ASSETS.items():
        try:
            response = session.get(url, timeout=30)
            body = response.text
            if name == "esankhyiki_main":
                esankhyiki_js = body
            api_matches = sorted({
                match.split("?")[0].split("#")[0]
                for match in re.findall(
                    r"""(?:"|')((?:https?://[^"'\s]+)?[^"'\s]{0,80}(?:/api/|api/|download|export|\.csv|\.xlsx)[^"'\s]{0,120})(?:"|')""",
                    body,
                    flags=re.IGNORECASE,
                )
                if not re.search(r"token|secret|key=", match, re.IGNORECASE)
            })
            domains = sorted(set(re.findall(
                r"https?://[A-Za-z0-9._-]+(?:/[A-Za-z0-9._/-]+)?", body, flags=re.IGNORECASE
            )))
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

    contexts = {}
    for token in API_BASE_TOKENS:
        start = 0
        matches = []
        while True:
            pos = esankhyiki_js.find(token, start)
            if pos < 0:
                break
            matches.append(esankhyiki_js[max(0, pos - 220):pos + len(token) + 300])
            start = pos + len(token)
        contexts[token] = matches[:10]
    results["esankhyiki_route_contexts"] = contexts

    DOC_DIR.mkdir(parents=True, exist_ok=True)
    document_results = {}
    for filename, url in DOCUMENTS.items():
        try:
            response = session.get(url, timeout=30)
            response.raise_for_status()
            path = DOC_DIR / filename
            path.write_bytes(response.content)
            document_results[filename] = {
                "url": url,
                "final_url": response.url,
                "http_status": response.status_code,
                "content_type": response.headers.get("Content-Type", ""),
                "bytes": len(response.content),
                "saved_file": str(path),
            }
        except requests.RequestException as exc:
            document_results[filename] = {
                "url": url,
                "error": f"{type(exc).__name__}: {exc}",
            }

    payload = {
        "country": "IND",
        "probed_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "public JavaScript inspection and official API manuals/metadata downloads; no statistical observations requested",
        "results": results,
        "official_documents": document_results,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
