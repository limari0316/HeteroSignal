# Portfolio and technical walkthrough

## Research focus

The project demonstrates work with heterogeneous data structures and source
lineage: annual and monthly numerical data, official text feeds, multilingual
phrase lexicons, relational persistence, and graph-based provenance. It
treats integration quality and source traceability as prerequisites for
responsible modelling.

## One-minute project summary

HeteroSignal is a data-engineering and applied-machine-learning portfolio
project. It explores how structured macroeconomic indicators and official
economic communications can be collected, validated, linked by geography and
time, and presented with source provenance. The repository includes Python
connectors, a rule-based multilingual text baseline, SQL persistence, a
GraphML provenance graph, forecasting benchmarks, an experimental supervised
model, automated tests, and an interactive dashboard.

The system is an integrated prototype, not a production early-warning service.
Its current data overlap and predictive results are deliberately reported with
their limitations.

## Technical evidence

| Area | Evidence in this repository | What it demonstrates |
|---|---|---|
| Python and data processing | Reusable modules, typed function interfaces, pandas transformations, CLI scripts | Modular data ingestion and processing |
| Data engineering | World Bank, BLS, RSS connectors; validation and provenance sidecars | Working with heterogeneous APIs and source-specific schemas |
| NLP | Auditable phrase-based signals in five language lexicons | Transparent feature extraction and multilingual design, not trained language modelling |
| SQL and databases | PostgreSQL schema, idempotent WDI and text-signal loaders, analytical SQL | Relational modelling, keys, constraints, upserts, and queryable provenance |
| Knowledge representation | GraphML provenance graph | Explicit relationships among sources, observations, documents, and derived signals |
| Machine learning | Naive and moving-average forecasts; chronological comparison of Random Forest, Extra Trees, and Gradient Boosting against naive and moving-average baselines, plus four expanding-window folds and permutation importance | Baseline comparison and time-aware evaluation |
| Software quality | Pytest, PostgreSQL service tests, GitHub Actions, SHA-256 manifests | Regression checks and reproducibility practices |
| Communication | Streamlit dashboard and methodology documentation | Communicating data, model metrics, and caveats |

## Suggested walkthrough

1. Start with the README and explain the problem of combining heterogeneous
   sources without losing source lineage.
2. Show the World Bank connector and its paginated API handling, then the
   committed extract and coverage report.
3. Show RSS ingestion and explain why full article text is processed in memory
   but not redistributed in the committed output.
4. Explain the phrase-based signal baseline and its limitations: it is not a
   contextual or trained NLP model.
5. Demonstrate the country-period full-outer join and the difference between
   annual WDI and monthly BLS data.
6. Open the PostgreSQL schema and explain source, indicator, observation,
   document, and signal tables, including idempotent upserts.
7. Show the GraphML provenance graph and explain why its edges are lineage
   relationships rather than causal claims.
8. Compare all five methods on the 2020–2025 holdout: Extra Trees has the lowest MAE/RMSE (2.528/3.695) and modest R-squared (0.079). Explain that Gradient Boosting has the lowest mean fold MAE (1.737) across four expanding-window tests, but performance varies by period and the experiment is not a real-time backtest.
9. Finish with the dashboard and automated tests.

## Research limitations to discuss openly

- Current official text ingestion is a small rolling sample from four
  institutions, not a representative news corpus. In the latest 79-item
  extract, three documents received a non-zero phrase score, so coverage
  remains limited.
- The RSS lexicons cover five languages in code, but the currently configured
  live feeds are English-language sources.
- The monthly numeric/text overlap is too small for meaningful predictive
  analysis.
- The WDI ML experiment uses current-vintage historical values and four
  expanding-window folds and one chronological holdout; it is not a true
  real-time backtest because historical publication vintages are unavailable.
- Keyword scores require human annotation and evaluation before being treated
  as reliable economic signals. The repository includes an annotation
  protocol and evaluation harness, but no human-labelled corpus yet.
- Data definitions, revision histories, and publisher licensing conditions
  need source-by-source review before research or redistribution.

## How to describe the project accurately

Use terms such as *integrated prototype*, *data pipeline*, *provenance graph*,
*rule-based text baseline*, *forecast benchmark*, and *exploratory Random
Forest experiment*. Avoid claiming a production early-warning system, a
trained multilingual NLP model, causal inference, or validated forecasting
performance.
