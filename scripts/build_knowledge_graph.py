"""Build and export a GraphML provenance graph for the monthly data sources."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from heterosignal.knowledge_graph import (
    build_provenance_graph,
    graph_summary,
    write_provenance_graph,
)


def export_provenance_graph(
    observations_path: Path,
    documents_path: Path,
    graph_output: Path,
    metadata_output: Path,
) -> dict[str, object]:
    observations = pd.read_csv(observations_path)
    documents = pd.read_csv(documents_path)
    graph = build_provenance_graph(observations, documents)
    write_provenance_graph(graph, graph_output)

    metadata: dict[str, object] = {
        "dataset_name": "heterosignal_provenance_graph",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "numeric_source_file": observations_path.name,
        "text_source_file": documents_path.name,
        "graph_file": graph_output.name,
        "raw_text_stored": False,
        **graph_summary(graph),
    }
    metadata_output.parent.mkdir(parents=True, exist_ok=True)
    metadata_output.write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return metadata


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Export a provenance graph of numeric observations and text signals."
    )
    parser.add_argument("--observations", type=Path, required=True)
    parser.add_argument("--documents", type=Path, required=True)
    parser.add_argument("--graph-output", type=Path, required=True)
    parser.add_argument("--metadata-output", type=Path, required=True)
    args = parser.parse_args()
    metadata = export_provenance_graph(
        args.observations,
        args.documents,
        args.graph_output,
        args.metadata_output,
    )
    print(
        f"Exported provenance graph with {metadata['node_count']} nodes "
        f"and {metadata['edge_count']} edges."
    )


if __name__ == "__main__":
    main()
