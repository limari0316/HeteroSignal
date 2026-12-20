# Interactive dashboard

The optional Streamlit application has two modes:

- **Official data** (default): explores the committed World Bank WDI panel,
  recent official central-bank RSS signal records (including the count of documents with non-zero rule-based signals), coverage diagnostics,
  rolling-origin baseline results, and the GDP-growth ML benchmark.
- **Synthetic demonstration**: explores the small fictional country dataset
  used for the initial integration example.

## Run locally

Install the dashboard extra and start the application from the repository root:

```bash
python -m pip install -e ".[dashboard]"
streamlit run app.py
```

## Official-data interpretation

The WDI observations cover 2000–2023 at annual frequency. The additional BLS
panel provides recent monthly U.S. CPI, unemployment, and payroll series. It
currently overlaps with Federal Reserve RSS signals in one month only. The
dashboard displays this small matched sample and preserves all unmatched
periods; one month is not enough to infer a relationship or train a model.

The GDP-growth Random Forest is an exploratory benchmark. It has lower MAE
and RMSE than the naive and moving-average baselines on one chronological
holdout, but its R-squared is negative. It is not a validated early-warning
score or a production forecast.

## Synthetic mode

The synthetic demonstration uses fictional countries and illustrative values.
It is intended to show the mechanics of country-period integration only and
must not be interpreted as real economic evidence.

The official-data view also displays a summary of the GraphML provenance
graph (node and edge counts by type). The graph links data lineage and
explicit source relationships; it is not a semantic or causal model.

