# Interactive dashboard

The Streamlit application provides five analytical sections:

The Country Explorer lets users select a country and analysis period, review latest available values for all six WDI indicators, inspect one indicator's historical series, compare selected countries for a chosen year, and inspect country-specific coverage and source observations.

- **Overview** — international coverage, latest country values and data-pipeline summary.
- **Country Explorer** — country profiles with latest values for all six indicators, historical trends, peer comparisons, and country-specific coverage diagnostics.
- **Forecasting & Model Evaluation** — target and chronological split explanation, five-method GDP-growth holdout benchmark, expanding-window validation, year/country error diagnostics, Random Forest permutation importance, and a separate rolling-origin baseline explorer.
- **News & Signals** — searchable and filterable official-publication register, directional phrase-match diagnostics, publication activity, publisher/language coverage, and feed errors. The current snapshot is English-only.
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

The latest committed text snapshot contains 284 records from 15 successful official feeds out of 19 configured feeds. Four Istat feeds timed out in that run. Four documents (1.4%) contain at least one rule match; all four are risk-direction matches and none are resilience-direction matches. The matches fall under inflation pressure and labour weakness; no economic-slowdown phrase matches were recorded. All 284 records are English-language, so the configured multilingual lexicons have not yet produced a multilingual dataset. These counts describe the current snapshot only and are not NLP precision, recall, or country-risk estimates. The application exposes filters for geography, publisher, language, evidence direction, signal category, and title search; it also displays unmatched records and feed errors. The collector stores publication metadata and matched-term evidence, not full article text.

## Forecasting & ML interpretation

The dashboard separates two experiments. The main GDP-growth benchmark compares five methods on a chronological 2020–2025 holdout: 340 training rows through 2019 and 120 test observations. Extra Trees has the lowest holdout MAE (2.528) and RMSE (3.695), but its R² is only 0.079. The expanding-window experiment uses four successive three-year test folds; Gradient Boosting has the lowest mean fold MAE (1.737). The best method changes across test periods, so the two evaluation summaries should not be collapsed into one score.

The page explains MAE, RMSE and R², displays the full benchmark table, separates temporal validation from holdout diagnostics, and labels the rolling-origin naive/moving-average results for other indicators as a distinct experiment. Year- and country-level error charts reuse the saved holdout predictions and are not independent validation.

Permutation importance is calculated for Random Forest on the holdout. It is descriptive, can be affected by correlated predictors, and does not establish causality. All results use revised historical data; publication delays and real-time data availability are not reconstructed. They are exploratory comparisons, not a real-time backtest or validated early-warning score.

## Graph interpretation

The latest international GraphML provenance graph metadata snapshot contains 3,444 nodes and 9,917 directed relationships: 3,115 numeric observations, 284 document records, 21 geography nodes (20 countries plus the euro-area region), six indicator nodes, 16 source nodes and two signal-category nodes. Relationships record geography-to-observation/document links, observation-to-indicator/source links, document-to-publisher links and four document-to-signal matches. The graph represents data lineage and rule-match provenance, not causal or semantic relationships.

A separate U.S. monthly BLS graph contains 240 nodes and 549 relationships in its current metadata snapshot. It remains a distinct experiment and does not replace the international graph. Both graphs store metadata and derived signal matches, not raw article text. Dashboard counts are read from the corresponding graph metadata files and may change after a graph rebuild.

## Synthetic demonstration

The bundled synthetic example uses fictional countries and illustrative values. It demonstrates the integration workflow only and must not be interpreted as real economic evidence.


The NLP & Signals page reports document coverage and matched signals, with source- and language-level coverage tables sourced from `official_economic_text_signals.metadata.json`. These are descriptive rule-activation diagnostics, not model accuracy metrics. A low match rate is not automatically a failure: conservative rules should avoid assigning risk based on neutral topic mentions.
