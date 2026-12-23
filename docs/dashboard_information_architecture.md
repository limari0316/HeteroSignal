# Dashboard information architecture

## Design objective

The HeteroSignal dashboard should behave like a research and intelligence workspace, not a collection of unrelated charts. Navigation follows the user's analytical journey:

1. Understand the global dataset and current evidence.
2. Select a country and inspect its economic history.
3. Examine forecasting experiments and model reliability.
4. Review the text-derived signals and their source evidence.
5. Inspect data provenance and the knowledge graph.

The interface must distinguish observed data, derived indicators, experimental model outputs, and planned capabilities.

## Primary navigation

| Section | User question | Current implementation |
|---|---|---|
| Overview | What does the project currently contain, and what can the data support? | Implemented: dataset metrics, latest-available country map, latest-value table, pipeline summary. |
| Country Explorer | What does the selected country's economic history look like, and how does it compare with other countries? | Implemented: country/indicator/time filters, time series, observations table, country comparison, coverage diagnostics. |
| Forecasting & Model Evaluation | How do the forecasting baselines and ML experiments perform? | Implemented: holdout benchmark, error diagnostics, expanding-window validation, feature importance, rolling-origin baseline results. |
| News & Signals | What do official publications contain, and which phrases triggered the prototype rules? | Implemented: source/language coverage, directional phrase matches, weekly activity, document-level evidence. |
| Data & Knowledge Graph | Where does the information come from, and how is provenance represented? | Implemented: graph metadata, node/edge composition, GraphML links, separate U.S. monthly graph. |

## Page-level design

### 1. Overview

Purpose: orient the user in under one minute.

Recommended order:
- A short statement of the research purpose and prototype status.
- Compact metrics for countries, observations, source documents, and graph size.
- Global map using the latest available observation for the selected indicator.
- Country ranking/table with the observation year visible.
- A concise data-coverage and limitations note.

Do not label the map as a live risk map. It visualizes the latest available value of a selected economic indicator; different countries may have different latest observation years.

### 2. Country Explorer

Purpose: make country-level investigation the central analytical workflow.

Recommended order:
- Country, indicator, and year-range selectors.
- Latest value, latest observation year, and number of observations.
- Historical time-series chart.
- Exact observation table with unit and source.
- Country comparison for a selected year.
- Coverage-quality diagnostics.

Future enhancement: add a country profile summary only when the project can calculate it from validated data. Do not invent a composite country-risk score.

### 3. Forecasting & Model Evaluation

Purpose: communicate what the models can and cannot predict.

Recommended order:
- State the target variable, prediction setup, and chronological holdout period.
- Compare ML models with naive and moving-average baselines.
- Show MAE, RMSE, and R-squared together.
- Show expanding-window temporal validation separately from the final holdout.
- Show error diagnostics by year and country.
- Show feature importance with a non-causality warning.
- Clearly label the results exploratory until stronger validation is completed.

Future enhancement: add prediction intervals and calibration only after implementing and testing suitable methods. Do not present future values as observed facts.

### 4. News & Signals

Purpose: let users inspect the source evidence behind each rule activation.

Recommended order:
- Explain that the current NLP component is a rule-based prototype, not a trained classifier.
- Show document counts and signal coverage by publisher and language.
- Show risk-direction and resilience-direction matches separately.
- Show activity over time.
- Provide a filterable evidence table with title, publisher, date, language, matched category, and source URL.
- Explain that no matched phrase does not mean no risk exists.

Future enhancement: add human-annotation results only after there are enough independently reviewed examples and positive labels to support meaningful evaluation.

### 5. Data & Knowledge Graph

Purpose: make data lineage and integration structure inspectable.

Recommended order:
- Show graph size and node/edge composition.
- Explain that current edges represent documented provenance or data relationships, not causality.
- Provide separate access to the international WDI graph and the U.S. monthly integration graph.
- Display source coverage and data lineage documentation.

Future enhancement: add graph filtering and interactive exploration only when the graph semantics and user tasks are well defined.

## Visual and interaction principles

- Use consistent names, units, date formats, and chart conventions.
- Prefer a small number of clearly titled charts over decorative panels.
- Put filters near the charts they control.
- Show observation dates and source attribution wherever a value is displayed.
- Distinguish missing data from zero.
- Use the same colour meaning consistently; do not rely on colour alone to communicate status.
- Keep the interface responsive and readable on mobile, but optimize analytical tables for desktop.
- Avoid simulated live feeds, fake update timestamps, unsupported risk labels, and decorative terminal animations.

## Implementation boundary

The current dashboard has five working sections. The navigation labels are being clarified without claiming that planned features already exist. A separate composite risk index, real-time monitoring, validated NLP classification, causal graph interpretation, and production-grade early-warning alerts are not currently established capabilities.

## Implementation review and next priorities

The five-page navigation and the first dashboard redesign pass are implemented. The Overview, Country Explorer, Forecasting & Model Evaluation, News & Signals, and Data & Knowledge Graph sections now follow the analytical journey described above. The dashboard guide and README link to the deployed Streamlit application.

The next development work should focus on evidence quality rather than adding decorative interface features:

1. Reconcile additional official-source pilots with the WDI definitions before merging them into the canonical panel.
2. Broaden country and language coverage in the publication collector, with explicit feed-health reporting.
3. Improve the NLP evaluation set with independently reviewed examples and positive labels before reporting classifier metrics.
4. Strengthen forecasting validation and uncertainty analysis; keep the modest current holdout performance visible.
5. Add graph queries or interactive exploration only when they answer a defined analytical question.
6. Re-test after material data or application changes and update the documentation from the actual committed artifacts.
