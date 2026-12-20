from datetime import datetime, timezone
import hashlib
import json

import pytest

from heterosignal.integrity import (
    build_integrity_manifest,
    verify_integrity_manifest,
    write_integrity_manifest,
)


def test_manifest_records_sha256_size_and_sorted_paths(tmp_path):
    (tmp_path / "b.csv").write_bytes(b"second")
    (tmp_path / "a.csv").write_bytes(b"first")
    generated_at = datetime(2026, 12, 21, 0, 0, tzinfo=timezone.utc)

    manifest = build_integrity_manifest(
        tmp_path,
        ["b.csv", "a.csv"],
        generated_at=generated_at,
    )

    assert manifest["algorithm"] == "sha256"
    assert manifest["generated_at_utc"] == "2026-12-21T00:00:00Z"
    assert manifest["file_count"] == 2
    assert [item["path"] for item in manifest["files"]] == ["a.csv", "b.csv"]
    assert manifest["files"][0]["size_bytes"] == 5
    assert manifest["files"][0]["sha256"] == hashlib.sha256(b"first").hexdigest()


def test_manifest_rejects_duplicate_paths(tmp_path):
    (tmp_path / "data.csv").write_text("value", encoding="utf-8")

    with pytest.raises(ValueError, match="duplicates"):
        build_integrity_manifest(tmp_path, ["data.csv", "data.csv"])


def test_manifest_rejects_paths_outside_root(tmp_path):
    outside = tmp_path.parent / "outside.csv"
    outside.write_text("not project data", encoding="utf-8")

    with pytest.raises(ValueError, match="escapes root"):
        build_integrity_manifest(tmp_path, ["../outside.csv"])


def test_manifest_requires_timezone_aware_timestamp(tmp_path):
    with pytest.raises(ValueError, match="timezone-aware"):
        build_integrity_manifest(
            tmp_path,
            [],
            generated_at=datetime(2026, 12, 21),
        )


def test_manifest_writer_creates_parent_and_valid_json(tmp_path):
    manifest = {
        "algorithm": "sha256",
        "generated_at_utc": "2026-12-21T00:00:00Z",
        "file_count": 0,
        "files": [],
    }
    output = write_integrity_manifest(manifest, tmp_path / "nested" / "manifest.json")

    assert output.is_file()
    assert json.loads(output.read_text(encoding="utf-8")) == manifest



def test_integrity_verifier_accepts_unchanged_files(tmp_path):
    (tmp_path / "data.csv").write_bytes(b"stable data")
    manifest = build_integrity_manifest(tmp_path, ["data.csv"])
    write_integrity_manifest(manifest, tmp_path / "integrity.json")

    result = verify_integrity_manifest(tmp_path, "integrity.json")

    assert result == {
        "valid": True,
        "checked_files": 1,
        "issue_count": 0,
        "issues": [],
    }


def test_integrity_verifier_reports_modified_file(tmp_path):
    (tmp_path / "data.csv").write_bytes(b"original")
    manifest = build_integrity_manifest(tmp_path, ["data.csv"])
    write_integrity_manifest(manifest, tmp_path / "integrity.json")
    (tmp_path / "data.csv").write_bytes(b"changed")

    result = verify_integrity_manifest(tmp_path, "integrity.json")

    assert result["valid"] is False
    assert result["issues"] == [
        {"path": "data.csv", "issue": "size mismatch"}
    ]


def test_integrity_verifier_accepts_manifest_outside_data_root(tmp_path):
    (tmp_path / "data.csv").write_bytes(b"verified")
    manifest = build_integrity_manifest(tmp_path, ["data.csv"])
    outside = tmp_path.parent / "outside-manifest.json"
    write_integrity_manifest(manifest, outside)

    result = verify_integrity_manifest(tmp_path, outside)

    assert result["valid"] is True
    assert result["checked_files"] == 1



def test_integrity_verifier_detects_same_size_byte_changes(tmp_path):
    (tmp_path / "data.csv").write_bytes(b"abcdef")
    manifest = build_integrity_manifest(tmp_path, ["data.csv"])
    write_integrity_manifest(manifest, tmp_path / "integrity.json")
    (tmp_path / "data.csv").write_bytes(b"abcdeg")

    result = verify_integrity_manifest(tmp_path, "integrity.json")

    assert result["valid"] is False
    assert result["issues"] == [
        {"path": "data.csv", "issue": "sha256 mismatch"}
    ]
