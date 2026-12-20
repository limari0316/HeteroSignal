"""Retrieve monthly U.S. macroeconomic series from the BLS Public Data API."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from heterosignal.bls import download_bls_monthly_indicators


def fetch_configured_bls(
    config_path: Path,
    output_path: Path,
) -> dict[str, object]:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    observations = download_bls_monthly_indicators(
        config["series"],
        int(config["start_year"]),
        int(config["end_year"]),
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    observations.to_csv(output_path, index=False)

    metadata: dict[str, object] = {
        "dataset_name": config.get("dataset_name", "us_monthly_bls_panel"),
        "source": "U.S. Bureau of Labor Statistics Public Data API",
        "api_version": config.get("api_version", "1.0"),
        "country": config.get("country", "USA"),
        "start_year": config["start_year"],
        "end_year": config["end_year"],
        "series": config["series"],
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "row_count": len(observations),
        "first_observation": str(observations["date"].min()),
        "last_observation": str(observations["date"].max()),
        "preliminary_observations": int((observations["status"] == "preliminary").sum()),
        "output_file": output_path.name,
        "notes": config.get("notes", []),
    }
    output_path.with_suffix(".metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return metadata


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Fetch monthly U.S. CPI, unemployment, and payroll series from BLS."
    )
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    metadata = fetch_configured_bls(args.config, args.output)
    print(
        f"Retrieved {metadata['row_count']} BLS observations from "
        f"{metadata['first_observation']} to {metadata['last_observation']}."
    )


if __name__ == "__main__":
    main()
