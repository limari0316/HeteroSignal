"""Probe the official Statbel historical CPI archive without importing observations.

The probe records the archive contents and a small text preview so that the
production parser can be designed from the actual current file structure.
"""
from __future__ import annotations

import argparse
import io
import json
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

URL = (
    "https://statbel.fgov.be/sites/default/files/files/opendata/"
    "Consumptieprijsindex%20en%20gezondheidsindex/CPI%20All%20base%20years.zip"
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    request = urllib.request.Request(
        URL,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; HeteroSignal/1.0; research)",
            "Accept": "application/zip,application/octet-stream,*/*",
        },
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        payload = response.read()
        status = response.status
        content_type = response.headers.get("Content-Type")
        final_url = response.geturl()

    result = {
        "dataset_name": "heterosignal_statbel_belgium_cpi_archive_probe",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "provider": "Statbel",
        "country": "BEL",
        "source_url": URL,
        "final_url": final_url,
        "http_status": status,
        "content_type": content_type,
        "archive_size_bytes": len(payload),
        "status": "archive_downloaded",
        "members": [],
    }

    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        for info in archive.infolist():
            member = {
                "filename": info.filename,
                "size_bytes": info.file_size,
                "compressed_size_bytes": info.compress_size,
            }
            if not info.is_dir():
                suffix = Path(info.filename).suffix.lower()
                if suffix in {".txt", ".csv", ".tsv", ".dat"}:
                    raw = archive.read(info)[:3000]
                    for encoding in ("utf-8-sig", "cp1252", "latin-1"):
                        try:
                            member["preview_encoding"] = encoding
                            member["text_preview"] = raw.decode(encoding)
                            break
                        except UnicodeDecodeError:
                            continue
                elif suffix in {".xlsx", ".xls"}:
                    member["binary_signature_hex"] = archive.read(info)[:16].hex()
            result["members"].append(member)

    if not result["members"]:
        raise ValueError("The Statbel ZIP archive contains no files")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
