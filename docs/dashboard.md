# Interactive dashboard

The Streamlit application provides five analytical sections:

The Country Explorer lets users select a country and analysis period, review latest available values for all six WDI indicators, inspect one indicator's historical series, compare selected countries for a chosen year, and inspect country-specific coverage and source observations.

- **Overview** — international coverage, latest country values and data-pipeline summary.
- **Country Explorer** — country profiles with latest values for all six indicators, historical trends, peer comparisons, and country-specific coverage diagnostics.
- **Forecasting & Model Evaluation** — target and chronological split explanation, five-method GDP-growth holdout benchmark, expanding-window validation, year/country error diagnostics, Random Forest permutation importance, and a separate rolling-origin baseline explorer.
- **News & Signals** — rule-based signal counts, publication timeline, and matched/unmatched document coverage by official publisher and language. The lexicons support five languages, although the current 113-document snapshot is English-only.
- **Data & Knowledge Graph** — provenance graph composition and a direct GraphML link for Gephi Lite.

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

The committed WDI extract contains 3,115 observations for 20 countries and six annual indicators over the requested 2000–2025 window. 116/120 country-indicator series are complete; three series lack 2025 values (U.S. inflation, U.S. trade, and Japan trade), and Luxembourg FDI lacks 2000–2001. The dashboard reads the committed coverage report rather than assuming every series has identical availability. The additional BLS panel provides recent monthly U.S. CPI, unemployment, and payroll series.

The current text snapshot contains 113 unique records from 12 official RSS/Atom feeds operated by four central-bank institutions and Istat. Five duplicate source URLs were removed and all 12 feeds succeeded. Thirteen documents (11.5%) contain at least one matched phrase; eight have a positive risk-direction score (7.1%) and six have a negative resilience-direction score (5.3%). One document contains both directions and is counted in both groups. Category matches include inflation pressure, labour-market weakness, and economic slowdown. These are rule activations, not measured NLP precision or recall. The connector combines available feed titles, descriptions, summaries, and content fields in memory; raw text is not stored. The dashboard displays unmatched documents rather than hiding them.

## Forecasting & ML interpretation

The dashboard separates two experiments. The main GDP-growth benchmark compares five methods on a chronological 2020–2025 holdout: 340 training rows through 2019 and 120 test observations. Extra Trees has the lowest holdout MAE (2.528) and RMSE (3.695), but its R² is only 0.079. The expanding-window experiment uses four successive three-year test folds; Gradient Boosting has the lowest mean fold MAE (1.737). The best method changes across test periods, so the two evaluation summaries should not be collapsed into one score.

The page explains MAE, RMSE and R², displays the full benchmark table, separates temporal validation from holdout diagnostics, and labels the rolling-origin naive/moving-average results for other indicators as a distinct experiment. Year- and country-level error charts reuse the saved holdout predictions and are not independent validation.

Permutation importance is calculated for Random Forest on the holdout. It is descriptive, can be affected by correlated predictors, and does not establish causality. All results use revised historical data; publication delays and real-time data availability are not reconstructed. They are exploratory comparisons, not a real-time backtest or validated early-warning score.

## Graph interpretation

The international GraphML provenance graph contains 3,271 nodes and 9,585 edges, including 113 document nodes and 3,115 numeric observations. A separate U.S. monthly BLS graph contains 199 nodes and 469 edges. The dashboard displays both graphs independently; the BLS workflow cannot overwrite the international graph. It records explicit data-lineage relationships among sources, documents, geographies, indicators and observations. It is not a semantic or causal model. Raw article text is not stored in the graph.

## Synthetic demonstration

The bundled synthetic example uses fictional countries and illustrative values. It demonstrates the integration workflow only and must not be interpreted as real economic evidence.


The NLP & Signals page reports document coverage and matched signals, with source- and language-level coverage tables sourced from `official_economic_text_signals.metadata.json`. These are descriptive rule-activation diagnostics, not model accuracy metrics. A low match rate is not automatically a failure: conservative rules should avoid assigning risk based on neutral topic mentions.
