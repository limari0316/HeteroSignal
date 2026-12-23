"""Download STATEC Luxembourg pilot observations and write auditable outputs."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from heterosignal.statec_pilot import build_annual_panel, extract_statec


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=Path("data/processed"))
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    raw, metadata = extract_statec()
    annual = build_annual_panel(raw)
    raw_path = args.output_dir / "statec_lu_monthly_annual_raw.csv"
    annual_path = args.output_dir / "statec_lu_annual_pilot.csv"
    metadata_path = args.output_dir / "statec_lu_pilot_metadata.json"

    raw.to_csv(raw_path, index=False)
    annual.to_csv(annual_path, index=False)
    metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps({
        "raw_observations": len(raw),
        "annual_rows": len(annual),
        "raw_file": str(raw_path),
        "annual_file": str(annual_path),
        "metadata_file": str(metadata_path),
        "annual_preview": annual[annual["year"].between(2020, 2025)].to_dict(orient="records"),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
