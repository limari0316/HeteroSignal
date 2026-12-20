# Data Directory

This directory separates data documentation from local datasets.

## Directory policy

- `raw/`: original source files, kept unchanged.
- `processed/`: transformed data produced by documented pipeline steps.
- Do not commit large datasets, personal data, restricted data, or files whose licence has not been checked.
- Keep source URLs, retrieval dates, licence details, and transformation notes in project documentation.

Small synthetic examples may be committed when clearly labelled as synthetic and not presented as real economic observations.

The initial SQL model is documented in [the data dictionary](../docs/data_dictionary.md) and implemented in [the schema](../sql/schema.sql).


## Included sample files

| File | Description | Provenance |
|---|---|---|
| `sample/economic_indicators.csv` | Small long-form indicator table | Synthetic fictional countries and values |
| `sample/economic_news_sample.csv` | Short text documents for NLP unit examples | Synthetic text; not real news |
| `sample/economic_news_aligned_sample.csv` | Country-tagged monthly text records for integration demo | Synthetic fictional countries and text |

These files exist to exercise transformations, feature integration, tests, and
the optional dashboard. They are not official statistics or real publications.
Do not cite them as evidence about economic conditions.

## Downloaded data

The World Bank API connector returns data in memory and does not automatically
save raw downloads. Before saving a real dataset, record:
- source and dataset/indicator identifiers;
- API request parameters and retrieval timestamp;
- source metadata, units, frequency, and date coverage;
- applicable licence and any indicator-level third-party restrictions;
- transformations applied after retrieval.

Do not commit data whose reuse terms are unclear or which contains restricted
or personal information.
