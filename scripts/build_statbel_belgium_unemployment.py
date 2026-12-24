"""Download and build the official Statbel quarterly unemployment dataset."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

import pandas as pd

from heterosignal.statbel_belgium import SOURCE_URL, normalise_unemployment_rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--metadata-output", type=Path, required=True)
    args = parser.parse_args()

    request = Request(
        f"{SOURCE_URL}?ID_CUBE=eq.12",
        headers={"User-Agent": "Mozilla/5.0 (compatible; HeteroSignal/0.1)", "Accept": "application/json"},
    )
    with urlopen(request, timeout=90) as response:
        if response.status != 200:
            raise RuntimeError(f"Statbel API returned HTTP {response.status}")
        rows = json.loads(response.read().decode("utf-8-sig"))
    if not isinstance(rows, list):
        raise ValueError("Statbel API response is not a JSON list")

    frame, metadata = normalise_unemployment_rows(rows)
    metadata["generated_at_utc"] = datetime.now(timezone.utc).isoformat()
    metadata["api_rows_retrieved"] = len(rows)
    metadata["api_query"] = "ID_CUBE=eq.12"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.metadata_output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(args.output, index=False)
    args.metadata_output.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(metadata, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
