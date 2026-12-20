"""Verify the processed-data SHA-256 manifest."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from heterosignal.integrity import verify_integrity_manifest


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Verify every file listed in a HeteroSignal SHA-256 manifest."
    )
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path("data/processed/integrity_manifest.json"),
    )
    args = parser.parse_args()

    try:
        result = verify_integrity_manifest(args.root, args.manifest)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        parser.error(str(exc))

    print(json.dumps(result, indent=2))
    if not result["valid"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
