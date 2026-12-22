"""Build a provenance graph for heterogeneous economic observations and signals."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

SIGNAL_COLUMNS = (
    "inflation_pressure",
    "labour_weakness",
    "economic_slowdown",
)


def _networkx():
    try:
        import networkx as nx
    except ImportError as exc:
        raise ImportError(
            "Provenance graph export requires the optional dependency; install heterosignal[graph]."
        ) from exc
    return nx


def build_provenance_graph(
    observations: pd.DataFrame,
    documents: pd.DataFrame,
) -> Any:
    """Create a directed graph of source, geography, observation, and signal provenance.

    The graph stores metadata and derived signal scores only. It never stores
    raw document text. Geographic scope is taken from the explicit document
    mapping; region codes such as EMU remain distinct from country codes.
    """
    nx = _networkx()
    observation_required = {"country", "indicator", "date", "value", "source"}
    document_required = {
        "document_id",
        "country",
        "geography_level",
        "published_at",
        "source",
        "source_url",
        "title",
        *SIGNAL_COLUMNS,
    }
    missing_observations = observation_required.difference(observations.columns)
    missing_documents = document_required.difference(documents.columns)
    if missing_observations:
        raise ValueError(f"Observations are missing columns: {sorted(missing_observations)}")
    if missing_documents:
        raise ValueError(f"Documents are missing columns: {sorted(missing_documents)}")

    graph = nx.DiGraph()
    graph.graph["name"] = "HeteroSignal provenance graph"
    graph.graph["description"] = (
        "Provenance links between sources, geographies, numeric observations, "
        "official documents, and rule-based text signal categories."
    )

    def add_geography(code: str, level: str) -> str:
        node_id = f"geography:{code}"
        if not graph.has_node(node_id):
            graph.add_node(
                node_id,
                node_type="geography",
                code=code,
                geography_level=level,
                label=code,
            )
        return node_id

    def add_source(name: str) -> str:
        node_id = f"source:{name}"
        graph.add_node(node_id, node_type="source", label=name, source_name=name)
        return node_id

    for row in observations.itertuples(index=False):
        country = str(row.country)
        indicator = str(row.indicator)
        date_value = pd.Timestamp(row.date).date().isoformat()
        geography_node = add_geography(country, "country")
        source_node = add_source(str(row.source))
        indicator_node = f"indicator:{indicator}"
        graph.add_node(
            indicator_node,
            node_type="indicator",
            code=indicator,
            label=indicator,
            unit=str(getattr(row, "unit", "")),
        )
        observation_node = f"observation:{country}:{indicator}:{date_value}"
        graph.add_node(
            observation_node,
            node_type="observation",
            label=f"{country} {indicator} {date_value}",
            geography_code=country,
            indicator_code=indicator,
            observation_date=date_value,
            value=float(row.value),
        )
        graph.add_edge(geography_node, observation_node, relationship="has_observation")
        graph.add_edge(observation_node, indicator_node, relationship="measures")
        graph.add_edge(observation_node, source_node, relationship="provided_by")

    for row in documents.itertuples(index=False):
        geography_code = str(row.country)
        geography_level = str(row.geography_level)
        geography_node = add_geography(geography_code, geography_level)
        source_node = add_source(str(row.source))
        document_node = f"document:{row.document_id}"
        graph.add_node(
            document_node,
            node_type="document",
            label=str(row.title),
            external_document_key=str(row.document_id),
            published_at=pd.Timestamp(row.published_at).isoformat(),
            source_url=str(row.source_url),
            language=str(getattr(row, "language", "")),
        )
        graph.add_edge(geography_node, document_node, relationship="has_document")
        graph.add_edge(document_node, source_node, relationship="published_by")

        for category in SIGNAL_COLUMNS:
            score = float(getattr(row, category))
            risk_value = getattr(row, f"{category}_risk_matches", None)
            resilience_value = getattr(row, f"{category}_resilience_matches", None)
            risk_matches = float(risk_value) if pd.notna(risk_value) else max(score, 0)
            resilience_matches = float(resilience_value) if pd.notna(resilience_value) else max(-score, 0)
            if score == 0 and risk_matches == 0 and resilience_matches == 0:
                continue
            signal_node = f"signal:{category}"
            graph.add_node(
                signal_node,
                node_type="signal_category",
                label=category,
                category=category,
            )
            graph.add_edge(
                document_node,
                signal_node,
                relationship="has_signal",
                score=score,
                risk_matches=risk_matches,
                resilience_matches=resilience_matches,
            )

    return graph


def graph_summary(graph: Any) -> dict[str, object]:
    """Return compact counts by node and edge type."""
    node_counts: dict[str, int] = {}
    edge_counts: dict[str, int] = {}
    for _, attributes in graph.nodes(data=True):
        node_type = str(attributes.get("node_type", "unknown"))
        node_counts[node_type] = node_counts.get(node_type, 0) + 1
    for _, _, attributes in graph.edges(data=True):
        relationship = str(attributes.get("relationship", "unknown"))
        edge_counts[relationship] = edge_counts.get(relationship, 0) + 1
    return {
        "node_count": graph.number_of_nodes(),
        "edge_count": graph.number_of_edges(),
        "node_type_counts": dict(sorted(node_counts.items())),
        "edge_type_counts": dict(sorted(edge_counts.items())),
    }


def write_provenance_graph(graph: Any, output_path: str | Path) -> Path:
    """Write the graph as GraphML for inspection in common graph tools."""
    nx = _networkx()
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    nx.write_graphml(graph, destination)
    return destination
