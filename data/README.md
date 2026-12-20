# Data Directory

This directory separates data documentation from local datasets.

## Directory policy

- `raw/`: original source files, kept unchanged.
- `processed/`: transformed data produced by documented pipeline steps.
- Do not commit large datasets, personal data, restricted data, or files whose licence has not been checked.
- Keep source URLs, retrieval dates, licence details, and transformation notes in project documentation.

Small synthetic examples may be committed when clearly labelled as synthetic and not presented as real economic observations.

The initial SQL model is documented in [the data dictionary](../docs/data_dictionary.md) and implemented in [the schema](../sql/schema.sql).
