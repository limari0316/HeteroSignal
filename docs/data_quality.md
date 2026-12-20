# Data quality assessment

HeteroSignal profiles incoming tabular datasets before they are transformed or joined.

## Current diagnostics

The `build_quality_report` function in `src/heterosignal/quality.py` reports:

- number of rows and columns;
- column names;
- missing-value counts per column and in total;
- exact duplicate-row count.

The function is intentionally non-destructive. It does not impute missing values, remove duplicates, or change source records. Those decisions must be justified by the data source and documented in a later transformation step.

## Demonstration data

`data/sample/economic_indicators.csv` contains fictional countries and illustrative values. It is synthetic test data, not official economic statistics, and must not be used for substantive economic conclusions.

## Reproducibility

Run the test suite from the repository root:

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

Future extensions will include date parsing checks, range checks for selected indicators, and source-specific validation rules.
