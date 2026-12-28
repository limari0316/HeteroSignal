# Interactive dashboard

The live Streamlit application is available at:

[Open HeteroSignal](https://heterosignal-isjva8onc8s2fbhmuurx5u.streamlit.app/)

The application provides eight analytical sections:

- **Overview** — international coverage, latest available country values, map, data-pipeline summary and limitations. The page reports the annual WDI panel and native-frequency national layer separately, including country, observation, series and frequency counts.
- **Country Explorer** — country profiles with latest values for all six WDI indicators, historical trends, peer comparisons and country-specific coverage diagnostics.
- **Official National Data** — canonical national observations at native monthly, quarterly and annual frequencies, with publisher, source URL, index base, unit and aggregation metadata; full series coverage and explicit missing-period labels; frequency-aware recency review; and a robust within-series large-change screening queue. These review tools do not impute, remove or alter observations; a Japan explorer for monthly CPI, seasonally adjusted monthly unemployment and quarterly real GDP; a separate U.S. BLS monthly explorer; a Belgium Statbel CPI explorer with explicit base-year selection and quarterly unemployment breakdowns by sex and age; and a transparent numeric/publication full-outer-join diagnostic. Statbel extracts remain outside the canonical national table until reconciled.

Italy's Official National Data view also includes an Istat SDMX validation panel and a Brazil BCB SGS OData access-validation panel. These separate metadata/access checks from numeric observations; unsuccessful or blocked probes are shown as validation gaps, not ingested series.
- **National Data Comparison** — side-by-side national-source and WDI comparisons, with distinct CPI/HICP concepts and explicit frequency/definition notes.
- **Forecasting & Model Evaluation** — target and chronological split explanation, five-method GDP-growth holdout benchmark, expanding-window validation, year/country error diagnostics, Random Forest permutation importance and a separate rolling-origin baseline explorer.
- **News & Signals** — searchable and filterable official-publication register, directional phrase-match diagnostics, an independent risk-direction review queue, publication activity, publisher/language coverage and feed errors. The current snapshot includes English, German, French, Spanish and Swedish publications; Italian-language records are not yet represented. Filtered results and the complete collected snapshot can be exported as CSV.
- **Data & Knowledge Graph** — international and separate U.S. monthly provenance graph composition, relationship explanations, metadata and direct GraphML links for Gephi Lite.
- **Data Catalogue & Coverage** — inventory of processed assets, country/series coverage, reconciliation diagnostics and downloadable dataset previews. It also exposes the separate national source-discovery registry, documented API/RSS/download endpoints and experimental API-catalogue probes. The dashboard calculates distinct organization IDs from the current registry file and flags any mismatch with its metadata; organization records, documented endpoints, configured feeds and successful retrievals are counted separately. A dedicated official-source pilot explorer displays annual INSEE, CBS and STATEC extracts plus Belgium NBB GDP at native annual/quarterly frequency, with provider metadata, methodology notes, filters, charts and CSV exports. Pilot data remain separate from canonical panels.

## Run locally

From the repository root:

```bash
python -m pip install -r requirements.txt
# Optional: install development tools for tests and linting
python -m pip install -e ".[dev]"
streamlit run app.py
```

## Deployment

The dashboard is deployed on Streamlit Community Cloud. The public app URL is linked above. To reproduce or redeploy it, select repository `limari0316/HeteroSignal`, branch `main`, and main file `app.py`; install dependencies from the repository's dashboard requirements.

## Official-data interpretation

The committed WDI extract contains 3,115 observations for 20 countries and six annual indicators over 2000–2025. A separate native-frequency national layer contains 22,288 observations across 91 series for all 20 countries. 116/120 WDI country-indicator series are complete; three series lack 2025 values (U.S. inflation, U.S. trade and Japan trade), and Luxembourg FDI lacks 2000–2001. The dashboard reads the committed coverage report rather than assuming every series has identical availability. The additional BLS panel provides 103 recent monthly U.S. CPI, unemployment and payroll observations. A separate full-outer-join dataset contains 66 country-month rows across 12 geographies: only five rows have both numeric BLS observations and publication records, while 30 are numeric-only and 31 publication-only. The dashboard exposes the BLS series and joined rows separately and warns that this limited overlap is not evidence of predictive association.

The latest retrieval snapshot (2026-12-28 07:16 UTC) contains 494 unique records; all 24 configured official feeds returned records and the run reported no source errors. Twenty-seven documents (5.47%) contain at least one directional rule-based match: 22 have risk-direction evidence, 12 have resilience-direction evidence and 7 contain mixed evidence (the categories overlap). Macro-topic coverage is separate and appears in 247 documents. The snapshot includes English, German, French, Spanish and Swedish publications; Italian-language records are not yet represented. These counts describe this retrieval snapshot only and are not NLP precision, recall or country-risk estimates. The application exposes filters for geography, publisher, language, evidence direction, signal category and title search; it also displays unmatched records and feed errors. Both the filtered publication register and the complete collected snapshot can be downloaded as CSV. A separate review queue makes all risk-direction matches visible regardless of active filters. The collector stores publication metadata and matched-term evidence, not full article text.

## Forecasting & ML interpretation

The dashboard separates two experiments. The main GDP-growth benchmark compares five methods on a chronological 2020–2025 holdout: 340 training rows through 2019 and 120 test observations. Extra Trees has the lowest holdout MAE (2.528) and RMSE (3.695), but its R² is only 0.079. The expanding-window experiment uses four successive three-year test folds; Gradient Boosting has the lowest mean fold MAE (1.737). The best method changes across test periods, so the two evaluation summaries should not be collapsed into one score.

The page explains MAE, RMSE and R², displays the full benchmark table, separates temporal validation from holdout diagnostics, and labels the rolling-origin naive/moving-average results for other indicators as a distinct experiment. Year- and country-level error charts reuse the saved holdout predictions and are not independent test sets.

Permutation importance is calculated for Random Forest on the holdout. It is descriptive, can be affected by correlated predictors and does not establish causality. All results use revised historical data; publication delays and real-time data availability are not reconstructed. They are exploratory comparisons, not a real-time backtest or validated early-warning score.

## Graph interpretation

The latest international GraphML provenance graph metadata snapshot (2026-12-28 07:17 UTC) contains 26,044 nodes and 77,230 directed relationships: 25,403 numeric observations (3,115 annual WDI plus 22,288 national-source observations), 494 document records, 21 geography nodes (20 countries plus the euro-area region), 74 indicator nodes, 49 source nodes and three signal-category nodes. Relationships record geography-to-observation/document links, observation-to-indicator/source links, document-to-publisher links and 33 document-to-signal matches. The graph represents data lineage and rule-match provenance, not causal or semantic relationships.

A separate U.S. monthly BLS graph contains 608 nodes and 1,241 relationships in its current metadata snapshot. It remains a distinct experiment and does not replace the international graph. Both graphs store metadata and derived signal matches, not raw article text. Dashboard counts are read from the corresponding graph metadata files and may change after a graph rebuild.

## Synthetic demonstration

The bundled synthetic example uses fictional countries and illustrative values. It demonstrates the integration workflow only and must not be interpreted as real economic evidence.


## Official-source pilot explorer

The Data Catalogue & Coverage page includes four committed provider-specific pilot extracts:

- **France (INSEE BDM):** annual HICP, inflation, real GDP growth and unemployment aggregates derived from monthly/quarterly source series.
- **Netherlands (CBS):** annual unemployment, HICP/CPI index and derived HICP inflation series.
- **Luxembourg (STATEC):** annual HICP index, HICP inflation, unemployment and real GDP growth.
- **Belgium (NBB.Stat):** GDP levels at quarterly and annual frequency, retaining the distinction between chain-linked real GDP and nominal GDP at current prices.

The annual explorer standardises only the display schema (country, year, indicator, value, unit, source observations and aggregation note). It does not claim that provider definitions are harmonised. Belgium's NBB data remain in a separate native-frequency explorer. Each provider's metadata and limitations are available in the dashboard. These pilots are not merged into the canonical WDI panel or national official observations table until indicator definitions, units, index bases, frequency and aggregation have been reconciled.
