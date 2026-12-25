"""Probe documented public statistical API discovery endpoints."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from heterosignal.sdmx import SDMXClient


def _content_type_matches(actual: str, expected: list[str]) -> bool:
    if not expected:
        return True
    normalized = actual.split(";", 1)[0].strip().lower()
    return any(
        normalized == item.strip().lower()
        or normalized.startswith(item.strip().lower() + "+")
        for item in expected
    )


def probe_sources(config_path: Path, output_path: Path) -> dict[str, object]:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    client = SDMXClient(timeout=45)
    results: list[dict[str, object]] = []
    for source in config["sources"]:
        record: dict[str, object] = {
            "source_id": source["source_id"],
            "organization": source["organization"],
            "country": source["country"],
            "protocol": source["protocol"],
            "url": source["discovery_url"],
        }
        try:
            response = client.get(
                source["discovery_url"],
                accept=source.get("accept", "*/*"),
                headers=source.get("headers"),
            )
            expected_types = source.get("expected_content_types", [])
            type_matches = _content_type_matches(response.content_type, expected_types)
            status = (
                "reachable"
                if 200 <= response.status_code < 300 and type_matches
                else "unexpected_content_type"
                if 200 <= response.status_code < 300
                else "http_error"
            )
            record.update(
                {
                    "status": status,
                    "http_status": response.status_code,
                    "content_type": response.content_type,
                    "expected_content_types": expected_types,
                    "content_type_matches": type_matches,
                    "response_bytes": len(response.body),
                    "response_preview": response.body[:50000].decode("utf-8", errors="replace"),
                }
            )
        except Exception as exc:  # Keep one provider outage from blocking other probes.
            record.update(
                {
                    "status": "error",
                    "error_type": type(exc).__name__,
                    "error": str(exc)[:500],
                }
            )
        results.append(record)

    metadata: dict[str, object] = {
        "dataset_name": "heterosignal_public_api_probe",
        "probed_at_utc": datetime.now(timezone.utc).isoformat(),
        "configured_sources": len(results),
        "reachable_sources": sum(item["status"] == "reachable" for item in results),
        "failed_sources": sum(item["status"] != "reachable" for item in results),
        "results": results,
        "note": (
            "Reachability is not proof of a complete data integration. "
            "Provider-specific dataflow/table selection, pagination, schema mapping, "
            "licensing and reproducibility checks remain separate steps."
        ),
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(metadata, indent=2, ensure_ascii=False))
    return metadata


def main() -> None:
    parser = argparse.ArgumentParser(description="Probe documented official statistical API endpoints.")
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    probe_sources(args.config, args.output)


if __name__ == "__main__":
    main()
