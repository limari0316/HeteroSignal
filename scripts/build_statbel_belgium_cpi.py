"""Download and build the official Statbel Belgium CPI dataset."""
from __future__ import annotations

import argparse
import csv
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from heterosignal.statbel_cpi import SOURCE_URL, parse_statbel_cpi_zip


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--metadata-output", type=Path, required=True)
    args = parser.parse_args()

    request = urllib.request.Request(
        SOURCE_URL,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; HeteroSignal/1.0; research)",
            "Accept": "application/zip,application/octet-stream,*/*",
        },
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        payload = response.read()
        if response.status != 200:
            raise RuntimeError(f"Statbel CPI download returned HTTP {response.status}")
        content_type = response.headers.get("Content-Type", "")

    if not payload.startswith(b"PK"):
        raise ValueError("Statbel CPI response is not a ZIP archive")

    rows, metadata = parse_statbel_cpi_zip(payload)
    metadata.update({
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "http_content_type": content_type,
        "archive_size_bytes": len(payload),
        "status": "downloaded_and_parsed",
    })

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    args.metadata_output.parent.mkdir(parents=True, exist_ok=True)
    args.metadata_output.write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
