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



def verify_integrity_manifest(
    root: str | Path,
    manifest_path: str | Path,
) -> dict:
    """Verify every file listed in a SHA-256 manifest against the local bytes.

    The manifest must itself be inside the supplied root. Paths in the
    manifest are checked for traversal and symlink escapes before reading.
    """
    base = Path(root).resolve()
    manifest_file = Path(manifest_path)
    if manifest_file.is_absolute():
        try:
            manifest_file = manifest_file.resolve().relative_to(base)
        except ValueError as exc:
            raise ValueError("Manifest path must be inside root") from exc
    manifest_file = (base / manifest_file).resolve()
    try:
        manifest_file.relative_to(base)
    except ValueError as exc:
        raise ValueError("Manifest path must be inside root") from exc

    payload = json.loads(manifest_file.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("Manifest root must be a JSON object")
    if payload.get("algorithm") != "sha256":
        raise ValueError("Only sha256 integrity manifests are supported")
    entries = payload.get("files")
    if not isinstance(entries, list):
        raise ValueError("Manifest files must be a list")
    if payload.get("file_count") != len(entries):
        raise ValueError("Manifest file_count does not match files list")

    issues: list[dict[str, str]] = []
    checked = 0
    seen: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("Each manifest entry must be an object")
        relative_text = entry.get("path")
        expected_digest = entry.get("sha256")
        expected_size = entry.get("size_bytes")
        if not isinstance(relative_text, str) or not relative_text:
            raise ValueError("Each manifest entry needs a relative path")
        relative_path = Path(relative_text)
        if relative_path.is_absolute() or relative_text in seen:
            raise ValueError("Manifest paths must be unique and relative")
        seen.add(relative_text)
        if (
            not isinstance(expected_digest, str)
            or len(expected_digest) != 64
            or any(character not in "0123456789abcdef" for character in expected_digest)
        ):
            raise ValueError(f"Invalid SHA-256 digest for {relative_text}")
        if not isinstance(expected_size, int) or expected_size < 0:
            raise ValueError(f"Invalid byte size for {relative_text}")

        candidate = (base / relative_path).resolve()
        try:
            candidate.relative_to(base)
        except ValueError:
            issues.append({"path": relative_text, "issue": "path escapes root"})
            continue
        if not candidate.is_file():
            issues.append({"path": relative_text, "issue": "file is missing"})
            continue

        content = candidate.read_bytes()
        checked += 1
        if len(content) != expected_size:
            issues.append({"path": relative_text, "issue": "size mismatch"})
        elif hashlib.sha256(content).hexdigest() != expected_digest:
            issues.append({"path": relative_text, "issue": "sha256 mismatch"})

    return {
        "valid": not issues,
        "checked_files": checked,
        "issue_count": len(issues),
        "issues": issues,
    }
