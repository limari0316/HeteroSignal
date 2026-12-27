"""Run a bounded discovery and observation probe against BCB SGS OData."""
from __future__ import annotations

import json
from pathlib import Path

from heterosignal.bcb_sgs_odata import run_discovery

OUTPUT = Path("data/processed")
OUTPUT.mkdir(parents=True, exist_ok=True)


def main() -> None:
    result = run_discovery()
    path = OUTPUT / "bcb_sgs_odata_discovery.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"BCB OData discovery: {result['catalogue_count']} catalogue entries; "
        f"{result['sampled_series_count']} bounded observation probes; "
        f"{len(result['errors'])} catalogue errors."
    )
    for sample in result["samples"]:
        print(
            f"{sample['code']} | {sample.get('name')} | "
            f"{sample.get('frequency')} | {sample.get('sample_status')} "
            f"({sample.get('sample_count', 0)})"
        )


if __name__ == "__main__":
    main()
