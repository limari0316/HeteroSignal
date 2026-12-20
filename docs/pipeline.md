# Initial CSV pipeline

The first HeteroSignal pipeline connects three explicit stages:

1. **Ingestion** — `load_csv` reads a CSV file without changing source values.
2. **Profiling** — `build_quality_report` records row/column counts, missing values, and duplicate rows on the raw input.
3. **Standardisation** — `standardise_observations` normalises column names and text dimensions, parses dates, and converts numeric values.

The orchestration function is `run_csv_pipeline` in `src/heterosignal/pipeline.py`.

## Important design choices

- The raw quality report is calculated before transformation.
- Transformations operate on a copy and do not mutate the caller's DataFrame.
- Invalid dates and numeric values raise errors rather than being silently coerced.
- Missing values are reported by profiling; the standardisation step rejects missing required dimensions and numeric values.
- Duplicate rows are reported but not automatically removed.

## Run locally

From the repository root:

```bash
python -m pip install -e ".[dev]"
python -c "from heterosignal.pipeline import run_csv_pipeline; print(run_csv_pipeline('data/sample/economic_indicators.csv')[1])"
python -m pytest
```

The sample CSV contains synthetic illustrative data only.
