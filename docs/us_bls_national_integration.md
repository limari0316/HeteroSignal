# United States — BLS national observations integration

## Scope

The existing BLS monthly macro panel is now normalized into the supplementary `national_official_observations.csv` layer. This adds the United States as a country in the common national-frequency dataset; it does not replace the separate U.S. monthly features panel or its provenance graph.

## Series

| Indicator | BLS series | Unit | Frequency |
|---|---|---|---|
| CPI-U all items, seasonally adjusted | `CUSR0000SA0` | Index points, 1982–84=100 | Monthly |
| U-3 unemployment rate, seasonally adjusted | `LNS14000000` | Percent of civilian labour force | Monthly |
| Total nonfarm payroll employment, seasonally adjusted | `CES0000000001` | Thousand jobs | Monthly |

Source data are stored in `data/processed/us_monthly_indicators.csv` and contain 103 observations across three series from January 2024 to November 2026. The current file has 101 observed rows and two preliminary rows. Preliminary status and footnotes are retained in the aggregation/provenance text rather than silently treating them as final.

## Normalization and validation

The adapter maps each BLS series to the common ten-column schema, preserves the CPI reference base, and retains native monthly frequency. It rejects unexpected indicators, non-USA rows and duplicate country-indicator-date keys. It does not interpolate missing periods or derive inflation rates from the CPI index.

The BLS API v1 source endpoint is `https://api.bls.gov/publicAPI/v1/timeseries/data/`. API v1 public requests are unauthenticated, subject to the documented request limits.

## Limitations

This integration currently covers three selected BLS series and the period 2024–2026. It is not a full historical U.S. macroeconomic panel. BLS RSS retrieval previously returned HTTP 403 in the automated runner; that issue is separate from the successful numeric series extraction and does not imply the BLS data API is unavailable.
