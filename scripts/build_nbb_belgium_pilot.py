"""Build the tidy National Bank of Belgium GDP pilot from the SDMX probe."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from heterosignal.nbb_pilot import normalise_nbb_probe


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--metadata-output", type=Path, required=True)
    args = parser.parse_args()

    payload = json.loads(args.input.read_text(encoding="utf-8"))
    frame, metadata = normalise_nbb_probe(payload)
    metadata["generated_at_utc"] = datetime.now(timezone.utc).isoformat()
    metadata["input_file"] = args.input.name
    metadata["output_file"] = args.output.name

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.metadata_output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(args.output, index=False)
    args.metadata_output.write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": metadata["status"],
        "observation_count": len(frame),
        "series": metadata["retrievals"],
        "output": str(args.output),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
