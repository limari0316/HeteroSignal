# HeteroSignal

[![Python tests](https://github.com/limari0316/HeteroSignal/actions/workflows/tests.yml/badge.svg)](https://github.com/limari0316/HeteroSignal/actions/workflows/tests.yml)
[![Data integrity manifest](https://github.com/limari0316/HeteroSignal/actions/workflows/data-integrity.yml/badge.svg)](https://github.com/limari0316/HeteroSignal/actions/workflows/data-integrity.yml)

**An Intelligent System for Heterogeneous Economic Data Integration and Early Warning**

HeteroSignal is an educational research and portfolio prototype exploring how heterogeneous economic information can be integrated, traced to its sources, and analysed using transparent statistical, machine-learning and rule-based methods.

## Live dashboard

[Open the HeteroSignal Streamlit dashboard](https://heterosignal-isjva8onc8s2fbhmuurx5u.streamlit.app/)

The dashboard has eight sections: Overview, Country Explorer, Official National Data, National Data Comparison, Forecasting & Model Evaluation, News & Signals, Data & Knowledge Graph, and Data Catalogue & Coverage. It presents historical observations and experimental outputs; it does not provide a validated universal risk score or live early-warning alerts. See [dashboard documentation](docs/dashboard.md).
For a reviewer-facing summary of the current data snapshot, dashboard coverage, validation results and limitations, see the [portfolio release audit](docs/portfolio_release_audit.md).

## Research focus

The main technical challenge is integrating information with different schemas, frequencies, geographic levels, languages and structures while preserving data provenance and making harmonisation assumptions explicit. The project combines annual macroeconomic indicators, official statistical and central-bank publications, forecasting experiments, rule-based text screening and provenance graphs.

## Implemented components

- CSV ingestion, data validation, quality profiling and standardisation.
- A paginated World Bank Indicators API v2 connector with source attribution and provenance; live retrieval runs in GitHub Actions while unit tests use mocked API responses.
- Public statistical API and file-download adapters for official national sources, with CSV/JSON/XML decoding, provenance, frequency-aware normalization and validation. The supplementary national layer currently contains 22,288 observations across 91 monthly, quarterly and annual series for all 20 countries in the panel; see [national observations](docs/national_official_observations.md), the [South Korea integration note](docs/korea_oecd_integration.md), and the [source registry](docs/source_registry.md).
- A 100-organization national economic source-discovery registry covering the 20-country panel; 78 candidates are explicitly marked unverified and are not represented as active feeds. See [source registry and verification workflow](docs/source_registry.md).
- An interpretable multilingual rule-based NLP prototype for English, French, Spanish, Italian, German and Swedish economic text signals. It is not a trained classifier; the current collected publication snapshot includes English, German, French, Spanish and Swedish documents (10 Swedish records); Italian-language publications are not yet represented. The human-annotation template and protocol are available, but the pilot is too small to support meaningful precision/recall/F1 claims.
- Provenance-aware RSS/Atom ingestion across 24 configured official feeds. The latest retrieval snapshot (2026-12-28 07:16 UTC) contains 494 unique records; all 24 configured feeds returned records and the run reported no source errors. National publication records cover eleven countries (Canada, Russia, United States, Australia, United Kingdom, Germany, France, Spain, the Netherlands, Italy and Sweden), plus separate euro-area regional records. Twenty-seven documents (5.47%) contain at least one directional rule-based match: 22 have risk-direction evidence, 12 have resilience-direction evidence and 7 contain mixed evidence (categories overlap). Macro-topic coverage is recorded separately for 247 documents. These are screening flags, not estimates of economic risk prevalence or NLP accuracy; context flags prioritise human review and do not establish that a phrase is a confirmed economic signal.
- An annual World Bank WDI panel covering 20 countries and six indicators over 2000–2025. The latest committed extract contains 3,115 observations and 116 of 120 complete country-indicator series.
- A separate official U.S. BLS monthly macro panel (CPI, unemployment and nonfarm payrolls), with an experimental text-and-data integration graph.
- A GraphML provenance graph connecting geographies, sources, indicators, observations, documents and derived signal categories. The current international graph contains 26,044 nodes and 77,230 directed relationships, including 25,403 numeric observation nodes and 494 publication records; a separate U.S. monthly graph contains 608 nodes and 1,241 relationships. These are provenance graphs, not causal models.
- Naive and moving-average forecasting baselines, expanding-window rolling-origin evaluation, and a lagged-feature GDP-growth benchmark comparing tree-based machine-learning methods.
- A Streamlit dashboard for exploring official WDI observations, native-frequency national datasets, national/WDI comparisons, country coverage, model evaluation, official text signals and provenance-graph metadata.
- National-series quality controls: exact missing-period disclosure, frequency-aware recency screening, robust within-series large-change review and explicit disclosure that historical source vintages/revision deltas are not yet preserved.
- **Data Catalogue & Coverage** — processed asset inventory, country and series coverage, reconciliation diagnostics and CSV/JSON inspection.
- PostgreSQL schema, optional idempotent WDI loader, analytical SQL and PostgreSQL integration tests in CI.
- SHA-256 integrity manifests for processed datasets, provenance sidecars, metrics and graph exports.

## Forecasting results and limitations

The GDP-growth benchmark uses a chronological 2020–2025 holdout, with 340 training rows through 2019 and 120 test observations. Extra Trees has the lowest aggregate holdout MAE (2.528) and RMSE (3.695), but its R² is only 0.079. In a separate four-fold expanding-window experiment, Gradient Boosting has the lowest mean fold MAE (1.737). The best method changes across evaluation periods. These retrospective results use revised historical data; publication delays and real-time data availability are not reconstructed. They are exploratory comparisons, not validated forecasts or crisis alerts. See [ML experiment results](docs/real_data_ml_experiment.md).

## Run locally

From the repository root:

```bash
python -m pip install -r requirements.txt
# Optional: install development tools for tests and linting
python -m pip install -e ".[dev]"
streamlit run app.py
```

The dashboard reads committed official-data extracts. Synthetic fixtures remain separate demonstrations and are not mixed into the official results.

## Planned workflow

1. Broaden verified national-source coverage within the 20-country panel, prioritising comparable GDP, labour, trade and FDI series.
2. Reconcile definitions, units, frequencies and annual aggregation rules before merging source-specific pilots into a canonical dataset.
3. Strengthen forecasting with robust temporal validation, baseline comparisons and uncertainty analysis.
4. Expand document coverage and build a sufficiently large, independently reviewed annotation set before claiming NLP classification performance.
5. Develop graph analytics only where the relationships have clear semantics and answer a defined research question.
6. Maintain reproducibility, provenance, documentation and transparent limitations.

Planned capabilities will be described as completed only after implementation and testing.

## Technical direction

- Python for data processing and modelling
- SQL for structured storage and analytical queries
- pandas and scikit-learn for data preparation and baseline modelling
- NLP methods selected according to the final text-data task
- Reproducible experiments, automated tests and documentation

## Responsible use

HeteroSignal is intended for educational and analytical purposes. Phrase matches and model outputs are experimental indicators, not definitive forecasts or policy recommendations. A missing signal does not imply the absence of risk. Data provenance, licensing, methodological limitations and reproducibility are documented throughout the repository.

## Licence

No licence has been selected yet. Until a licence is added, reuse of this repository's code and materials is not automatically granted.
