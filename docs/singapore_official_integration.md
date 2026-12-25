# Singapore official macroeconomic data integration

**Status:** extraction, normalization and integration into the supplementary national observations layer and Knowledge Graph are verified. The canonical annual international_indicators.csv WDI panel remains separate and unchanged.

## Source and access

The source is the Singapore Department of Statistics (SingStat) Table Builder API:
- Developer API catalogue: https://tablebuilder.singstat.gov.sg/view-api/find-apis
- API root: https://tablebuilder.singstat.gov.sg/api/table/
- Table data route: /tabledata/{resourceId}
- Metadata route: /metadata/{resourceId}

No API key was required for the tested requests. The API documentation specifies a rate limit of 100 requests per minute. The client sends both User-Agent and Accept headers. The extraction workflow makes 14 API requests (metadata and data for seven tables).

## Validated tables

| Indicator | SingStat table | Observations | Coverage | Definition |
|---|---|---:|---|---|
| CPI All Items index | M213751 | 791 monthly | 1961-01 to 2026-11 | 2024=100, not seasonally adjusted |
| CPI All Items index, SA | M213752 | 791 monthly | 1961-01 to 2026-11 | 2024=100, seasonally adjusted |
| CPI YoY inflation | M213781 | 779 monthly | 1962-01 to 2026-11 | Percent change over corresponding period previous year |
| Unemployment rate | M182342 | 139 quarterly | 1992 Q1 to 2026 Q3 | Total unemployment rate, seasonally adjusted |
| Labour-force participation | M182201 | 37 annual | 1990 to 2026 | Resident population aged 15+, end-June |
| Real GDP | M014812 | 207 quarterly | 1975 Q1 to 2026 Q3 | Expenditure GDP, chained 2015 dollars, seasonally adjusted |
| Nominal GDP | M014871 | 207 quarterly | 1975 Q1 to 2026 Q3 | Expenditure GDP at current prices; seasonal adjustment not stated |

All GDP amounts are in million Singapore dollars. CPI index values are index points; CPI inflation, unemployment and LFPR are percentages.

## Normalization and validation

Code:
- src/heterosignal/singapore_official.py
- scripts/download_singapore_public_datasets.py
- scripts/extract_singapore_official.py
- tests/test_singapore_official.py
- .github/workflows/singapore-official-datasets.yml

The SingStat API returns one selected series row with period columns. The normalizer converts these to long-form dated observations:
- Monthly keys such as 1961 Jan become month-start dates.
- Quarterly keys such as 1992 1Q become quarter-start dates.
- Annual end-June LFPR years become June 30 dates.

Validation on the normalized artifact:
- 2,951 observations across seven series.
- No duplicate dates, missing periods, null dates or null values.
- All CPI indices and GDP values are positive.
- Unemployment and LFPR are valid percentages.
- Every series is continuous across its reported date range.

## Interpretation safeguards

1. CPI is indexed to 2024=100. Keep the original and seasonally adjusted indices separate.
2. CPI YoY inflation is taken from the official SingStat table, not derived by HeteroSignal.
3. The unemployment table is the seasonally adjusted total unemployment rate at quarterly frequency.
4. LFPR is for residents aged 15 and over, measured at end-June. It is not a total-population LFPR.
5. Real GDP is chained 2015-dollar GDP and seasonally adjusted. Nominal GDP is current-price GDP; its table does not state seasonal adjustment. Do not compare the two without accounting for price basis and seasonal treatment.
6. All series are national-level official statistics; no causal or forecast claims are made.

## Reproducibility

Successful extraction workflow:
https://github.com/limari0316/HeteroSignal/actions/runs/51841274402

The raw API responses, download manifest, normalized CSVs and metadata are available in the workflow artifact singapore-official-national-datasets. The source code, tests, workflow, documentation and source-registry updates are committed. Singapore contributes 2,951 observations across seven series to data/processed/national_official_observations.csv and to the provenance graph. These observations remain outside the canonical WDI panel.
