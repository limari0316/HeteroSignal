# Supplementary national official observations

## Purpose

`data/processed/national_official_observations.csv` is a parallel observation layer for validated national statistical sources. It preserves native monthly, quarterly and annual frequencies and source-specific measurement context instead of forcing national data into the annual World Bank WDI panel.

The canonical `international_indicators.csv` remains the annual six-indicator WDI comparison panel. The supplementary table does not overwrite it and is not automatically used as input to the annual forecasting experiments.

## Current validated batch

**Current verified snapshot: 20 countries · 22,288 observations · 91 series (2026-12-27).**

| Country | Observations | Series | Coverage represented |
|---|---:|---:|---|
| Australia (AUS) | 1,282 | 6 | Monthly CPI index and changes; seasonally adjusted and trend unemployment |
| Austria (AUT) | 246 | 6 | Monthly CPI index and published changes on separate 2020=100 and 2025=100 bases |
| Belgium (BEL) | 2,592 | 4 | Monthly CPI; quarterly nominal and real GDP |
| Brazil (BRA) | 564 | 1 | Monthly IPCA index, December 1993=100 |
| Canada (CAN) | 2,229 | 3 | Monthly CPI and unemployment; quarterly real GDP |
| France (FRA) | 974 | 9 | Monthly HICP; quarterly unemployment and GDP growth; annual national aggregates |
| Germany (DEU) | 944 | 3 | Monthly HICP and unemployment; quarterly real GDP |
| India (IND) | 429 | 9 | Monthly CPI and PLFS; annual PLFS unemployment; quarterly nominal and real GDP |
| Italy (ITA) | 1,020 | 3 | Monthly HICP and unemployment; quarterly real GDP |
| Japan (JPN) | 1,701 | 3 | Monthly CPI and unemployment; quarterly real GDP |
| Luxembourg (LUX) | 727 | 6 | Monthly HICP and unemployment; annual aggregates |
| Netherlands (NLD) | 1,405 | 11 | Monthly CPI, HICP and unemployment; annual aggregates |
| Russia (RUS) | 437 | 3 | Monthly CPI inflation, inflation target and month-end key rate |
| Singapore (SGP) | 2,951 | 7 | Monthly CPI; quarterly unemployment and GDP; annual resident LFPR |
| South Korea (KOR) | 1,185 | 3 | Monthly CPI index, published CPI year-on-year rate and seasonally adjusted unemployment |
| Spain (ESP) | 600 | 2 | Monthly all-items CPI index (2021=100) and published annual-change rate |
| Sweden (SWE) | 2,360 | 7 | Monthly CPI shadow/fixed indices and changes; monthly LFS unemployment; quarterly real GDP and YoY growth |
| Switzerland (CHE) | 72 | 1 | Monthly CPI, December 2020=100; selected base only |
| United Kingdom (GBR) | 467 | 1 | Monthly all-items CPI index, 2015=100 |
| United States (USA) | 103 | 3 | Monthly CPI-U, U-3 unemployment and nonfarm employment |

The 20-country national layer is complete against the project's planned country list. Coverage depth is not uniform: some countries have only one to three validated series, and source-specific definitions and frequencies remain distinct. Of 91 series, 87 have complete coverage across their observed date ranges; four contain documented gaps: Belgium's CPI index (80 months, May 1940–December 1946), Belgium's year-on-year CPI inflation (92 months, May 1940–December 1947, including the 12-month calculation gap after the index interruption), and the U.S. seasonally adjusted CPI-U and unemployment series (both missing October 2025). No missing observations are imputed. The builder now records the exact missing native-frequency periods in `missing_period_labels`, and the Official National Data page exposes them in an explicit missing-period audit. The annual WDI panel remains a separate cross-country comparison dataset; 116 of its 120 country-indicator series are complete, with gaps in U.S. 2025 inflation, U.S. 2025 trade, Japan 2025 trade and Luxembourg 2000–2001 FDI.

## Snapshot recency, change screening and vintage limits

The Official National Data page includes three quality-review tools:

- **Missing-period audit:** lists exact missing periods inside each series' observed date range. No values are imputed.
- **Recency review:** uses screening windows of 100 days for monthly series, 200 days for quarterly series and 800 days for annual series. These are broad review thresholds, not source-specific publication deadlines. A flagged series must be checked against its publisher's release calendar; irregular and daily series are not assessed.
- **Large-change review:** calculates a median-absolute-deviation score on first differences within each country-indicator series, comparing only consecutive native-frequency periods so a long missing-data gap is not treated as a one-period movement. Large changes are review candidates, not confirmed errors. COVID-era shocks, historical inflation episodes, index rebasing, methodological breaks and source revisions may all create legitimate movements. The screen does not delete, smooth, winsorise or alter observations. Where the median absolute deviation is zero, non-median changes are shown without a fabricated z-score.

The national metadata's `generated_at_utc` field records when the combined snapshot was assembled. It is not a publisher release timestamp or a source-specific retrieval timestamp. The current repository does not preserve systematic historical source vintages or revision deltas, so users cannot reconstruct what each publisher had released at a past date from this dataset alone. Forecasting results therefore use the saved revised historical observations and are not a real-time backtest.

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

- **Austria:** Statistics Austria Open Data Portal VPI COICOP 2018 all-items CSV datasets. The 2020=100 series contains 71 monthly observations from January 2021 through November 2026; the 2025=100 series contains 11 observations from January through November 2026. Each base is kept separate and includes the published index level, month-on-month percentage change and year-on-year percentage change (246 observations across six series). No rebasing or splicing is performed. See [Austria and Sweden integration](austria_sweden_official_integration.md).
- **Australia:** RBA G4 CPI and H5 labour tables. The six monthly series preserve the September 2025=100 CPI index, original and seasonally adjusted monthly CPI changes, year-ended CPI change, and separate seasonally adjusted and trend unemployment rates. CPI index and percentage-change measures are distinct.
- **Belgium:** Statbel monthly all-items CPI on the 2025=100 base and NBB quarterly real chain-linked and nominal current-price GDP, seasonally and calendar adjusted. The Statbel CPI source has a historical gap from 1940-05 through 1946-12 (80 months); the year-on-year inflation series also lacks the periods that cannot be calculated around that gap. These observations remain missing and are not interpolated. The current Statbel unemployment pilot contains only six sex/age subgroups and no national total, so it is intentionally excluded from this country-level layer.
- **Brazil:** IBGE SIDRA table 1737, variable 2266, monthly IPCA index number on the December 1993=100 base (564 observations, December 1979–November 2026). Very small pre-1994 index levels are retained because they are the official published values on this fixed historical base; they are not treated as missing or converted into inflation rates. The series is an index level, not a monthly inflation rate.
- **Canada:** Statistics Canada full-table downloads: monthly all-items CPI (2002=100), seasonally adjusted monthly unemployment, and quarterly real GDP in chained 2017 Canadian dollars at seasonally adjusted annual rates. The three series remain separate and retain their original units.
- **France:** INSEE monthly all-items HICP index and published HICP year-on-year rate, quarterly seasonally adjusted ILO unemployment and quarterly/annual real GDP growth. Annual mean measures are kept as distinct indicators.
- **India:** MoSPI/eSankhyiki public APIs for CPI, PLFS and National Accounts Statistics. CPI is 2024=100; PLFS annual usual-status (July-June), annual CWS (calendar year) and monthly CWS measures remain separate across the January 2025 survey redesign. Quarterly GDP is on the 2022-23 base; seasonal adjustment is not stated. See [India integration](india_official_integration.md).
- **Japan:** official e-Stat CPI and Labour Force Survey downloads plus Cabinet Office/ESRI real GDP. The e-Stat direct files did not require an API key; the separate e-Stat API does. Full source notes: [Japan integration](japan_official_integration.md).
- **South Korea:** OECD Data Explorer SDMX monthly CPI index and published year-on-year CPI inflation (371 observations each, January 1996–November 2026), plus monthly seasonally adjusted unemployment for ages 15+ (443 observations, January 1990–November 2026). CPI index base is left unspecified because the extracted series metadata does not establish a verified reference base. The OECD-published inflation rate is retained rather than recalculated. Quarterly GDP is not included pending validation of the exact QNA dimensions and units. See [South Korea integration](korea_oecd_integration.md).
- **Russia:** Bank of Russia monthly inflation target, Rosstat-attributed monthly CPI inflation and month-end key rate (437 observations across three series). The key-rate date is normalized to the first day of its month as a common period key; its aggregation definition explicitly retains the month-end meaning. See [Russia integration](russia_official_integration.md).
- **Germany:** Eurostat monthly HICP and seasonally adjusted unemployment plus quarterly real GDP. Missing historical values in the source series remain null; no interpolation is applied.
- **Italy:** Eurostat monthly HICP and seasonally adjusted unemployment plus quarterly real GDP. These harmonized European series are kept in their native monthly and quarterly frequencies; no claim is made that the national Istat source has been fully reconciled.
- **Luxembourg:** STATEC monthly HICP index (ECOICOP v1, 2015=100) and seasonally adjusted unemployment, plus annual means and direct annual chain-linked-volume GDP growth. HICP annual inflation is the mean of monthly year-on-year rates derived from the index.
- **Netherlands:** CBS monthly seasonally adjusted unemployment, HICP/CPI indices and published year-on-year rates, plus annual GDP growth. Annual unemployment is explicitly the mean of monthly observations; annual HICP/CPI inflation derived from annual mean indices is separately labelled. 2025 GDP vintage remains subject to CBS provisional-status review.
- **Singapore:** SingStat Table Builder API tables for CPI, unemployment, resident LFPR and GDP. CPI is 2024=100; original and seasonally adjusted indices remain separate. Resident LFPR is measured at end-June; real GDP is chained 2015 dollars and seasonally adjusted, while nominal GDP's seasonal adjustment is not stated. See [Singapore integration](singapore_official_integration.md).
- **Spain:** INE Tempus3 JSON API series IPC251852 (national all-items CPI index, base 2021=100; 288 monthly final observations, January 2002–December 2025) and IPC251856 (published annual-change rate; 312 monthly final observations, January 2000–December 2025). Both series are complete with no duplicate or missing months. The API series used here end in December 2025; do not interpret them as a complete extract of later 2026 releases. See [UK and Spain integration](uk_spain_official_integration.md).
- **Sweden:** Statistics Sweden (SCB) PxWebApi v2. CPI includes the continuous monthly shadow index (2020=100; 563 observations, January 1980–November 2026), the fixed index used for legal index-linking (11 observations, January–November 2026), and published annual/monthly percentage changes calculated from the shadow index (551 and 562 observations respectively). The annual and monthly changes are stored as percent; SCB's generic table unit field says "index", but the publisher's CPI news release reports these as inflation rates and monthly percentage changes. The LFS unemployment series is total, ages 15–74, seasonally adjusted and not smoothed (311 observations, January 2001–November 2026). Quarterly GDP at market prices is in constant 2025 prices, SEK million, not seasonally adjusted (183 observations, Q1 1981–Q3 2026); the published year-on-year volume change is a separate percent series (179 observations, Q1 1982–Q3 2026).
- **Switzerland:** FSO monthly CPI selected on the December 2020=100 base, 72 observations from December 2020 through November 2026. Other index bases from the source workbook are not mixed into this series.
- **United Kingdom:** ONS current MM23 CPI time-series CSV, all-items CPI index (CDID D7BT; 2015=100), 467 complete monthly observations from January 1988 through November 2026. This is CPI, not CPIH, and is an index level rather than an inflation rate. The older ONS beta cpih01 API was not used because its versioned data stopped at January 2026. See [UK and Spain integration](uk_spain_official_integration.md).

## Integration architecture

1. Country adapters download or read previously validated official source files and normalize them into the common ten-column schema.
2. `scripts/build_national_official_observations.py` combines validated national inputs for all 20 countries, including Japan intermediate files and country-specific prepared extracts. Dedicated preparation scripts handle India/Singapore, UK/Spain, Austria/Sweden, Russia and South Korea; the adapter layer also loads the validated U.S. BLS monthly series and Eurostat national series for Germany and Italy.
3. The supplementary table and its metadata summary are committed as reproducible data assets and covered by the processed-data SHA-256 integrity manifest.
4. `scripts/build_knowledge_graph.py` accepts the supplementary table and includes its source, geography, indicator and observation provenance nodes in the international GraphML.
5. The Streamlit **Official National Data** page presents the observations at native frequency and displays the aggregation definition.

## Admission policy and comparability

National series remain a parallel research layer. Similar labels do not guarantee identical statistical concepts: CPI and HICP differ; unemployment survey populations may differ; GDP levels depend on chain-linking, seasonal adjustment and annualization. Cross-country comparisons and machine-learning inputs must therefore be admitted only after explicit metadata and comparability checks.

Annual derived values retain their method in the `aggregation` field. Direct annual growth, mean-of-monthly rates, mean-of-quarterly rates and percentage changes in annual mean indices are not silently treated as identical.

The provenance graph records data lineage. Its links do not establish causal relationships.
