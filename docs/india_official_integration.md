# India official macroeconomic data integration

**Status:** extraction, normalization and integration into the supplementary national observations layer and Knowledge Graph are verified. The canonical annual international_indicators.csv WDI panel remains separate and unchanged.

## Official sources and access

All three datasets are served through MoSPI's eSankhyiki public APIs. The official API manuals describe open APIs; no API key was required for the successful requests.

| Dataset | API endpoint | Official manual |
|---|---|---|
| Consumer Price Index | https://api.mospi.gov.in/api/cpi/getCPIData | https://esankhyiki.mospi.gov.in/API/CPI_API_User_Manual.pdf |
| Periodic Labour Force Survey | https://api.mospi.gov.in/api/plfs/getData | https://esankhyiki.mospi.gov.in/API/PLFS_API_User_Manual.pdf |
| National Accounts Statistics | https://api.mospi.gov.in/api/nas/getNASData | https://esankhyiki.mospi.gov.in/API/NAS_API_User_Manual.pdf |

The API limit is 100 rows per page. The downloader uses the page parameter, retrieves every page, and checks downloaded row totals against the API's totalRecords metadata.

## Validated series

| Dataset | Observations | Coverage | Definition |
|---|---:|---|---|
| CPI All-items index | 167 monthly | 2013-01 to 2026-11 | All India, Combined, CPI General, base 2024=100 |
| Derived CPI YoY inflation | 155 monthly | 2014-01 to 2026-11 | Calculated from the continuous CPI index |
| PLFS monthly LFPR | 20 monthly | 2025-04 to 2026-11 | All India, person, 15+, rural+urban, CWS |
| PLFS monthly WPR | 20 monthly | 2025-04 to 2026-11 | All India, person, 15+, rural+urban, CWS |
| PLFS monthly unemployment rate | 20 monthly | 2025-04 to 2026-11 | All India, person, 15+, rural+urban, CWS |
| PLFS annual unemployment, usual status | 7 annual | 2017-18 to 2023-24 | All India, person, 15+, rural+urban, PS+SS; July-June agriculture year |
| PLFS annual unemployment, CWS | 4 annual | 2022 to 2025 | All India, person, 15+, rural+urban; calendar year |
| Real GDP | 18 quarterly | 2022 Q1 to 2026 Q2 | National GDP, constant 2022-23 prices, INR crore |
| Nominal GDP | 18 quarterly | 2022 Q1 to 2026 Q2 | National GDP, current prices, INR crore |

### CPI interpretation

- The API provides a Back series (144 months, 2013-01 to 2024-12) and a Current series (23 months, 2025-01 to 2026-11). They have the same 2024=100 reference base, no overlapping months, and form a continuous 167-month index.
- The API's own inflation field contains 24 null values: the first 12 months of the back series and the first 12 months of the current series. HeteroSignal calculates a separate derived YoY series from the index: 100 * (index[t] / index[t-12] - 1).
- Derived values reconcile with the non-null official API inflation values to a maximum absolute difference of 0.1565 percentage points. The derived series is explicitly named cpi_inflation_yoy_derived_from_index; it is not mislabelled as the unmodified API inflation field.
- CPI index values are index points, not inflation rates.

### PLFS interpretation and structural break

The official PLFS methodology changed from January 2025: the survey period moved from July-June to January-December, and monthly and expanded quarterly CWS estimates were introduced. The API's monthly data retrieved in this run begin in April 2025 and end in November 2026; the API returned no January-March 2025 monthly observations.

Three distinct PLFS series are retained separately:
1. Annual usual-status unemployment (PS+SS), July-June, 2017-18 through 2023-24.
2. Annual CWS unemployment, calendar years 2022-2025.
3. Monthly CWS LFPR, WPR and UR, April 2025-November 2026.

Do not splice these series without accounting for the different reference periods, employment-status definitions and the 2025 methodology change. Monthly API requests are intentionally broad; the normalizer filters locally to All India, persons aged 15+, rural+urban to avoid an API filter combination that returned no data.

Official PLFS methodology references:
- Annual PLFS 2023-24 covers July 2023-June 2024: https://www.mospi.gov.in/sites/default/files/publication_reports/AnnualReport_PLFS2023-24L2.pdf
- PLFS 2025 redesign and calendar-year cycle from January 2025: https://mospi.gov.in/uploads/latestReleases/latest_release_1774607827733_3e8964a9-268b-4cc9-ad65-cfc8a9e32f08_Press_note_AR_PLFS_2025_23032025_V2.1_26032026_final.pdf

### GDP interpretation

- The NAS endpoint returns the current 2022-23 base series and 18 continuous fiscal quarters from Q1 2022-23 to Q2 2026-27.
- constant_price is retained as real GDP; current_price is retained as nominal GDP.
- Values are in INR crore.
- Seasonal adjustment is not stated in the API response. HeteroSignal does not label these data as seasonally adjusted.
- A Back series request returned No Data Found; no back series is claimed.

## Validation

The nine normalized outputs contain 429 observations in total.

- CPI index: 167 continuous monthly observations, no duplicate dates, no missing dates or values.
- Derived CPI YoY: 155 continuous monthly observations, no duplicate dates, no missing dates or values.
- PLFS monthly LFPR/WPR/UR: 20 continuous monthly observations per indicator, no duplicate dates, no missing dates or values.
- PLFS annual usual status: 7 observations, 2017-18 through 2023-24.
- PLFS annual CWS: 4 observations, 2022 through 2025.
- Real and nominal GDP: 18 continuous fiscal quarters each, no duplicate dates, no missing dates or values.
- All normalized rate series are within 0-100 percent; CPI and GDP values are positive.

## Reproducibility

Code:
- src/heterosignal/india_official.py
- scripts/download_india_public_datasets.py
- scripts/extract_india_official.py
- tests/test_india_official.py
- .github/workflows/india-official-datasets.yml

Successful extraction workflow:
https://github.com/limari0316/HeteroSignal/actions/runs/51840249079

The raw API pages, manifest, normalized CSVs and metadata are available in the workflow artifact india-official-national-datasets. Source code, tests, workflow and documentation are committed. India contributes 429 observations across nine series to data/processed/national_official_observations.csv and to the provenance graph. The 429 observations remain outside the canonical WDI panel.
