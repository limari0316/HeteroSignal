# Japan official macroeconomic data integration

**Validation date:** 2026-12-25  
**Country code:** `JPN`  
**Status:** source files downloaded and normalized; the extracted outputs passed period-continuity and value-integrity checks. The three Japan series are assembled into the committed supplementary `national_official_observations.csv` layer and included in the international provenance graph. They remain separate from the canonical annual WDI panel and its modelling inputs.

## Validated series

| Series | Official source | Frequency and coverage | Observations | Meaning |
|---|---|---:|---:|---|
| National all-items CPI | Statistics Bureau of Japan / e-Stat direct CSV | Monthly, 1970-01 to 2026-11 | 683 | CPI index, annual average 2025 = 100; index points, not an inflation rate |
| Unemployment rate, seasonally adjusted | Statistics Bureau of Japan / e-Stat direct XLSX | Monthly, 1953-01 to 2026-11 | 887 | National rate, both sexes, percent |
| Real GDP, expenditure approach | Cabinet Office / ESRI quarterly-estimates CSV | Quarterly, 1994 Q1 to 2026 Q3 | 131 | Chained 2020 prices, seasonally adjusted, annual-rate presentation; billion JPY |

## Source access and authentication

The e-Stat API v3.0 is a separate access route and requires user registration and an application ID. This extraction does **not** call the e-Stat API: it downloads two public direct-download files that did not require an API key in the GitHub Actions run.

- CPI CSV (CP932): https://www.e-stat.go.jp/en/stat-search/file-download?fileKind=1&statInfId=000040482943
- Labour Force Survey historical XLSX: https://www.e-stat.go.jp/en/stat-search/file-download?fileKind=0&statInfId=000031831358
- CPI release information: https://www.stat.go.jp/english/data/cpi/
- Labour Force Survey monthly results: https://www.stat.go.jp/english/data/roudou/results/month/
- ESRI real GDP CSV (CP932): https://www.esri.cao.go.jp/en/sna/data/sokuhou/files/2026/qe263_2/tables/gaku-jk2632.csv

The Bank of Japan Time-Series Data Search API and flat-file downloads remain documented as a future source candidate. No BOJ series is included in this extraction.

## Normalization and semantic controls

The adapter is in `src/heterosignal/japan_official.py`; orchestration is in `scripts/download_japan_public_datasets.py` and `scripts/extract_japan_official.py`.

- **CPI:** select only the national All items column. Preserve `index_base=2025=100`; do not splice this series with older-base CPI indices without a documented rebasing method. The index itself is not a percentage inflation series.
- **Labour:** select the seasonally adjusted sheet and the national unemployment-rate column for both sexes. The parser carries year labels forward across monthly rows and recognizes Gregorian years and Japanese era years, including `平成元年` and Reiwa year 1.
- **GDP:** select expenditure-approach real GDP. Quarter-start dates represent the quarter (January, April, July, October); values are seasonally adjusted and presented at an annual rate. Values are in billion JPY at chained 2020 prices, not current-price nominal GDP.
- All outputs use the project's common observation columns: country, indicator, date, value, unit, source, frequency, index base, and source URL.

## Integrity validation

The normalized outputs from the successful Japan extraction workflow were independently checked:

| Output | Rows | Expected periods | Missing periods | Duplicate periods | Null date/value |
|---|---:|---:|---:|---:|---:|
| CPI | 683 | 683 | 0 | 0 | 0 |
| Unemployment | 887 | 887 | 0 | 0 | 0 |
| Real GDP | 131 | 131 | 0 | 0 | 0 |

All three series have continuous monthly or quarterly period coverage within the ranges above. CPI and GDP values are positive; unemployment observations are stored as percentages. Regression tests cover the Showa-to-Heisei transition and the first Heisei year.

## Reproducibility and artifact handling

The GitHub Actions workflow `.github/workflows/probe-japan-sources.yml` downloads the source files, runs the normalizers, and uploads raw and normalized files as workflow artifacts. The raw source files and source-specific normalized CSVs are retained as CI artifacts. The validated combined observations are also assembled into `data/processed/national_official_observations.csv` and committed to the repository, together with a metadata summary. The annual WDI panel remains unchanged.

A source URL or release-specific file identifier can change when a statistical agency publishes a new release. Before scheduling recurring refreshes, the source-discovery step should confirm the current downloadable file and update the release URL/identifier where necessary. In particular, the ESRI CSV path is release-specific.

## Remaining work

1. Extend the supplementary national-observation layer to other validated national sources, preserving native frequency, units and source metadata.
2. Add a refresh-aware source locator for release-specific files and evaluate selected BOJ time series separately.
3. Keep cross-country modelling restricted to conceptually comparable annual indicators unless frequency conversion and methodological comparability are explicitly justified.
