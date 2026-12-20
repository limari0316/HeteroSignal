# Implementation status

This page distinguishes committed code from planned research work. A committed
module is not automatically considered scientifically validated.

## Implemented in the repository

- CSV ingestion with basic file checks.
- Required-column and non-empty input validation helpers.
- Descriptive data-quality profiling for missing values and duplicate rows.
- Standardisation of economic observation tables (column names, text dimensions, dates, numeric values).
- An initial CSV pipeline connecting ingestion, profiling, and standardisation.
- Synthetic numeric and country-tagged text samples using fictional countries.
- A paginated World Bank Indicators API v2 client that normalises annual observations to the project schema; API responses are tested with mocked fixtures, not live calls.\n- A command-line retrieval workflow that writes a multi-country CSV extract and a UTC-timestamped JSON provenance sidecar.\n- An automated GitHub Actions workflow for retrieving the configured World Bank comparison sample and committing the extract, provenance, and coverage report.\n- A real-data coverage validator that reports missing country-years without imputing them, and checks duplicate keys and configured dimensions.
- PostgreSQL-compatible relational schema for sources, indicators, numeric observations, text documents, and auditable text-signal results, with monthly cross-source analytical SQL examples (no live database adapter or database execution tests yet).
- An interpretable rule-based text signal prototype with a documented keyword lexicon, auditable matched phrases, and whole-phrase matching.
- Country-month integration of numeric indicators and text-derived signals, including document counts and explicit source-coverage indicators.
- Naive and moving-average forecasting baselines with MAE/RMSE evaluation helpers, plus an expanding-window rolling-origin comparison utility.
- An experimental Random Forest regression utility with chronological holdout evaluation and MAE/RMSE/R-squared metrics.
- Unit and integration tests for ingestion, profiling, standardisation, text signals, forecasting, feature integration, and supervised modelling.
- A runnable synthetic integration demonstration at `examples/run_demo.py`.
- An optional Streamlit dashboard for exploring the synthetic integrated dataset.
- GitHub Actions workflow configured to run pytest on pushes and pull requests.

## Verification status

- The initial CSV pipeline test suite passed in GitHub Actions.
- Whole-phrase NLP matching was added after CI exposed a substring collision: the word "disinflation" was also being counted as "inflation".
- The country-month integration and supervised modelling modules have been committed with dedicated tests.
- The latest expanded test suite passed in GitHub Actions before the command-line retrieval workflow was added; the multi-country CLI extension, JSON-config loading, and latest syntax correction passed the compile and test steps in GitHub Actions. A live 20-country API extraction is being attempted through the dedicated retrieval workflow; its output must be inspected before the data can be treated as validated.
- The Random Forest tests use generated data to verify implementation behaviour only. They do not establish economic predictive performance.

## Planned

- Inspect the first live 20-country extract and coverage report, review indicator-level metadata and third-party restrictions, and document any gaps or definition changes before analysis.
- Add source-specific validation, frequency reconciliation, and publication-delay metadata.
- Implement database loading and integration tests against PostgreSQL.
- Add licensed text ingestion, entity resolution, topic extraction, and multilingual NLP evaluation.
- Evaluate the rule-based text baseline against a manually reviewed annotation set.
- Add rolling-origin or expanding-window evaluation and compare all models on licensed real-world data.
- Extend the dashboard to real-data workflows after source validation; add uncertainty analysis and model explainability.
- Add source-specific validation, frequency reconciliation, and publication-delay metadata.

Synthetic sample values and documents are fictional demonstration material. They
are not official statistics or real news and must not be used to support
substantive economic claims. The current NLP and ML components are prototypes,
not validated early-warning models.
