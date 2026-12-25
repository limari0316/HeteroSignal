# Supplementary national official observations

## Purpose

`data/processed/national_official_observations.csv` is a parallel observation layer for validated national statistical sources. It preserves the native observation frequency and the source-specific measurement context instead of forcing monthly and quarterly data into the annual World Bank WDI panel.

The canonical `international_indicators.csv` remains the annual six-indicator WDI comparison panel. The supplementary table does not overwrite it and is not automatically used as input to the annual forecasting experiments.

## Schema

| Field | Meaning |
|---|---|
| `country` | ISO-3 country code |
| `indicator` | Stable source-specific series identifier |
| `date` | Observation date; quarter-start dates label quarterly periods |
| `value` | Numeric observation |
| `unit` | Original unit or index-point unit |
| `source` | Statistical publisher |
| `frequency` | Daily, monthly, quarterly, annual or irregular |
| `index_base` | CPI index base or chained-price base, where applicable |
| `source_url` | Direct official source URL |

The uniqueness key is `country + indicator + date`. The builder rejects duplicate keys, missing required values, unsupported frequencies and inconsistent frequencies within one indicator. It does not impute, rebase or resample data.

## Current admitted batch

The first admitted batch is Japan:

- CPI All items, monthly, 2025=100: 683 observations, 1970-01 to 2026-11.
- Seasonally adjusted unemployment rate, both sexes, monthly: 887 observations, 1953-01 to 2026-11.
- Real GDP, expenditure approach, chained 2020 prices, seasonally adjusted and annual-rate presentation: 131 quarterly observations, 1994 Q1 to 2026 Q3.

Detailed source notes and interpretation limits are in [Japan official integration](japan_official_integration.md).

## Integration architecture

1. Country adapters download and normalize official source files into separate country-specific intermediate CSVs.
2. `scripts/build_national_official_observations.py` combines admitted intermediate files while preserving all nine schema fields.
3. The supplementary table is committed as a reproducible data asset and covered by the processed-data integrity manifest.
4. `scripts/build_knowledge_graph.py` accepts supplemental observation files and includes their source, geography, indicator and observation provenance nodes in the international GraphML.
5. The Streamlit **Official National Data** page presents the supplementary observations at their native frequency.

## Admission policy and comparability

National series remain a parallel research layer. Similar labels do not guarantee identical statistical concepts: CPI index levels differ from inflation rates; unemployment surveys may use different population definitions; GDP levels depend on chain-linking, seasonal adjustment and annualization. Cross-country comparisons and machine-learning inputs must therefore be admitted only after explicit metadata and comparability checks.

The provenance graph records data lineage. Its links do not establish causal relationships.
