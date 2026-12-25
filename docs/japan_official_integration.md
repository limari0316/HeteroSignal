# Japan official macroeconomic data integration

**Status:** source extraction and normalization verified; outputs are GitHub Actions artifacts, not yet merged into the global country panel.

## Sources and extracted series

| Provider | Series | Observations | Coverage | Unit / interpretation |
|---|---|---:|---|---|
| Statistics Bureau of Japan, via e-Stat direct CPI file | National All-items CPI, monthly | 683 | 1970-01 to 2026-11 | Index points, 2025 annual average = 100; not an inflation rate |
| Statistics Bureau of Japan, via e-Stat direct Labour Force Survey file | Unemployment rate, seasonally adjusted, both sexes, whole Japan | 887 | 1953-01 to 2026-11 | Percent |
| Cabinet Office / ESRI quarterly GDP release | Real GDP, expenditure approach | 131 | 1994 Q1 to 2026 Q3 | Billion 2020 chained yen; seasonally adjusted; annual-rate presentation |

### Direct source files

- CPI CSV: https://www.e-stat.go.jp/en/stat-search/file-download?fileKind=1&statInfId=000040482943
- Labour Force Survey historical XLSX: https://www.e-stat.go.jp/en/stat-search/file-download?fileKind=0&statInfId=000031831358
- ESRI real GDP CSV: https://www.esri.cao.go.jp/en/sna/data/sokuhou/files/2026/qe263_2/tables/gaku-jk2632.csv

The files were downloaded and parsed in GitHub Actions on 2026-12-25. The two e-Stat direct-download files do not require an e-Stat API application ID. The separate e-Stat API v3.0 does require user registration and an application ID; this batch does not use that API.

## Normalization and validation

Code:
- `src/heterosignal/japan_official.py`
- `scripts/download_japan_public_datasets.py`
- `scripts/extract_japan_official.py`
- `tests/test_japan_official.py`

Normalized CI outputs:
- `data/processed/japan_cpi_monthly_integrated.csv`
- `data/processed/japan_unemployment_monthly_integrated.csv`
- `data/processed/japan_real_gdp_quarterly_integrated.csv`
- `data/processed/japan_official_integrated.metadata.json`

Validation performed on the downloaded normalized artifact:
- CPI: 683 expected monthly periods, no missing months, no duplicate dates, no null dates/values.
- Unemployment: 887 expected monthly periods, including the Japanese era transition around January 1989 and Reiwa year 1/2026 parsing, no missing months, no duplicate dates, no null dates/values.
- GDP: 131 expected quarterly periods, no missing quarters, no duplicate dates, no null dates/values.
- CPI and GDP values are positive; unemployment is represented as a percentage.
- Quarter-start timestamps are used for GDP rows; the frequency field remains quarterly.

## Interpretation safeguards

1. CPI is the All-items index with 2025=100. It must not be relabelled as an inflation rate.
2. Do not splice the 2025-base CPI series with older CPI bases without explicit rebasing and documented methodology.
3. GDP is chained-volume real GDP in 2020 prices, seasonally adjusted, with an annual-rate presentation. Do not compare it directly with nominal GDP.
4. The unemployment series is the seasonally adjusted national rate for both sexes, not a demographic subgroup.

## Not included in this validated batch

The Bank of Japan Time-Series Data Search API and CSV flat-file service are documented public sources, but no BOJ time series has yet been selected, downloaded, or normalized here. The e-Stat API itself remains registration/application-ID gated.

## Reproducibility

Successful extraction workflow: https://github.com/limari0316/HeteroSignal/actions/runs/51836301969

The normalized CSVs and metadata are generated as a GitHub Actions artifact. The scripts, adapter, tests, documentation, and source-registry updates are committed to the repository. This stage does **not** claim that the three Japan series have already been merged into the global `international_indicators.csv` panel or Knowledge Graph.
