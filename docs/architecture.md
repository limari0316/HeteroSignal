# Architecture and data flow

HeteroSignal is organised as a reproducible pipeline with explicit boundaries
between source ingestion, transformation, derived features, persistence,
evaluation, and presentation.

```mermaid
flowchart TD
    A[World Bank WDI API] --> B[Annual numeric ingestion]
    C[BLS API] --> D[Monthly numeric ingestion]
    E[Official RSS / Atom feeds] --> F[Document metadata and in-memory text]
    F --> G[Rule-based multilingual signal extraction]
    B --> H[Validation and provenance sidecars]
    D --> I[Monthly feature integration]
    G --> I
    H --> J[Processed datasets]
    I --> J
    J --> K[PostgreSQL loaders]
    J --> L[Forecast baselines and ML experiment]
    J --> M[GraphML provenance graph]
    J --> N[Streamlit dashboard]
    L --> N
    M --> N
```

## Component responsibilities

| Layer | Main implementation | Responsibility |
|---|---|---|
| Source ingestion | `world_bank.py`, `bls.py`, `rss_ingestion.py` | Retrieve structured indicators and official feed entries |
| Quality and standardisation | `validation.py`, `quality.py`, `transform.py` | Check schemas, profile missingness and duplicates, standardise values |
| Text analytics | `text_signals.py`, `multilingual_signals.py`, `text_evaluation.py` | Produce interpretable phrase-based category scores and compare them with reviewed labels |
| Integration | `feature_integration.py` | Aggregate to explicit geography-period keys and preserve unmatched records |
| Persistence | `database.py`, `sql/schema.sql` | Upsert numeric observations and derived text-signal metadata |
| Provenance | `knowledge_graph.py`, integrity tooling | Represent source lineage and verify processed-file digests |
| Modelling | `forecasting.py`, `modeling.py` | Benchmark simple forecasts and an experimental Random Forest |
| Presentation | `app.py` | Explore official and synthetic datasets separately |

## Data contracts and boundaries

- Geography is supplied by source configuration. The pipeline does not infer a
  country's identity from article text.
- Annual WDI observations and monthly BLS observations retain their original
  frequency. They are not treated as interchangeable.
- Text-derived records keep source identifiers, URLs, timestamps, geography,
  language, and scores. Raw RSS text is processed in memory and excluded from
  committed extracts.
- Missing observations remain missing. Full-outer integration exposes
  numeric-only, text-only, and matched periods rather than filling gaps with
  zero.
- Graph edges describe explicit provenance and observed signal links. They do
  not imply causality or semantic relationships.
- Model evaluation is chronological. Current-vintage WDI data do not recreate
  historical publication vintages, so the ML benchmark is not a real-time
  backtest.

## Reproducibility

The repository includes configuration files, command-line scripts, workflow
definitions, provenance sidecars, test fixtures, and a SHA-256 manifest for
processed data. Live API workflows are separate from unit tests: mocked tests
check connector behaviour, while workflow runs record whether a live source
was reachable at a particular retrieval time.

See [implementation status](implementation_status.md) for the distinction
between implemented functionality, verified runs, and research still needed.
