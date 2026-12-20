"""Create verifiable SHA-256 manifests for processed project data."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable


def build_integrity_manifest(
    root: str | Path,
    relative_paths: Iterable[str | Path],
    *,
    generated_at: datetime | None = None,
) -> dict:
    """Return a deterministic file manifest, excluding its own output file.

    Paths must be relative to *root* and resolve inside it. The caller chooses
    which files to include so that raw or restricted material is never swept
    into a manifest accidentally.
    """
    base = Path(root).resolve()
    requested = [Path(item) for item in relative_paths]
    if len(requested) != len(set(requested)):
        raise ValueError("relative_paths must not contain duplicates")

    entries = []
    for relative_path in sorted(requested, key=lambda item: item.as_posix()):
        if relative_path.is_absolute():
            raise ValueError(f"Manifest path must be relative: {relative_path}")
        candidate = (base / relative_path).resolve()
        try:
            stored_path = candidate.relative_to(base)
        except ValueError as exc:
            raise ValueError(f"Manifest path escapes root: {relative_path}") from exc
        if not candidate.is_file():
            raise FileNotFoundError(f"Manifest input is not a file: {relative_path}")

        payload = candidate.read_bytes()
        entries.append(
            {
                "path": stored_path.as_posix(),
                "size_bytes": len(payload),
                "sha256": hashlib.sha256(payload).hexdigest(),
            }
        )

    timestamp = generated_at or datetime.now(timezone.utc)
    if timestamp.tzinfo is None:
        raise ValueError("generated_at must be timezone-aware")
    timestamp = timestamp.astimezone(timezone.utc)

    return {
        "algorithm": "sha256",
        "generated_at_utc": timestamp.isoformat().replace("+00:00", "Z"),
        "file_count": len(entries),
        "files": entries,
    }


def write_integrity_manifest(manifest: dict, output_path: str | Path) -> Path:
    """Write a manifest as UTF-8 JSON and return the output path."""
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return destination
