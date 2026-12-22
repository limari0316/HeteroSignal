# Interactive dashboard

The Streamlit application provides five analytical sections:

- **Overview** — international coverage, latest country values and data pipeline summary.
- **Economic Data** — country and indicator time series, cross-country comparisons and coverage diagnostics.
- **Forecasting & ML** — rolling-origin baseline errors and the exploratory GDP-growth model benchmark.
- **NLP & Signals** — multilingual rule-based signal counts and publication timeline.
- **Knowledge Graph** — provenance graph composition and a direct GraphML link for Gephi Lite.

## Run locally

From the repository root:

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

## Deploy on Streamlit Community Cloud

1. Sign in to Streamlit Community Cloud with the GitHub account that can access this repository.
2. Choose **Create app** and select repository `limari0316/HeteroSignal`.
3. Set branch to `main` and main file path to `app.py`.
4. Deploy. Streamlit Cloud installs dependencies from the root `requirements.txt`.
5. After the build succeeds, copy the public app URL for the project portfolio.

The dashboard is prepared for deployment, but it is not considered publicly deployed until Streamlit Cloud completes the build and provides its app URL.

## Official-data interpretation

The committed WDI extract contains 3,115 observations for 20 countries and six annual indicators over the requested 2000–2025 window. 116/120 country-indicator series are complete; three series lack 2025 values (U.S. inflation, U.S. trade, and Japan trade), and Luxembourg FDI lacks 2000–2001. The dashboard reads the committed coverage report rather than assuming every series has identical availability. The additional BLS
panel provides recent monthly U.S. CPI, unemployment, and payroll series. It
currently overlaps with Federal Reserve RSS signals in one month only. The
dashboard preserves unmatched periods; one matched month is not enough to infer
a relationship or train a model.

The dashboard also shows holdout error diagnostics by year and country, calculated from the same saved predictions. These views help identify where errors are concentrated but do not add independent validation.\n\nThe GDP-growth Random Forest is an exploratory benchmark. It has lower MAE
and RMSE than the naive and moving-average baselines on one chronological
holdout, but its R-squared remains negative (-0.081 on the 2020–2025 holdout). It is not a validated early-warning
score or a production forecast.

## NLP interpretation

Text categories are generated using transparent multilingual keyword rules.
They are not sentiment probabilities or outputs from a trained language model.
A low number of matched documents may reflect limited lexicon coverage.

## Graph interpretation

The GraphML provenance graph records explicit data-lineage relationships
among sources, documents, geographies, indicators and observations. It is not
a semantic or causal model. Raw article text is not stored in the graph.

## Synthetic demonstration

The bundled synthetic example uses fictional countries and illustrative
values. It demonstrates the integration workflow only and must not be
interpreted as real economic evidence.


The Forecasting & ML section compares Extra Trees and Gradient Boosting with simple baselines, summarizes expanding-window temporal folds, and visualizes Random Forest permutation importance. Importance is descriptive, not causal; temporal folds do not reconstruct historical data vintages.
