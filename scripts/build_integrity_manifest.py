"""Build a SHA-256 manifest for selected processed data files."""

from __future__ import annotations

import argparse
from pathlib import Path

from heterosignal.integrity import build_integrity_manifest, write_integrity_manifest


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create a SHA-256 manifest for files under data/processed."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path.cwd(),
        help="Repository root (defaults to the current working directory).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/processed/integrity_manifest.json"),
        help="Manifest output path, relative to the repository root unless absolute.",
    )
    args = parser.parse_args()

    root = args.root.resolve()
    data_dir = root / "data" / "processed"
    if not data_dir.is_dir():
        parser.error(f"Processed-data directory does not exist: {data_dir}")

    output = args.output if args.output.is_absolute() else root / args.output
    candidates = [
        path.relative_to(root)
        for path in data_dir.rglob("*")
        if path.is_file() and path.resolve() != output.resolve()
    ]
    manifest = build_integrity_manifest(root, candidates)
    write_integrity_manifest(manifest, output)
    print(
        f"Wrote {manifest['file_count']} SHA-256 entries "
        f"to {output.relative_to(root) if output.is_relative_to(root) else output}"
    )


if __name__ == "__main__":
    main()
