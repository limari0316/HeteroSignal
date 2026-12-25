"""Download public Japanese CPI, labour and GDP source files for schema inspection."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import requests

OUT = Path("data/raw/japan")
SOURCES = {
    "cpi_2025_base_monthly": {
        "url": "https://www.e-stat.go.jp/en/stat-search/file-download?fileKind=1&statInfId=000040482943",
        "filename": "japan_cpi_2025_base_monthly.csv",
        "expected": ("csv", "zip", "xlsx"),
    },
    "labour_force_monthly_history": {
        "url": "https://www.e-stat.go.jp/en/stat-search/file-download?fileKind=0&statInfId=000031831364",
        "filename": "japan_labour_force_monthly_history.xlsx",
        "expected": ("xlsx", "xls", "zip"),
    },
    "real_gdp_quarterly_sa": {
        "url": "https://www.esri.cao.go.jp/jp/sna/data/data_list/sokuhou/files/2026/qe263_2/tables/gaku-jk2632.csv",
        "filename": "japan_real_gdp_quarterly_sa.csv",
        "expected": ("csv",),
    },
}


def classify_payload(data: bytes, content_type: str) -> str:
    if data.startswith(b"PK\\x03\\x04"):
        return "zip_or_xlsx"
    if data.startswith(bytes.fromhex("D0CF11E0A1B11AE1")):
        return "xls"
    sample = data[:512].lstrip().lower()
    if sample.startswith((b"<!doctype html", b"<html", b"<?xml")):
        return "html_or_xml"
    if "csv" in content_type.lower() or b"," in sample or b";" in sample:
        return "csv_or_text"
    return "unknown"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers.update({"User-Agent": "HeteroSignal/0.1 (official statistics research)"})
    results = {}
    for key, spec in SOURCES.items():
        response = session.get(spec["url"], timeout=120)
        response.raise_for_status()
        payload = response.content
        kind = classify_payload(payload, response.headers.get("Content-Type", ""))
        if kind in {"html_or_xml", "unknown"}:
            raise RuntimeError(
                f"{key}: unexpected payload kind={kind}, "
                f"content_type={response.headers.get('Content-Type')}, "
                f"final_url={response.url}, sample={payload[:160]!r}"
            )
        path = OUT / spec["filename"]
        path.write_bytes(payload)
        results[key] = {
            "requested_url": spec["url"],
            "final_url": response.url,
            "http_status": response.status_code,
            "content_type": response.headers.get("Content-Type", ""),
            "bytes": len(payload),
            "detected_kind": kind,
            "filename": str(path),
        }
        print(f"{key}: {len(payload):,} bytes; {kind}; {response.url}")
    manifest = {
        "country": "JPN",
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
        "sources": results,
    }
    manifest_path = OUT / "japan_public_download_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
