# Supplementary national official observations

## Purpose

`data/processed/national_official_observations.csv` is a parallel observation layer for validated national statistical sources. It preserves native monthly, quarterly and annual frequencies and source-specific measurement context instead of forcing national data into the annual World Bank WDI panel.

The canonical `international_indicators.csv` remains the annual six-indicator WDI comparison panel. The supplementary table does not overwrite it and is not automatically used as input to the annual forecasting experiments.

## Current validated batch

**Current verified snapshot: 11 countries · 14,926 observations · 60 series.**

| Country | Observations | Series | Coverage represented |
|---|---:|---:|---|
| Australia (AUS) | 1,282 | 6 | Monthly CPI index and changes; seasonally adjusted and trend unemployment |
| Belgium (BEL) | 2,592 | 4 | Monthly CPI; quarterly nominal and real GDP |
| Brazil (BRA) | 564 | 1 | Monthly IPCA index, December 1993=100 |
| Canada (CAN) | 2,229 | 3 | Monthly CPI and unemployment; quarterly real GDP |
| France (FRA) | 974 | 9 | Monthly HICP; quarterly unemployment and GDP growth; annual national aggregates |
| India (IND) | 429 | 9 | Monthly CPI and PLFS; annual PLFS unemployment; quarterly nominal and real GDP |
| Japan (JPN) | 1,701 | 3 | Monthly CPI and unemployment; quarterly real GDP |
| Luxembourg (LUX) | 727 | 6 | Monthly HICP and unemployment; annual aggregates |
| Netherlands (NLD) | 1,405 | 11 | Monthly CPI, HICP and unemployment; annual aggregates |
| Singapore (SGP) | 2,951 | 7 | Monthly CPI; quarterly unemployment and GDP; annual resident LFPR |
| Switzerland (CHE) | 72 | 1 | Monthly CPI, December 2020=100; selected base only |

The table includes only source files already validated in the project. It does not imply that all 20 countries have national-source coverage yet.

## Schema

| Field | Meaning |
|---|---|
| `country` | ISO-3 country code |
| `indicator` | Stable, source-aware series identifier |
| `date` | Observation date; quarter-start dates label quarterly periods |
| `value` | Numeric observation |
| `unit` | Original unit or index-point unit |
| `source` | Statistical publisher |
| `frequency` | Daily, monthly, quarterly, annual or irregular |
| `index_base` | CPI/HICP index base or chained-price base, where applicable |
| `source_url` | Direct official source URL |
| `aggregation` | Published definition or annualisation/aggregation method |

The uniqueness key is `country + indicator + date`. The builder rejects duplicate keys, missing required values, unsupported frequencies and inconsistent frequencies within one indicator. It does not impute, rebase or resample data.

## Source-specific admission and caveats

- **India:** MoSPI/eSankhyiki public APIs for CPI, PLFS and National Accounts Statistics. CPI is 2024=100; PLFS annual usual-status (July-June), annual CWS (calendar year) and monthly CWS measures remain separate across the January 2025 survey redesign. Quarterly GDP is on the 2022-23 base; seasonal adjustment is not stated. See [India integration](india_official_integration.md).
- **Singapore:** SingStat Table Builder API tables for CPI, unemployment, resident LFPR and GDP. CPI is 2024=100; original and seasonally adjusted indices remain separate. Resident LFPR is measured at end-June; real GDP is chained 2015 dollars and seasonally adjusted, while nominal GDP's seasonal adjustment is not stated. See [Singapore integration](singapore_official_integration.md).
- **Japan:** official e-Stat CPI and Labour Force Survey downloads plus Cabinet Office/ESRI real GDP. The e-Stat direct files did not require an API key; the separate e-Stat API does. Full source notes: [Japan integration](japan_official_integration.md).
- **France:** INSEE monthly all-items HICP index and published HICP year-on-year rate, quarterly seasonally adjusted ILO unemployment and quarterly/annual real GDP growth. Annual mean measures are kept as distinct indicators.
- **Netherlands:** CBS monthly seasonally adjusted unemployment, HICP/CPI indices and published year-on-year rates, plus annual GDP growth. Annual unemployment is explicitly the mean of monthly observations; annual HICP/CPI inflation derived from annual mean indices is separately labelled. 2025 GDP vintage remains subject to CBS provisional-status review.
- **Luxembourg:** STATEC monthly HICP index (ECOICOP v1, 2015=100) and seasonally adjusted unemployment, plus annual means and direct annual chain-linked-volume GDP growth. HICP annual inflation is the mean of monthly year-on-year rates derived from the index.
- **Belgium:** Statbel monthly all-items CPI on the 2025=100 base and NBB quarterly real chain-linked and nominal current-price GDP, seasonally and calendar adjusted. The Statbel CPI source has a historical gap from 1940-05 through 1946-12 (80 months); the year-on-year inflation series also lacks the periods that cannot be calculated around that gap. These observations remain missing and are not interpolated. The current Statbel unemployment pilot contains only six sex/age subgroups and no national total, so it is intentionally excluded from this country-level layer.\n- **Switzerland:** FSO monthly CPI selected on the December 2020=100 base, 72 observations from December 2020 through November 2026. Other index bases from the source workbook are not mixed into this series.\n- **Australia:** RBA G4 CPI and H5 labour tables. The six monthly series preserve the September 2025=100 CPI index, original and seasonally adjusted monthly CPI changes, year-ended CPI change, and separate seasonally adjusted and trend unemployment rates. CPI index and percentage-change measures are distinct.\n- **Canada:** Statistics Canada full-table downloads: monthly all-items CPI (2002=100), seasonally adjusted monthly unemployment, and quarterly real GDP in chained 2017 Canadian dollars at seasonally adjusted annual rates. The three series remain separate and retain their original units.\n- **Brazil:** IBGE SIDRA table 1737, variable 2266, monthly IPCA index number on the December 1993=100 base (564 observations, December 1979–November 2026). Very small pre-1994 index levels are retained because they are the official published values on this fixed historical base; they are not treated as missing or converted into inflation rates. The series is an index level, not a monthly inflation rate.\n- **Brazil:** IBGE SIDRA table 1737, variable 2266, monthly IPCA index number on the December 1993=100 base (564 observations, December 1979–November 2026). Very small pre-1994 index levels are retained because they are the official published values on this fixed historical base; they are not treated as missing or converted into inflation rates. The series is an index level, not a monthly inflation rate.

## Integration architecture

1. Country adapters download or read previously validated official source files and normalize them into the common ten-column schema.
2. `scripts/build_national_official_observations.py` combines the Japan intermediate files and validated France, Netherlands, Luxembourg, Belgium, Switzerland, Australia, Canada, Brazil, India and Singapore inputs. India and Singapore are normalized from their previously validated extraction artifacts by `scripts/prepare_india_singapore_national.py`.
3. The supplementary table and its metadata summary are committed as reproducible data assets and covered by the processed-data SHA-256 integrity manifest.
4. `scripts/build_knowledge_graph.py` accepts the supplementary table and includes its source, geography, indicator and observation provenance nodes in the international GraphML.
5. The Streamlit **Official National Data** page presents the observations at native frequency and displays the aggregation definition.

## Admission policy and comparability

National series remain a parallel research layer. Similar labels do not guarantee identical statistical concepts: CPI and HICP differ; unemployment survey populations may differ; GDP levels depend on chain-linking, seasonal adjustment and annualization. Cross-country comparisons and machine-learning inputs must therefore be admitted only after explicit metadata and comparability checks.

Annual derived values retain their method in the `aggregation` field. Direct annual growth, mean-of-monthly rates, mean-of-quarterly rates and percentage changes in annual mean indices are not silently treated as identical.

The provenance graph records data lineage. Its links do not establish causal relationships.
