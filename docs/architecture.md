# HeteroSignal architecture

## System objective

HeteroSignal explores a reproducible way to integrate heterogeneous economic
information: structured indicator observations and unstructured text. The
current implementation is an educational prototype, not a validated
early-warning service.

## Architecture overview

```mermaid
flowchart TD
    A[World Bank Indicators API v2] --> B[Ingestion and provenance]
    C[CSV datasets] --> B
    B --> D[Validation and standardisation]
    D --> E[Numeric observations]
    F[Licensed text source - planned] --> G[Text documents]
    G --> H[Rule-based NLP prototype]
    E --> I[Country-month feature integration]
    H --> I
    I --> J[Statistical forecasting baselines]
    I --> K[Chronological Random Forest baseline]
    J --> L[Evaluation and interpretation]
    K --> L
    I --> M[Streamlit demonstration dashboard]
    N[PostgreSQL schema and SQL examples] -. planned runtime adapter .-> E
    N -. planned runtime adapter .-> G
```

## Implemented components

- CSV ingestion, quality profiling, and standardisation.
- World Bank Indicators API v2 client for annual observations, including
  pagination and normalisation to the project observation schema.
- PostgreSQL schema for source metadata, numeric observations, text documents,
  and auditable text-signal results.
- Rule-based text signal extraction with matched-term outputs.
- Country-month integration of numeric indicators and document-level text
  signals. Full outer join semantics preserve source-only periods.
- Naive and moving-average forecasting baselines.
- An experimental Random Forest regression helper with chronological holdout.
- Synthetic integration example, optional Streamlit dashboard, automated tests,
  and GitHub Actions checks.

## Planned components

1. Licensed text ingestion and source-specific metadata.
2. Live World Bank data retrieval for selected indicators and a documented
   reproducible research dataset.
3. PostgreSQL loading adapter and database integration tests.
4. Entity resolution, topic extraction, and multilingual NLP evaluation.
5. Rolling-origin validation, model comparison, uncertainty, and explainability.
6. Dashboard support for validated real-data experiments.

## Data provenance and responsible use

Each source should record its publisher, URL, retrieval timestamp, licence,
indicator/document metadata, and transformations. World Bank data are
generally CC BY 4.0 unless indicator metadata specifies otherwise; third-party
datasets may have additional restrictions. Do not imply World Bank endorsement.

Synthetic records are fictional and are used only to test software behaviour.
The current text and ML methods have not been validated for operational or
policy use.
