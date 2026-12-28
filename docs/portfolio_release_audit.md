# Portfolio release audit

**Audit date:** 2026-12-28  
**Repository:** [limari0316/HeteroSignal](https://github.com/limari0316/HeteroSignal)  
**Application:** [HeteroSignal Streamlit dashboard](https://heterosignal-isjva8onc8s2fbhmuurx5u.streamlit.app/)

## Release scope

HeteroSignal is a research and portfolio prototype for integrating heterogeneous economic observations, official publications, forecasting experiments and data provenance. This audit records the scope and limitations of the current first-release snapshot; it does not describe the project as a production early-warning system.

## Dashboard coverage

| Section | Audited capability |
|---|---|
| Overview | Country-level macro context, coverage summaries and pipeline limitations |
| Country Explorer | WDI country profiles, annual histories, peer comparison and supplementary national observations |
| Official National Data | Native-frequency national series, publisher metadata, explicit gaps, recency review, large-change screening and source-specific explorers |
| National Data Comparison | Side-by-side national/WDI comparisons with compatibility and methodology warnings |
| Forecasting & Model Evaluation | Chronological holdout, five-method benchmark, expanding-window validation, error diagnostics and feature-importance review |
| News & Signals | Official-publication register, language/source coverage, rule-based phrase matches and feed diagnostics |
| Data & Knowledge Graph | International and U.S. provenance graphs, graph metadata and GraphML exports |
| Data Catalogue & Coverage | Processed-file inventory, previews, source registry, API discovery and pilot datasets |

All eight sections have dashboard smoke-test coverage.

## Data snapshot

| Asset | Current snapshot | Interpretation |
|---|---:|---|
| World Bank WDI panel | 3,115 observations; 20 countries; 6 indicators; 2000–2025 | 116 of 120 country-indicator series are complete |
| Supplementary national layer | 22,288 observations; 91 series; 20 countries | 87 of 91 series are complete within their observed date ranges; 174 missing periods are disclosed, not imputed |
| Official publications | 494 unique records; all 24 configured feeds returned records; zero source errors in the 2026-12-28 retrieval snapshot | Five languages are represented; 27 documents (5.47%) have directional matches: 22 risk, 12 resilience and 7 mixed (overlapping categories); 247 documents have macro-topic coverage |
| International provenance graph | 26,044 nodes; 77,230 directed relationships | 25,403 numeric observation nodes and 494 document nodes; 33 document-to-signal relationships; edges document provenance, not causality |
| Separate U.S. monthly graph | 608 nodes; 1,241 relationships | Kept distinct from the international graph |
| GDP-growth benchmark | Five methods; 120 test observations per method | Extra Trees has the lowest aggregate holdout MAE (2.528) and RMSE (3.695), but R² is 0.079 |
| Expanding-window validation | Four chronological folds | Gradient Boosting has the lowest mean fold MAE (1.737); the best method varies across periods |

Coverage is not uniform across countries or indicators. A country appearing in the panel does not imply comprehensive coverage of its national statistics.

## Data-quality controls

1. **Schema and key validation.** National observations preserve country, indicator, date, value, unit, source, frequency, index base, source URL and aggregation. Duplicate country/indicator/date keys and mixed frequencies are rejected by the builder.
2. **Native-frequency coverage.** Monthly, quarterly and annual periods are audited separately. Exact missing labels are exposed; no interpolation or imputation is performed.
3. **Recency review.** Monthly, quarterly and annual screening windows are 100, 200 and 800 days respectively. These are review thresholds, not publisher-specific release deadlines.
4. **Large-change review.** A median-absolute-deviation screen compares only consecutive native-frequency observations within each series. The current snapshot produces 191 review candidates across 28 series and 14 countries (129 non-zero-MAD candidates and 62 zero-MAD candidates). These are not confirmed errors and are not removed from the data.
5. **Methodological comparability.** Comparison groups distinguish harmonised series from qualified or cautionary matches. Similar labels alone do not establish equivalence.
6. **Integrity verification.** CI builds and verifies a SHA-256 manifest for processed assets.

## Source and model limitations

- The source registry contains discovery candidates that are not all verified or active. Configured feeds, documented endpoints, validated sources and successful retrievals are counted separately.
- Istat discovery data are metadata-only until numeric observations are validated. The BCB SGS OData probe returned HTTP 403 from the GitHub Actions runner; this is recorded as an access limitation, not as proof that the service is globally unavailable. No unvalidated BCB observations are ingested.
- The publication phrase matcher is rule-based. The 2026-12-28 retrieval snapshot contains 27 documents with directional matches (22 risk, 12 resilience and 7 mixed; categories overlap). Macro-topic coverage is separate (247 documents). These counts do not establish classifier accuracy, risk prevalence or predictive power. The international provenance graph was rebuilt on 2026-12-28 07:17 UTC to reflect all 494 publication records in the current retrieval snapshot; its 33 document-to-signal edges record rule matches, not validated events or risk estimates.
- Forecasting uses revised historical data. The national snapshot timestamp records assembly time, not each publisher's release or retrieval time. Historical source vintages and revision deltas are not systematically preserved; results are not a real-time backtest.
- Provenance graph relationships record source and classification lineage. They do not establish causal relationships.
- The forecasting experiments are exploratory comparisons, not validated forecasts, universal risk scores or crisis alerts.

## Automated validation

The latest PR validation completed successfully:

- Python compilation passed.
- **285 tests passed.**
- SHA-256 manifest build and verification passed for **75 processed-data files**, with zero integrity issues.

The GitHub Actions workflow runs the test suite and integrity checks on pull requests and pushes to the main branch.

## Priorities beyond this release

The current first-release scope is sufficient for a portfolio demonstration. Further work should focus on methodological depth rather than adding source counts for their own sake:

1. Preserve source-specific retrieval timestamps and historical data vintages before attempting real-time backtesting.
2. Validate publisher release calendars and source-specific update expectations.
3. Expand comparable indicator depth where definitions and units can be reconciled.
4. Build a larger independently annotated publication corpus before evaluating supervised NLP models.

## Reproducibility and responsible interpretation

Use the repository's documented setup instructions and committed data snapshots to reproduce the analyses. Review source metadata, units, frequency, index bases and methodological notes before comparing values. Outputs are intended for educational and analytical use only.
