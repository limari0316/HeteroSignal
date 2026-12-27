"""Fetch official RSS/Atom feeds and save derived signals with provenance only."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from heterosignal.rss_ingestion import build_rss_signal_extract, fetch_rss_documents


def fetch_configured_signals(
    config_path: Path,
    output_path: Path,
) -> tuple[pd.DataFrame, dict[str, object]]:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    max_items = int(config.get("max_items_per_source", 40))
    documents: list[pd.DataFrame] = []
    successful_sources: list[str] = []
    empty_sources: list[str] = []
    source_results: list[dict[str, object]] = []
    feed_parse_diagnostics: list[dict[str, object]] = []
    errors: list[dict[str, str]] = []

    for source in config["sources"]:
        try:
            frame = fetch_rss_documents(
                [source], max_items_per_source=max_items,
                diagnostics=feed_parse_diagnostics,
            )
            documents.append(frame)
            if frame.empty:
                empty_sources.append(source["source_id"])
                source_results.append({
                    "source_id": source["source_id"],
                    "status": "success_empty",
                    "documents": 0,
                })
            else:
                successful_sources.append(source["source_id"])
                source_results.append({
                    "source_id": source["source_id"],
                    "status": "success_with_records",
                    "documents": int(len(frame)),
                })
        except Exception as exc:  # Keep one unavailable feed from blocking the others.
            error = {
                "source_id": source.get("source_id", "unknown"),
                "error_type": type(exc).__name__,
                "message": str(exc)[:500],
            }
            errors.append(error)
            source_results.append({
                "source_id": error["source_id"],
                "status": "error",
                "error_type": error["error_type"],
                "message": error["message"],
            })

    if documents:
        all_documents = pd.concat(documents, ignore_index=True)
    else:
        all_documents = pd.DataFrame()

    if all_documents.empty:
        raise RuntimeError(
            "No RSS/Atom entries were retrieved; inspect feed availability and configuration."
        )

    # Topic-specific feeds can publish the same release. Keep one record per
    # canonical source URL so duplicate syndication does not inflate coverage.
    document_count_before_deduplication = len(all_documents)
    all_documents = all_documents.drop_duplicates(subset=["source_url"], keep="first").reset_index(drop=True)
    duplicate_documents_removed = document_count_before_deduplication - len(all_documents)

    signals = build_rss_signal_extract(all_documents)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    signals.to_csv(output_path, index=False)

    signal_columns = ["inflation_pressure", "labour_weakness", "economic_slowdown"]
    risk_columns = [f"{column}_risk_matches" for column in signal_columns]
    resilience_columns = [f"{column}_resilience_matches" for column in signal_columns]
    risk_counts = signals[risk_columns].fillna(0)
    resilience_counts = signals[resilience_columns].fillna(0)
    matched_documents = signals["signal_count"].fillna(0).gt(0)
    risk_documents = risk_counts.gt(0).any(axis=1)
    resilience_documents = resilience_counts.gt(0).any(axis=1)
    coverage_frame = signals.assign(
        has_signal=matched_documents,
        has_risk_signal=risk_documents,
        has_resilience_signal=resilience_documents,
    )
    source_coverage = (
        coverage_frame.groupby("source", dropna=False)
        .agg(
            documents=("document_id", "count"),
            documents_with_signal=("has_signal", "sum"),
            documents_with_risk_signal=("has_risk_signal", "sum"),
            documents_with_resilience_signal=("has_resilience_signal", "sum"),
        )
        .reset_index()
    )
    source_coverage["signal_rate"] = source_coverage["documents_with_signal"] / source_coverage["documents"]
    source_coverage["risk_signal_rate"] = source_coverage["documents_with_risk_signal"] / source_coverage["documents"]
    language_coverage = (
        coverage_frame.groupby("language", dropna=False)
        .agg(
            documents=("document_id", "count"),
            documents_with_signal=("has_signal", "sum"),
            documents_with_risk_signal=("has_risk_signal", "sum"),
            documents_with_resilience_signal=("has_resilience_signal", "sum"),
        )
        .reset_index()
    )
    language_coverage["signal_rate"] = language_coverage["documents_with_signal"] / language_coverage["documents"]
    language_coverage["risk_signal_rate"] = language_coverage["documents_with_risk_signal"] / language_coverage["documents"]
    category_matches = {
        column: int(signals["matched_terms_by_category"].map(lambda values: bool(values.get(column, []))).sum())
        for column in signal_columns
    }
    category_risk_matches = {
        column: int(risk_counts[f"{column}_risk_matches"].gt(0).sum())
        for column in signal_columns
    }
    category_resilience_matches = {
        column: int(resilience_counts[f"{column}_resilience_matches"].gt(0).sum())
        for column in signal_columns
    }
    topic_columns = [column for column in signals.columns if column.startswith("topic_")]
    topic_document_counts = {
        column.removeprefix("topic_"): int(
            pd.to_numeric(signals[column], errors="coerce").fillna(0).gt(0).sum()
        )
        for column in topic_columns
    }
    macro_topic_documents = (
        pd.to_numeric(signals["has_macro_topic"], errors="coerce").fillna(0).gt(0)
        if "has_macro_topic" in signals else pd.Series(False, index=signals.index)
    )
    metadata: dict[str, object] = {
        "dataset_name": config.get("dataset_name", "official_economic_text_signals"),
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "configured_sources": [source["source_id"] for source in config["sources"]],
        "successful_sources": successful_sources,
        "empty_sources": empty_sources,
        "source_results": source_results,
        "feed_parse_diagnostics": feed_parse_diagnostics,
        "source_errors": errors,
        "document_count": len(all_documents),
        "duplicate_documents_removed": duplicate_documents_removed,
        "signal_rows": len(signals),
        "documents_with_signal": int(matched_documents.sum()),
        "document_signal_rate": float(matched_documents.mean()),
        "documents_with_risk_signal": int(risk_documents.sum()),
        "document_risk_signal_rate": float(risk_documents.mean()),
        "documents_with_resilience_signal": int(resilience_documents.sum()),
        "documents_with_mixed_evidence": int((risk_documents & resilience_documents).sum()),
        "category_document_counts": category_matches,
        "category_risk_document_counts": category_risk_matches,
        "category_resilience_document_counts": category_resilience_matches,
        "documents_with_macro_topic": int(macro_topic_documents.sum()),
        "macro_topic_document_rate": float(macro_topic_documents.mean()) if len(signals) else 0.0,
        "macro_topic_document_counts": topic_document_counts,
        "source_coverage": source_coverage.to_dict(orient="records"),
        "language_coverage": language_coverage.to_dict(orient="records"),
        "output_file": output_path.name,
        "note": (
            "Derived directional signals and non-directional macro-topic coverage from RSS/Atom titles "
            "and available text fields. Macro-topic mentions are not risk classifications. "
            "Raw feed text is not stored. Review source terms and copyright "
            "conditions before redistribution or research use."
        ),
    }
    output_path.with_suffix(".metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return signals, metadata


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Fetch official economic RSS feeds and extract auditable text signals."
    )
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    signals, metadata = fetch_configured_signals(args.config, args.output)
    print(
        f"Saved {len(signals)} official-feed signal records from "
        f"{len(metadata['successful_sources'])} sources to {args.output}"
    )
    print(f"Saved retrieval metadata to {args.output.with_suffix('.metadata.json')}")


if __name__ == "__main__":
    main()
