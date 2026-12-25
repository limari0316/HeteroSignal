# United Kingdom and Spain — official CPI integration

## Status

**Integrated into the supplementary national observations layer on 2026-12-26.** The GitHub Actions integration completed successfully in run [51860475709](https://github.com/limari0316/HeteroSignal/actions/runs/51860475709). The full test suite reported 204 passed.

The two countries contribute 1,067 monthly observations across three series:

| Country | Series | Observations | First period | Last period |
|---|---|---:|---|---|
| United Kingdom (GBR) | All-items CPI index, 2015=100 | 467 | 1988-01 | 2026-11 |
| Spain (ESP) | All-items CPI index, 2021=100 | 288 | 2002-01 | 2025-12 |
| Spain (ESP) | Published CPI annual-change rate | 312 | 2000-01 | 2025-12 |

All three series have no duplicate months, no missing months within their respective date ranges, and no imputed observations.

## United Kingdom — ONS MM23

- Publisher: Office for National Statistics (ONS).
- Source: [current Consumer price inflation time series (MM23)](https://www.ons.gov.uk/file?uri=%2Feconomy%2Finflationandpriceindices%2Fdatasets%2Fconsumerpriceindices%2Fcurrent%2Fmm23.csv).
- Retrieval: public CSV download; GitHub Actions probe returned HTTP 200 and `text/csv`.
- Dataset release metadata in the downloaded file: 16 December 2026; next scheduled release shown as 20 January 2027.
- Selected column: `CPI INDEX 00: ALL ITEMS 2015=100`; ONS series identifier (CDID) `D7BT`.
- Frequency and measure: monthly CPI index level, 2015=100; this is CPI, not CPIH, and is not an inflation rate.
- Coverage: January 1988–November 2026, 467 observations.
- First and latest values in this vintage: 48.4 and 144.5 index points.

The older ONS beta REST dataset `cpih01` was not used for production: its versioned data page indicated coverage only through January 2026. The current MM23 download is the selected source. The extractor reads the wide CSV, selects the exact all-items CPI column, parses monthly labels, and rejects duplicate or incomplete monthly sequences.

## Spain — INE Tempus3 JSON API

- Publisher: Instituto Nacional de Estadística (INE).
- API documentation: [INE JSON API — series data](https://www.ine.es/dyngs/DAB/en/index.htm?cid=1103).
- Retrieval: public Tempus3 JSON endpoints; both data requests returned HTTP 200 and JSON content.

### CPI index — IPC251852

- Official series name: `National. Overall index. Index.`
- Published unit: index; classification/base: 2021 (IPC).
- Direct endpoint: [IPC251852 observations](https://servicios.ine.es/wstempus/js/EN/DATOS_SERIE/IPC251852?date=20000101:20251231&tip=AM).
- Coverage: January 2002–December 2025, 288 monthly final values.
- First and latest values: 69.530 and 119.942 index points.
- Stored as `cpi_all_items_2021_100`, with `index_base=2021=100`.

### Published annual-change rate — IPC251856

- Official series name: `National. Overall index. Annual change.`
- Published unit: rates; stored in percent.
- Direct endpoint: [IPC251856 observations](https://servicios.ine.es/wstempus/js/EN/DATOS_SERIE/IPC251856?date=20000101:20251231&tip=AM).
- Coverage: January 2000–December 2025, 312 monthly final values.
- First and latest published rates: 2.9% and 2.9%.
- Stored as `cpi_inflation_yoy_published_2021base`. This is the provider-published annual-change rate; it is not recalculated from the index.

**Coverage limitation:** these two selected INE series stop in December 2025. That does not establish that INE published no later CPI data; identifying the current 2026 series/table IDs remains a separate source-discovery task. The integrated data are not silently extended with a different series or base.

## Reproducible implementation

- Extractor: `scripts/prepare_uk_spain_national.py`.
- Probe configuration: `configs/official_api_sources.json`.
- Probe logic and content-type/date validation: `scripts/probe_public_apis.py`.
- Tests: `tests/test_uk_spain_extractor.py` and `tests/test_public_api_probe.py`.
- Normalized files: `data/processed/uk_national_observations.csv` and `data/processed/spain_national_observations.csv`.
- Both files use the common ten-column national-observation schema and are included by `src/heterosignal/national_source_adapters.py`.

The canonical annual WDI panel remains unchanged. These monthly national series are kept in the supplementary layer; CPI index points and published percentage rates are distinct measures and are not rebased, interpolated, or resampled.

## Project-level result after integration

- 13 countries, 15,993 observations and 63 series in `national_official_observations.csv`.
- Provenance graph: 19,690 nodes and 58,256 edges, including 19,108 numeric observation nodes.
- 66 files covered by the processed-data integrity manifest.
