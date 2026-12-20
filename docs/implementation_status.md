# Implementation status

This page distinguishes committed code from planned research work.

## Implemented in the repository

- CSV ingestion with basic file checks.
- Required-column and non-empty input validation helpers.
- Descriptive data-quality profiling for missing values and duplicate rows.
- Standardisation of economic observation tables (column names, text dimensions, dates, numeric values).
- An initial CSV pipeline connecting ingestion, profiling, and standardisation.
- A small synthetic economic-indicator CSV for demonstrations.
- Initial PostgreSQL-compatible relational schema and example analytical SQL.
- An interpretable, rule-based text signal prototype with a documented keyword lexicon and synthetic text sample.
- Unit and integration test files for ingestion, profiling, standardisation, text signals, and forecasting baselines.
- GitHub Actions workflow configured to run pytest on pushes and pull requests.

## Verification status

The initial data-pipeline test suite passed in GitHub Actions. A later text-analytics test exposed an incorrect expected value in the test itself; that expectation was corrected. The expanded suite, including forecasting tests, is awaiting the latest GitHub Actions result. No model performance claims are made.

## Planned

- Select real, openly licensed economic data sources and record provenance.
- Add source-specific validation and robust date/frequency handling.
- Implement database loading and integration tests against PostgreSQL.
- Add licensed text ingestion, entity/topic extraction, and evaluate the current rule-based signal baseline.
- Add rolling-origin evaluation and compare forecasting baselines on licensed real-world data.
- Add model evaluation, uncertainty analysis, and visual reporting.

Synthetic sample values are not official statistics and must not be used to support economic claims.
