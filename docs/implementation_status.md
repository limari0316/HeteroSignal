# Implementation status

This page distinguishes committed code from planned research work. A committed
module is not automatically considered scientifically validated.

## Implemented in the repository

- CSV ingestion with basic file checks and required-column validation.
- Descriptive data-quality profiling for missing values and duplicate rows.
- Standardisation of economic observation tables (column names, text dimensions, dates, numeric values).
- An initial CSV pipeline connecting ingestion, profiling, and standardisation.
- Synthetic numeric and country-tagged text samples using fictional countries.
- A paginated World Bank Indicators API v2 client that normalises annual observations to the project schema. API response tests use mocked fixtures.
- A command-line retrieval workflow that writes a multi-country CSV extract and a UTC-timestamped JSON provenance sidecar; the current committed configuration requests 2000–2025 for 20 countries and six WDI indicators.
- An automated GitHub Actions workflow for retrieving the configured World Bank comparison sample and committing the extract, provenance, and coverage report.
- A real-data coverage validator that reports missing country-years without imputing them and checks duplicate keys and configured dimensions. The 2026-12-22 extract contains 3,115 observations (99.84% of possible cells), with 116/120 fully complete country-indicator series and three missing 2025 values.
- An expanding-window evaluation script that benchmarks naive and moving-average forecasts separately for each real country-indicator series, retaining out-of-sample predictions and MAE/RMSE; first results are documented in `docs/real_data_baseline_results.md`.
- PostgreSQL-compatible relational schema for sources, indicators, numeric observations, text documents, and auditable text-signal results, with analytical SQL examples.
- Optional SQLAlchemy/psycopg PostgreSQL loaders for idempotent WDI observation upserts and derived text-document/signal persistence; CI integration tests run against PostgreSQL 16. Full article text is not stored.
- An interpretable rule-based text signal prototype with a documented keyword lexicon, auditable matched phrases, Unicode-normalised whole-phrase matching, separate risk/resilience evidence counts, and a tested human-annotation evaluation utility.
- Language-specific economic phrase lexicons for English, French, Spanish, Italian, and German. Language is explicitly supplied by source metadata; unsupported languages raise an error. The current live RSS sources remain English-only.
- RSS/Atom ingestion across 12 official feeds from four central-bank institutions and Istat, with explicit country/region mapping, publication timestamps, stable document IDs, URL-level deduplication, and a weekly GitHub Actions retrieval workflow. The latest snapshot contains 113 unique records from all 12 feeds, with five duplicate URLs removed and no source errors. Thirteen documents contain matched phrases; eight have positive risk-direction scores and six have negative resilience-direction scores. One document contains both directions, so it is counted in both groups. Raw text is processed in memory and not stored in the committed signal extract. A 113-document blind annotation queue is prepared; human labels have not yet been collected.
- An official BLS API v1 connector for monthly U.S. CPI, unemployment, and nonfarm payroll series, plus an automated workflow that integrates these with RSS-derived signals by geography-month.
- Integration of precomputed text-signal records with numeric country-period observations, so provenance-safe RSS extracts can be joined without retaining full article text.
- GraphML provenance graph linking geography, sources, indicators, numeric observations, official documents, and non-zero text-signal categories; the latest graph has 3,271 nodes and 9,585 edges.
- Country-period integration of numeric indicators and text-derived signals, including document counts and explicit source-coverage indicators.
- Naive and moving-average forecasting baselines with MAE/RMSE evaluation helpers, plus an expanding-window rolling-origin comparison utility.
- Experimental Random Forest regression utilities with chronological holdout evaluation and expanding-window rolling-origin folds, reporting MAE/RMSE/R-squared and out-of-sample predictions.
- A real-data GDP-growth benchmark using lagged macro indicators and one-hot country encoding, comparing Random Forest, Extra Trees, and Gradient Boosting with naive/moving-average baselines. It includes four expanding-window folds and Random Forest permutation importance. Results are documented in `docs/real_data_ml_experiment.md`; performance remains exploratory.
- Unit and integration tests for ingestion, profiling, standardisation, text signals, forecasting, feature integration, and supervised modelling.
- A runnable synthetic integration demonstration at `examples/run_demo.py`.
- An optional Streamlit dashboard for exploring official WDI data, official RSS signals, risk-versus-resilience phrase matches, model metrics, and a separate synthetic demonstration mode.
- GitHub Actions workflow configured to run pytest on pushes and pull requests.

- SHA-256 integrity manifest generation and verification utilities, with tests for file digests, path safety, tamper detection, and JSON output.

## Verification status

- The initial CSV pipeline test suite passed in GitHub Actions.
- Whole-phrase NLP matching was added after CI exposed a substring collision: the word "disinflation" was also being counted as "inflation".
- The country-period integration and supervised modelling modules have dedicated tests.
- The latest expanded Python test suite passed in GitHub Actions with 98 tests in 3.90 seconds, including PostgreSQL schema-creation and upsert integration tests, multilingual normalization, RSS field aggregation, duplicate-source handling, polarity-preserving risk/resilience metrics, mixed-evidence handling, and neutral-phrase safeguards.
- The Streamlit dashboard now has separate official-data and synthetic-demonstration modes; official annual WDI and recent RSS feeds are shown separately because their periods do not overlap.
- Multilingual signal extraction tests cover five supported languages, regional language tags, and explicit rejection of unsupported languages.
- The official RSS workflow successfully retrieved 113 unique records from 12 feeds operated by the ECB, Federal Reserve, Reserve Bank of Australia, Bank of Canada, and Istat. Five duplicate URLs were removed. All 12 configured feeds succeeded. Thirteen documents contain matched phrases; eight have positive risk-direction scores and six have negative resilience-direction scores, with one mixed-evidence document counted in both groups. These are rule activations, not measured precision or recall. The initial expanded source run exposed a neutral-topic false positive for “consumer prices”; the generic phrase was removed and directional consumer-price phrases were added. The RSS connector now combines all distinct feed-provided description, summary, and content fields in memory, while storing only derived signals and provenance.
- The BLS workflow retrieved 103 monthly observations across three U.S. series (2024–2026) and produced 43 integrated geography-month rows with one numeric-text match in November 2026. The small overlap is documented as a proof of integration, not evidence for inference.
- The provenance graph workflow exported a GraphML graph with 3,271 nodes and 9,585 edges, including 113 document nodes and 3,115 numeric observations; the metadata confirms raw article text is not stored.
- The refreshed real-data GDP-growth benchmark ran successfully on 460 complete country-year rows (340 train, 120 test; 2020–2025 chronological holdout) and compared five methods. Extra Trees achieved MAE 2.528, RMSE 3.695, and R-squared 0.079 on the holdout; Gradient Boosting had the lowest mean fold MAE (1.737) across four expanding-window periods. The results are documented as exploratory, not validated.
- A refreshed World Bank WDI extract has been retrieved and committed: 3,115 non-null annual observations for 20 countries, six indicators, and the requested 2000–2025 window (99.84% of 3,120 possible cells). The coverage validator checked all 120 country-indicator pairs. Four series contain gaps: U.S. inflation in 2025, U.S. trade in 2025, Japan trade in 2025, and Luxembourg FDI in 2000–2001. Missing values remain explicit and are not imputed. The CSV, UTC provenance JSON, and coverage report are stored under `data/processed/`.
- Random Forest holdout and expanding-window utility tests use generated data to verify implementation behaviour only. They do not establish economic predictive performance.

## Planned

- Review indicator-level source notes, definitions, and applicable licensing or third-party restrictions before substantive analysis; extend metadata with source-specific publication and revision details.
- Extend baseline evaluation to additional forecast horizons, publication-delay-aware features, and uncertainty estimates; compare results only within compatible series.
- Expand monthly numeric coverage beyond the United States and extend the RSS history so that a meaningful multi-month text/numeric panel can be evaluated.
- Extend the provenance graph with expert-reviewed entities, topic hierarchies, and multilingual concept alignment; do not infer semantic or causal edges from keyword matches.
- Review and expand multilingual lexicons with domain experts; add evaluated entity resolution and topic extraction.
- Complete the manually reviewed 113-document annotation queue and run the implemented text-signal evaluation harness; the protocol and blind queue are available, but no real labels have been collected.
- Run the implemented expanding-window Random Forest utility on real WDI data; evaluate alternative horizons and publication-delay-aware data vintages before reporting multi-fold predictive performance.
- Extend the existing real-data dashboard with uncertainty analysis and model explainability, and improve monthly source coverage after validation.

Synthetic sample values and documents are fictional demonstration material.
They are not official statistics or real news and must not be used to support
substantive economic claims. The current NLP and ML components are prototypes,
not validated early-warning models.
