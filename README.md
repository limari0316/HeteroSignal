# HeteroSignal

**An Intelligent System for Heterogeneous Economic Data Integration and Early Warning**

HeteroSignal is an educational portfolio project exploring how heterogeneous economic information can be transformed into structured, interpretable signals for monitoring and early-warning analysis.

## Project motivation

Economic information is distributed across numerical indicators, statistical tables, reports, and news. Integrating these sources requires a reproducible workflow that preserves provenance, handles differences in structure, and connects text-derived information with quantitative data.

## Planned workflow

1. **Data ingestion** — collect and document openly available economic datasets and text sources.
2. **Data quality and integration** — validate, clean, standardise, and reconcile heterogeneous records.
3. **Structured storage** — organise processed data in a relational database and query it with SQL.
4. **Text analytics** — explore NLP methods for identifying entities, topics, and potentially relevant economic signals.
5. **Feature engineering** — combine quantitative indicators with text-derived features.
6. **Predictive analysis** — establish transparent baselines before testing suitable machine-learning and forecasting approaches.
7. **Evaluation and interpretation** — assess data quality and model performance, document limitations, and communicate results.

Planned components will be described as completed only after they have been implemented and tested.

## Technical direction

- Python for data processing and modelling
- SQL for structured storage and analytical queries
- pandas and scikit-learn for data preparation and baseline modelling
- NLP libraries selected according to the final text-data task
- Reproducible experiments, automated tests, and documentation

## Initial repository structure

```text
HeteroSignal/
├── data/                 # sample data and local data instructions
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

**Stage: initial data pipeline implemented.** The repository now includes CSV ingestion, data-quality profiling, observation standardisation, an orchestration function, starter SQL, and automated test files. See [implementation status](docs/implementation_status.md). CI is configured, but a successful run still needs to be confirmed in GitHub Actions.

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
