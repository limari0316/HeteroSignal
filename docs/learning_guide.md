# Learning guide: understanding HeteroSignal

This guide is for a developer who is new to Python projects and wants to be
able to explain the repository rather than merely present its files. Follow
the stages in order; each stage introduces one concept used by the project.

## Stage 1 — Understand the data before the code

Read:

- [Project motivation](../README.md#project-motivation)
- [Data dictionary](data_dictionary.md)
- [Architecture overview](architecture.md)

Be able to explain:

- Why annual World Bank observations and monthly BLS observations are
  different data grains.
- Why every record needs a geography, date, source, and unit.
- Why missing values should not automatically become zero.
- Why a source URL and retrieval timestamp matter for reproducibility.

## Stage 2 — Learn the small Python pipeline

Read these modules in order:

1. `src/heterosignal/quality.py` — descriptive missing-value and duplicate
   checks.
2. `src/heterosignal/transform.py` — column and value standardisation.
3. `src/heterosignal/ingestion.py` — basic CSV loading.
4. `src/heterosignal/pipeline.py` — connecting the earlier steps.

Then read the corresponding tests under `tests/`. Focus on the input,
output, and error conditions for each function.

## Stage 3 — Follow one real data source

Read:

- `src/heterosignal/world_bank.py`
- `scripts/validate_world_bank_extract.py`
- [World Bank data documentation](world_bank_data.md)
- [CLI instructions](cli.md)

Trace one indicator from API response to the processed CSV and provenance
sidecar. Understand pagination, ISO3 country codes, indicator codes, missing
years, and why API tests use mocked responses.

## Stage 4 — Understand text signals

Read:

- `src/heterosignal/text_signals.py`
- `src/heterosignal/multilingual_signals.py`
- `src/heterosignal/rss_ingestion.py`
- `src/heterosignal/text_evaluation.py`
- [Text analytics](text_analytics.md)
- [Annotation protocol](text_signal_annotation_protocol.md)

Be clear about the distinction between a phrase-based rule and a trained NLP
model. A signal score is not a probability. The current live corpus is small,
and the low non-zero match rate is a known limitation.

## Stage 5 — Learn SQL and provenance

Read:

- `sql/schema.sql`
- `sql/queries.sql`
- `src/heterosignal/database.py`
- `src/heterosignal/knowledge_graph.py`
- [PostgreSQL documentation](database.md)
- [Knowledge graph documentation](knowledge_graph.md)

Explain primary keys, foreign keys, unique constraints, JSONB, and idempotent
upserts. Understand that the GraphML export describes explicit provenance
relationships, not causality.

## Stage 6 — Understand forecasting and machine learning

Read:

- `src/heterosignal/forecasting.py`
- `src/heterosignal/modeling.py`
- `scripts/run_world_bank_ml_experiment.py`
- [Forecasting methodology](forecasting.md)
- [Real-data ML experiment](real_data_ml_experiment.md)

Be able to explain MAE, RMSE, and R-squared, why a chronological split is
needed, and why a negative R-squared is a weak result. The reusable
expanding-window utility is tested on generated data; it does not yet provide
multi-fold real-data evidence.

## Stage 7 — Run and inspect the project

From the repository root:

```bash
python -m pip install -e ".[dev]"
python examples/run_demo.py
python -m pytest
```

For the dashboard:

```bash
python -m pip install -e ".[dashboard]"
streamlit run app.py
```

Use the synthetic mode first to understand integration mechanics. Then inspect
the official-data mode and its source coverage and model caveats.

## Questions to practise answering

1. What makes the data heterogeneous in this project?
2. How are country and time keys chosen, and what happens when they do not
   match?
3. How is provenance retained from source to processed feature?
4. Why is the current text baseline interpretable but limited?
5. What does the provenance graph represent, and what does it not represent?
6. How does the model avoid using same-year macro indicators as features?
7. Why is the Random Forest still exploratory despite beating two baselines
   on one holdout?
8. What evidence would be needed before calling this a validated
   early-warning model?

The strongest project presentation is an accurate explanation of design
choices, tested behaviour, and limitations—not a claim that every research
question has already been solved.
