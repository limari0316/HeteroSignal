# Canada — Statistics Canada national indicators

## Official source and access

The extraction uses Statistics Canada's public Web Data Service (WDS) full-table CSV download method. The WDS response supplies a downloadable ZIP archive containing a data CSV and a metadata CSV. No API key was required in the GitHub Actions validation on 25 December 2026.

- WDS developer documentation: https://www.statcan.gc.ca/en/developers/wds
- WDS user guide: https://www.statcan.gc.ca/en/developers/wds/user-guide
- CSV download guide: https://www.statcan.gc.ca/en/developers/csv/user-guide

## National series and filters

| Output | Table | Exact filters | Period coverage verified |
|---|---|---|---|
| `statcan_canada_cpi_integrated.csv` | 18-10-0004-01 | Canada; All-items | 1914-01 to 2026-11; 1,355 monthly observations |
| `statcan_canada_labour_integrated.csv` | 14-10-0287-01 | Canada; Unemployment rate; Total - Gender; 15 years and over; Estimate; Seasonally adjusted | 1976-01 to 2026-11; 611 monthly observations |
| `statcan_canada_gdp_integrated.csv` | 36-10-0104-01 | Canada; Chained (2017) dollars; Seasonally adjusted at annual rates; Gross domestic product at market prices | 1961 Q1 to 2026 Q3; 263 quarterly observations |

GDP dates are encoded by Statistics Canada as the first month of each quarter (January, April, July, October). The extractor preserves this quarter-start convention and labels the frequency as quarterly.

## Units and interpretation

- CPI is an index level with source unit `2002=100`; it is not an inflation rate.
- Unemployment is a percentage estimate, seasonally adjusted, for the population aged 15 years and over.
- GDP values are chained 2017 dollars, seasonally adjusted at annual rates, with the source scalar factor `millions`; the normalized unit is `million_2017_cad`.

The series are separate observations with distinct indicator identifiers, units and frequencies. They must not be collapsed into a common numeric series or interpolated to a shared frequency without an explicit analytical method.

## Reproducibility

Run:

```bash
PYTHONPATH=src python scripts/extract_statcan_canada.py
PYTHONPATH=src pytest -q tests/test_statcan_wds.py
```

Generated CSVs and metadata are uploaded as GitHub Actions artifacts. They are not committed as raw or processed data by this workflow.
