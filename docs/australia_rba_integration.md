# Australia: RBA CPI and labour data integration

## Status

The Reserve Bank of Australia (RBA) G4 and H5 statistical-table workbooks were downloaded, opened and parsed in GitHub Actions on 25 December 2026. The normalized output contains **1,282 monthly observations across six series**, with no duplicate `indicator/date` pairs.

The Australian Bureau of Statistics (ABS) Data API remains an officially documented, keyless source, but the selected CPI and Labour Force requests returned HTTP 503 responses from the GitHub Actions runner in this extraction run. The ABS output metadata records zero observations and two failed series. The RBA route is therefore the currently verified Australian numeric-data route; the ABS API has not been declared globally unavailable.

## Official sources

- RBA statistical tables index: https://www.rba.gov.au/statistics/tables/
- RBA G4 — Consumer Price Inflation, Monthly Collection: https://www.rba.gov.au/statistics/tables/xls/g04hist.xlsx
- RBA H5 — Labour Force: https://www.rba.gov.au/statistics/tables/xls/h05hist.xlsx
- RBA change notice explaining G4's introduction for monthly CPI: https://www.rba.gov.au/statistics/tables/changes-to-tables.html
- ABS Data API guide: https://www.abs.gov.au/statistics/application-programming-interfaces-apis/data-api-user-guide

The RBA index lists G4 under inflation and H5 under output and labour. The RBA states that G4 provides monthly series following the introduction of complete monthly CPI by the ABS.

## Extracted series

| Table | Indicator | Series ID | Observations | Coverage | Unit |
|---|---|---|---:|---|---|
| G4 | `cpi_index_sep_2025_100` | GCPIAGM | 31 | 2024-04 to 2026-10 | Index, September 2025 = 100 |
| G4 | `cpi_yoy_change` | GCPIAGYPM | 19 | 2025-04 to 2026-10 | Per cent |
| G4 | `cpi_monthly_change_original` | GCPIAGMP | 30 | 2024-05 to 2026-10 | Per cent |
| G4 | `cpi_monthly_change_sa` | GCPIAGSAMP | 30 | 2024-05 to 2026-10 | Per cent |
| H5 | `unemployment_rate_sa` | GLFSURSA | 586 | 1978-02 to 2026-11 | Per cent |
| H5 | `unemployment_rate_trend` | GLFSURTR | 586 | 1978-02 to 2026-11 | Per cent |
| **Total** | **6 distinct indicators** | | **1,282** | | |

Dates are normalized to month-start for consistent monthly keys. The original source frequency, unit, series ID, title, type, description, source URL and publication date are retained in the output.

## Interpretation constraints

- The CPI index series is rebased to **September 2025 = 100**. It is an index level, not an inflation rate.
- Year-on-year and month-on-month CPI percentage-change series are distinct measures. The original and seasonally adjusted monthly-change series must remain separate.
- Seasonally adjusted unemployment and trend unemployment are distinct series and must not be collapsed.
- Do not splice the G4 CPI index with another CPI index base without an explicit rebasing method.
- The monthly CPI collection begins in the recent period; it does not replace the longer quarterly CPI history.

## Repository implementation

- Parser: `src/heterosignal/rba_tables.py`
- Extractor: `scripts/extract_rba_australia.py`
- Tests: `tests/test_rba_tables.py`
- Workflow: `.github/workflows/probe-swiss-brazil-sources.yml`

## Validation evidence

- Source workflow: https://github.com/limari0316/HeteroSignal/actions/runs/51801613844
- Python test workflow: https://github.com/limari0316/HeteroSignal/actions/runs/51801613750
- Manifest workflow: https://github.com/limari0316/HeteroSignal/actions/runs/51801613836

The source workflow's RBA extraction step completed. The separate Python test workflow passed, including module compilation, the test suite, and processed-data manifest verification. The normalized CSV and metadata were inspected from the uploaded workflow artifact; generated data remain a CI artifact and have not yet been committed as repository data files.
