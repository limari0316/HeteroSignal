# HeteroSignal — Initial Architecture

## Design principle

HeteroSignal is organised as a sequence of explicit stages. Each stage should have a clear input, output, and validation rule. This makes the workflow easier to test, reproduce, and explain.

## Planned data flow

```text
External economic sources
        |
        v
Data ingestion
        |
        v
Validation and standardisation
        |
        v
Structured storage (SQL)
        |
        +----------------------+
        |                      |
        v                      v
Quantitative indicators   Text documents
        |                      |
        v                      v
Feature engineering       NLP signal extraction
        |                      |
        +----------+-----------+
                   |
                   v
          Integrated feature set
                   |
                   v
       Baseline forecasting / ML
                   |
                   v
       Evaluation and interpretation
```

## Current implementation

The first implementation milestone contains:
- CSV ingestion without silent transformations;
- reusable checks for required columns and empty tables;
- automated tests for those checks;
- basic Python packaging and development configuration.

## Planned milestones

1. **Foundation:** package structure, ingestion, validation, and tests.
2. **Data model:** define a documented schema for economic observations and source metadata.
3. **Storage:** persist validated observations in a relational database and query them with SQL.
4. **Text pipeline:** process a small, licensed corpus of economic documents and extract candidate signals.
5. **Modelling:** create transparent baselines and compare forecasting approaches.
6. **Evaluation:** assess data quality, predictive performance, robustness, and limitations.

## Data provenance

Every external dataset should have a source name, source URL, retrieval date, licence or usage terms, and a description of its variables. Raw data should remain separate from processed data.

## Important limitation

The architecture is a development plan, not a claim that all components already exist. Features will be marked as implemented only after code and tests support that claim.
