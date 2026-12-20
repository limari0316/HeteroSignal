"""Join recent BLS monthly indicators with official RSS-derived text signals."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from heterosignal.feature_integration import build_integrated_features


def build_us_monthly_integration(
    observations_path: Path,
    documents_path: Path,
    output_path: Path,
) -> dict[str, object]:
    observations = pd.read_csv(observations_path)
    documents = pd.read_csv(documents_path)
    integrated = build_integrated_features(
        observations,
        documents,
        frequency="monthly",
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    integrated.to_csv(output_path, index=False)

    coverage_counts = {
        str(key): int(value)
        for key, value in integrated["source_coverage"].value_counts().items()
    }
    metadata: dict[str, object] = {
        "dataset_name": "heterosignal_us_monthly_multisource_integration",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "numeric_source_file": observations_path.name,
        "text_source_file": documents_path.name,
        "numeric_observation_rows": len(observations),
        "text_document_rows": len(documents),
        "integrated_rows": len(integrated),
        "geographies": sorted(integrated["country"].dropna().astype(str).unique().tolist()),
        "first_period": str(integrated["period"].min()),
        "last_period": str(integrated["period"].max()),
        "source_coverage_counts": coverage_counts,
        "both_source_rows": coverage_counts.get("both", 0),
        "note": (
            "Monthly BLS observations are available for USA. RSS documents include "
            "USA and additional publisher geographies. Full outer join preserves "
            "unmatched periods and geographies; no missing values are imputed."
        ),
    }
    output_path.with_suffix(".metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return metadata


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Integrate monthly BLS indicators and official RSS signals."
    )
    parser.add_argument("--observations", type=Path, required=True)
    parser.add_argument("--documents", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    metadata = build_us_monthly_integration(
        args.observations,
        args.documents,
        args.output,
    )
    print(
        f"Built {metadata['integrated_rows']} monthly geography-period rows; "
        f"{metadata['both_source_rows']} have both numeric and text sources."
    )


if __name__ == "__main__":
    main()
