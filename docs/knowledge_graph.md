# Heterogeneous provenance graph

The project exports a GraphML provenance graph that links:

- geographic entities (national ISO3 codes and explicitly labelled regions);
- economic indicators and individual numeric observations;
- data publishers and sources;
- official RSS documents and their source URLs;
- rule-based economic signal categories attached to documents.

The graph is a **provenance and relationship graph**, not a semantic knowledge
graph of people, organisations, events, or causal claims. It does not infer
relationships from article content. Signal edges are created when at least one risk-direction or resilience-direction phrase is matched. Each edge stores the net score plus separate risk and resilience match counts, so mixed evidence is retained even when the net score is zero.

## Export

The graph is rebuilt by the WDI/text graph workflow and the national-data integration workflow from the full international WDI panel, the supplementary native-frequency national observations layer and the official text-signal snapshot. It writes:

- `data/processed/heterosignal_provenance.graphml`
- `data/processed/heterosignal_provenance_graph.metadata.json`

Install the graph extra and run manually:

```bash
python -m pip install -e ".[graph]"
python scripts/build_knowledge_graph.py \
  --observations data/processed/international_indicators.csv \
  --documents data/processed/official_economic_text_signals.csv \
  --supplemental-observations data/processed/national_official_observations.csv \
  --graph-output data/processed/heterosignal_provenance.graphml \
  --metadata-output data/processed/heterosignal_provenance_graph.metadata.json
```

The GraphML file can be inspected with NetworkX or opened in compatible graph
visualisation software. The graph contains source references and derived
signal scores, not raw article text.

## Geographic semantics

National codes such as USA, CAN, and AUS are represented as country nodes.
The euro area code EMU is represented as a region node. This prevents a
regional ECB communication from being silently treated as a national
observation for an individual euro-area country.

## Limitations

The current graph captures data lineage and explicit source relationships across the international WDI observations and the available official text snapshot.
It does not yet include entity resolution, topic hierarchies, multilingual
concept alignment, or causal/semantic edges. Those require separately
evaluated extraction methods and should not be inferred from keyword matches.


## Latest international export

The latest committed graph contains **26,012 nodes and 77,141 edges**: 464 document nodes, 25,403 numeric observation nodes, 21 geography nodes (20 countries plus the euro-area region), 74 indicator nodes, two signal-category nodes and 48 source nodes. Numeric observations comprise 3,115 annual WDI records plus 22,288 supplementary national-source records across all 20 countries. The graph contains four `has_signal` edges in this snapshot. The separate monthly U.S. graph remains independent.

## Separate monthly U.S. graph

The U.S. BLS monthly integration exports a second graph so it cannot overwrite the international WDI graph. Its outputs are:

- `data/processed/heterosignal_us_monthly_provenance.graphml`
- `data/processed/heterosignal_us_monthly_provenance_graph.metadata.json`

The Streamlit dashboard presents the international and monthly U.S. graphs separately. The international graph remains the primary cross-country portfolio artifact.
