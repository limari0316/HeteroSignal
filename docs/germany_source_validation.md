# Germany — official statistical source validation

## Scope and status

Germany (DEU) is integrated in `data/processed/national_official_observations.csv` through the reproducible Eurostat extractor. The latest successful integration run is GitHub Actions run 52004506794. The integrated layer contains 371 monthly HICP observations, 430 monthly unemployment observations and 143 quarterly real-GDP observations (944 total).

The selected public source for the first comparable macroeconomic series is Eurostat's Statistics REST API. Eurostat documents that this API is free, open for public use, and returns JSON-stat 2.0 data. This makes it suitable for a consistent cross-country panel. Destatis GENESIS-Online remains the national-source alternative for a later source-level reconciliation.

## Validated endpoints

The GitHub Actions probe recorded HTTP 200 for all three initial Germany requests on 2026-12-25:

| Indicator | Dataset | Initial probe result | Important qualification |
|---|---|---:|---|
| HICP | `prc_hicp_minr` | HTTP 200 | The response contained five unit categories together; it must be filtered to one unit before normalization. |
| Unemployment | `une_rt_m` | HTTP 200 | The initial query requested only 2026-10, returning one observation (4.1%). It is not a historical series. |
| Real GDP | `namq_10_gdp` | HTTP 200 | Quarterly GDP at market prices, chain-linked volumes (2020), million euro, seasonally and calendar adjusted; the response contained 143 observations from 1978-Q1 through 2026-Q3. |

The initial HICP response exposed these units: `I25` (index, 2025=100), `I15` (index, 2015=100), `RCH_M` (monthly rate), `RCH_A` (annual rate), and `RCH_MV12MAVR` (moving 12-month average rate). These are different measures and must never be merged into one series.

## Corrected requests committed

Commit `0cab078379492f6de8ff5d83268e8f2dfe39e779` corrected the query parameters in `configs/official_api_sources.json`:

- HICP: pin `unit=I25` so the result is one monthly index series on the 2025=100 base.
- Unemployment: remove the single-period `time=2026-10` filter so the API returns the full available monthly history.
- GDP: retain the validated quarterly real-GDP query.

The corrected queries were executed by the integration workflow. The resulting national layer metadata reports 371 HICP observations, 430 unemployment observations and 143 GDP observations. Missing source periods are not interpolated.

## Next steps before integration

1. Confirm the corrected HICP and unemployment requests return HTTP 200 and inspect their full JSON-stat dimensions.
2. Parse JSON-stat dimension order and sparse observation keys rather than assuming a fixed array layout.
3. Validate period continuity, duplicate periods, null observations, units, and latest period for each series.
4. Keep HICP index points separate from monthly and annual inflation rates.
5. Export native monthly and quarterly observations with the standard national-observations schema.
6. Add tests, include Germany in the national observation builder, and verify the full CI, provenance graph, WDI reconciliation, and integrity manifest.

## National-source reference

Destatis GENESIS-Online is free to use without registration and provides machine-readable Flat File CSV downloads through its web interface. Its automated REST/JSON web service is a separate interface. The GENESIS API credentials/access model should be checked before using it as an unattended pipeline dependency.

Sources:
- Eurostat API introduction: https://ec.europa.eu/eurostat/web/user-guides/data-browser/api-data-access/api-introduction
- Eurostat Statistics API guidelines: https://ec.europa.eu/eurostat/web/user-guides/data-browser/api-data-access/api-detailed-guidelines/api-statistics
- Destatis GENESIS API and web interface: https://www.destatis.de/EN/Service/OpenData/api-webservice.html
