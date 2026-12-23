# HeteroSignal

[![Python tests](https://github.com/limari0316/HeteroSignal/actions/workflows/tests.yml/badge.svg)](https://github.com/limari0316/HeteroSignal/actions/workflows/tests.yml)
[![Data integrity manifest](https://github.com/limari0316/HeteroSignal/actions/workflows/data-integrity.yml/badge.svg)](https://github.com/limari0316/HeteroSignal/actions/workflows/data-integrity.yml)

**An Intelligent System for Heterogeneous Economic Data Integration and Early Warning**

HeteroSignal is an educational portfolio project exploring how heterogeneous economic information can be transformed into structured, interpretable signals for monitoring and early-warning analysis.

## Research focus

The project is scoped around data and intelligence for heterogeneous systems:
it combines sources with different schemas, frequencies, geographic levels,
languages, and structures. Its main research challenge is not simply model
training, but preserving provenance and making integration assumptions
explicit before applying NLP or predictive methods.

## Project motivation

Economic information is distributed across numerical indicators, statistical tables, reports, and news. Integrating these sources requires a reproducible workflow that preserves provenance, handles differences in structure, and connects text-derived information with quantitative data.

## Implemented components

- CSV ingestion, data validation, quality profiling, and standardisation.
- A paginated World Bank Indicators API v2 connector with source attribution and provenance; live retrieval runs in GitHub Actions while unit tests use mocked API responses.
- A small public statistical API transport client for SDMX and compatible OData services, with CSV/JSON/XML decoding and an automated reachability probe for INSEE, STATEC, the National Bank of Belgium, and Statistics Netherlands. These are discovery/probe integrations; production dataflow selection and normalization remain in progress. See [API integration notes](docs/api_integration.md).
- A reproducible initial CSV pipeline.
- A 100-organization national economic source discovery registry covering the 20-country panel; 78 candidates are explicitly marked unverified and are not represented as active feeds. See [source registry and verification workflow](docs/source_registry.md) and the [documentation-backed endpoint inventory](data/source_registry/documented_endpoints.csv).
- An interpretable multilingual rule-based NLP prototype for English, French, Spanish, Italian, and German economic text signals (not a trained model), with whole-phrase matching, explicit unsupported-language handling, and a human-annotation evaluation harness. The annotation template is intentionally blank; real-world NLP performance is not yet evaluated. See the [human annotation protocol](docs/text_signal_annotation_protocol.md) and the prefilled [113-document annotation queue](data/annotations/annotation_queue.csv).
- Provenance-aware RSS/Atom ingestion across 19 configured official feeds. The 2026-12-23 retrieval snapshot contains 284 unique records from 15 successful feeds; four Istat topic feeds timed out in the GitHub Actions runner. Thirteen duplicate source URLs were removed. Four documents (1.4%) contain at least one rule-based risk signal; this low rate is a diagnostic, not an estimate of macroeconomic risk prevalence. Source- and language-level coverage diagnostics are recorded in the metadata sidecar. Available feed text is processed in memory and excluded from committed signal extracts.
- An official BLS monthly U.S. macro panel (CPI, unemployment, nonfarm payrolls) integrated with official economic text signals; the first run produced one matched month. See [BLS data](docs/bls_data.md) and [integration results](docs/real_data_monthly_integration.md).
- A GraphML provenance graph connecting geographies, sources, indicators, observations, documents, and derived signal categories; see [knowledge graph design](docs/knowledge_graph.md).
- Country-period integration of numeric indicators and precomputed text-derived signals, with explicit full-outer-join coverage.
- Naive and moving-average forecasting baselines, expanding-window rolling-origin evaluation, and MAE/RMSE helpers.
- Reproducible rolling-origin benchmark outputs for all 120 real country-indicator series using the refreshed 2000–2025 WDI extract; see [updated results](docs/real_data_baseline_results.md).
- A lagged-feature GDP-growth benchmark comparing Random Forest, Extra Trees, and Gradient Boosting with naive and moving-average baselines; it includes four expanding-window temporal folds and Random Forest permutation importance. Results remain exploratory. See [ML experiment results](docs/real_data_ml_experiment.md).

- An optional Streamlit dashboard for exploring official WDI observations, coverage, forecasting/ML results, official text signals, and provenance-graph metadata; synthetic fixtures remain separate demonstrations.
- PostgreSQL schema, optional idempotent WDI loader, and analytical SQL; PostgreSQL integration tests run against a service container in CI.
- Optional idempotent PostgreSQL persistence for derived RSS text-document metadata and auditable signal scores; full article text is not stored.
- SHA-256 integrity manifests for processed datasets, provenance sidecars, metrics, and graph exports; see [data integrity](docs/data_integrity.md).
- Automated tests and a GitHub Actions workflow.

A command-line World Bank retrieval workflow writes a CSV extract and a UTC-stamped JSON provenance sidecar. A committed configuration defines an initial annual comparison across 20 countries and six macroeconomic indicators; an automated GitHub Actions workflow attempts retrieval and produces a coverage report. See [CLI instructions](docs/cli.md), [PostgreSQL persistence](docs/database.md), and [implementation status](docs/implementation_status.md) for what is implemented, awaiting verification, and planned. Method details are available in [feature integration](docs/feature_integration.md), [supervised modelling](docs/modeling.md), [World Bank data access](docs/world_bank_data.md), and [official RSS ingestion](docs/rss_ingestion.md). The [architecture overview](docs/architecture.md) and [portfolio walkthrough](docs/portfolio_guide.md) provide a system map and a concise guide to the technical evidence.

## Planned workflow

1. **Data ingestion** — collect and document openly available economic datasets and text sources.
2. **Data quality and integration** — validate, clean, standardise, and reconcile heterogeneous records.
3. **Structured storage** — organise processed data in a relational database and query it with SQL.
4. **Text analytics** — explore NLP methods for identifying entities, topics, and potentially relevant economic signals.
5. **Feature engineering** — combine quantitative indicators with text-derived features using explicit country-period keys (implemented prototype).
6. **Predictive analysis** — establish transparent statistical baselines and an experimental chronological Random Forest baseline.
7. **Evaluation and interpretation** — assess data quality and model performance, document limitations, and communicate results.

Planned components will be described as completed only after they have been implemented and tested.

Development setup, test commands, and data-handling rules are in [CONTRIBUTING.md](CONTRIBUTING.md).

## Run the demonstration

Run the integrated feature example from the repository root:

```bash
python -m pip install -e ".[dev]"
python examples/run_demo.py
```

To launch the optional interactive dashboard:

```bash
python -m pip install -e ".[dashboard]"
streamlit run app.py
```

The dashboard defaults to official WDI and recent central-bank RSS signals, with synthetic fixtures kept separate. The WDI comparison extract currently requests 2000–2025; other official sources have different time windows and are not presented as a contemporaneous joined dataset. See [dashboard instructions](docs/dashboard.md).

## Technical direction

- Python for data processing and modelling
- SQL for structured storage and analytical queries
- pandas and scikit-learn for data preparation and baseline modelling
- NLP libraries selected according to the final text-data task
- Reproducible experiments, automated tests, and documentation

## Initial repository structure

```text
HeteroSignal/
├── data/                 # synthetic samples and processed official extracts
├── notebooks/            # exploratory analysis and experiments
├── src/                  # reusable application code
├── tests/                # automated tests
├── docs/                 # architecture, methodology, and implementation status
├── requirements.txt      # project dependencies
├── sql/                  # relational schema and analytical queries
└── README.md
```

Large raw datasets and restricted files will not be committed unless their licences and suitability have been checked.

## Current status

**Stage: integrated prototype with refreshed real-data ingestion.** The latest committed WDI extract contains 3,115 observations for 20 countries and six indicators over the requested 2000–2025 window. Coverage is 116/120 fully complete country-indicator series (96.7%); three series lack a 2025 observation (U.S. inflation, U.S. trade, and Japan trade), while Luxembourg FDI lacks 2000–2001. The extract was retrieved on 2026-12-22; see `data/processed/international_indicators.metadata.json` and `coverage_report.csv` for provenance and exact coverage. The GDP-growth benchmark uses 340 training rows through 2019 and 120 test rows from 2020–2025. Extra Trees has the best aggregate holdout MAE (2.528) and RMSE (3.695), with modest R² (0.079); Gradient Boosting has the lowest mean fold MAE (1.737) across four expanding-window tests. These are exploratory results, not validated forecasts. The repository contains 79 recent records from eight RSS feeds across four central-bank institutions; two documents have a non-zero directional rule-based signal (2.5%); this low coverage is reported transparently rather than inflated by neutral topic mentions. The integrated provenance graph contains 3,231 nodes and 9,505 edges. The monthly BLS and RSS sources still overlap too little for time-series inference. Synthetic files under `data/sample/` remain demonstration fixtures. Automated test status is tracked in [GitHub Actions](https://github.com/limari0316/HeteroSignal/actions).

## Research and learning objectives

- Integrate information with different structures and levels of granularity.
- Build a transparent and reproducible data pipeline.
- Explore how text-derived information can complement conventional economic indicators.
- Compare simple baselines with more advanced predictive approaches.
- Communicate assumptions, uncertainty, and limitations clearly.

## Responsible use

This project is intended for educational and analytical purposes. Any early-warning outputs will be treated as experimental indicators, not definitive forecasts or policy recommendations. Data provenance, licensing, methodological limitations, and reproducibility will be documented.

## Licence

No licence has been selected yet. Until a licence is added, reuse of this repository's code and materials is not automatically granted.
