from __future__ import annotations

import pandas as pd
import pytest

from heterosignal.knowledge_graph import (
    build_provenance_graph,
    graph_summary,
    write_provenance_graph,
)
from scripts.build_knowledge_graph import export_provenance_graph


def test_build_provenance_graph_links_numeric_and_text_provenance(tmp_path) -> None:
    pytest.importorskip("networkx")
    observations = pd.DataFrame(
        [{
            "country": "USA",
            "indicator": "cpi_u_sa",
            "date": "2026-11-01",
            "value": 337.2,
            "unit": "index",
            "source": "U.S. Bureau of Labor Statistics",
        }]
    )
    documents = pd.DataFrame(
        [{
            "document_id": "doc-1",
            "country": "USA",
            "geography_level": "country",
            "published_at": "2026-11-12T10:00:00+00:00",
            "source": "Federal Reserve",
            "source_url": "https://example.org/release",
            "title": "Inflation pressure remains elevated",
            "language": "en",
            "inflation_pressure": 1,
            "labour_weakness": 0,
            "economic_slowdown": 0,
        }]
    )

    graph = build_provenance_graph(observations, documents)
    summary = graph_summary(graph)
    output = write_provenance_graph(graph, tmp_path / "provenance.graphml")

    assert summary["node_type_counts"] == {
        "document": 1,
        "geography": 1,
        "indicator": 1,
        "observation": 1,
        "signal_category": 1,
        "source": 2,
    }
    assert summary["edge_count"] == 6
    assert output.exists()
    document_node = graph.nodes["document:doc-1"]
    assert "text" not in document_node
    assert graph.has_edge("document:doc-1", "signal:inflation_pressure")


def test_build_provenance_graph_preserves_region_geography() -> None:
    pytest.importorskip("networkx")
    observations = pd.DataFrame(
        columns=["country", "indicator", "date", "value", "source"]
    )
    documents = pd.DataFrame(
        [{
            "document_id": "ecb-1",
            "country": "EMU",
            "geography_level": "region",
            "published_at": "2026-12-01T10:00:00+00:00",
            "source": "European Central Bank",
            "source_url": "https://example.org/ecb",
            "title": "ECB communication",
            "language": "en",
            "inflation_pressure": 0,
            "labour_weakness": 0,
            "economic_slowdown": 0,
        }]
    )

    graph = build_provenance_graph(observations, documents)

    assert graph.nodes["geography:EMU"]["geography_level"] == "region"


def test_build_provenance_graph_keeps_mixed_direction_signal_edge() -> None:
    pytest.importorskip("networkx")
    observations = pd.DataFrame(columns=["country", "indicator", "date", "value", "source"])
    documents = pd.DataFrame([{
        "document_id": "mixed-1", "country": "ITA", "geography_level": "country",
        "published_at": "2026-03-01T10:00:00+00:00", "source": "Istat",
        "source_url": "https://example.org/mixed", "title": "Mixed labour indicators",
        "language": "en", "inflation_pressure": 0, "labour_weakness": 0,
        "economic_slowdown": 0, "labour_weakness_risk_matches": 1,
        "labour_weakness_resilience_matches": 1,
    }])

    graph = build_provenance_graph(observations, documents)

    edge = graph.edges["document:mixed-1", "signal:labour_weakness"]
    assert edge["score"] == 0
    assert edge["risk_matches"] == 1
    assert edge["resilience_matches"] == 1



def test_export_provenance_graph_includes_supplemental_official_observations(tmp_path) -> None:
    pytest.importorskip("networkx")
    base = tmp_path / "base.csv"
    supplemental = tmp_path / "supplemental.csv"
    documents = tmp_path / "documents.csv"
    graph_path = tmp_path / "combined.graphml"
    metadata_path = tmp_path / "combined.metadata.json"

    pd.DataFrame([{
        "country": "USA", "indicator": "wdi_gdp_growth", "date": "2025-01-01",
        "value": 2.0, "unit": "%", "source": "World Bank WDI",
    }]).to_csv(base, index=False)
    pd.DataFrame([{
        "country": "JPN", "indicator": "cpi_all_items_2025_100",
        "date": "2025-01-01", "value": 100.0, "unit": "index_points",
        "source": "Statistics Bureau of Japan", "frequency": "monthly",
        "index_base": "2025=100",
    }]).to_csv(supplemental, index=False)
    pd.DataFrame(columns=[
        "document_id", "country", "geography_level", "published_at",
        "source", "source_url", "title", "language",
        "inflation_pressure", "labour_weakness", "economic_slowdown",
    ]).to_csv(documents, index=False)

    metadata = export_provenance_graph(
        base, documents, graph_path, metadata_path, [supplemental]
    )

    import networkx as nx

    graph = nx.read_graphml(graph_path)
    assert "observation:JPN:cpi_all_items_2025_100:2025-01-01" in graph
    assert metadata["node_type_counts"]["observation"] == 2
    assert metadata["supplemental_numeric_source_files"] == ["supplemental.csv"]
