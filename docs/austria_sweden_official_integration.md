# Austria and Sweden — official national data integration

## Status

**Integrated on 2026-12-26.** The national-data workflow completed successfully in [GitHub Actions run 51864221614](https://github.com/limari0316/HeteroSignal/actions/runs/51864221614). The integration test suite reported 210 passed and 2 skipped.

The two countries contribute 2,606 observations across 13 series:

| Country | Observations | Series | Coverage |
|---|---:|---:|---|
| Austria (AUT) | 246 | 6 | Monthly CPI indices and published changes on 2020=100 and 2025=100 bases |
| Sweden (SWE) | 2,360 | 7 | CPI shadow/fixed indices and changes; LFS unemployment; quarterly real GDP and YoY growth |

## Austria — Statistics Austria Open Data Portal

Publisher: Statistics Austria. The integration uses the official machine-readable Open Data Portal CSV datasets, not the separate subscription-only STATcube API.

### Source files

- [VPI 2020 base, COICOP 2018](https://data.statistik.gv.at/data/OGD_vpi20c18_VPI_2020COICOP18_1.csv)
- [VPI 2025 base, COICOP 2018](https://data.statistik.gv.at/data/OGD_vpi25c18_VPI_2025COICOP18_1.csv)
- [2020-base dataset metadata](https://data.statistik.gv.at/web/meta.jsp?dataset=OGD_vpi20c18_VPI_2020COICOP18_1)

Both files use semicolon-separated CSV and decimal commas. The parser selects the COICOP 2018 all-items category `VPICOICOP18-0`, reads the month code from `C-VPIZR-0`, and maps the official columns as follows:

- `F-VPIMZBM`: monthly index level.
- `F-VPIPZVM`: percentage change compared with the previous month.
- `F-VPIPZVJM`: percentage change compared with the same month of the previous year.

### Preserved series

- 2020=100 base: 71 monthly observations from January 2021 through November 2026.
- 2025=100 base: 11 monthly observations from January through November 2026.
- Each base has a separate index-level series and separate published month-on-month and year-on-year percentage-change series: six series and 246 observations in total.

The 2020 and 2025 bases are not spliced, rebased or treated as one continuous index. Both are retained because the portal publishes the two measurement bases over overlapping 2026 periods.

## Sweden — Statistics Sweden (SCB) PxWebApi v2

Publisher: Statistics Sweden. The integration uses the official PxWebApi v2 JSON-stat2 interface:

`https://api.scb.se/OV0104/v2beta/api/v2`

Metadata is retrieved without `defaultSelection=true` so the full time dimension is available. Data requests select the required official dimension codes and are split into bounded period batches; the extractor verifies that the returned period codes match the requested codes, retries transient connection failures and rejects duplicate dates.

### CPI — table TAB6596

- [Official CPI table](https://statistikdatabasen2.scb.se/en/table/TAB6596), updated 11 December 2026.
- Coverage in the table: January 1980–November 2026.
- The fixed index (2020=100) is available in this table from January 2026: 11 observations.
- The shadow index (2020=100) is the continuous historical series: 563 observations, January 1980–November 2026.
- Published annual changes: 551 observations, January 1981–November 2026.
- Published monthly changes: 562 observations, February 1980–November 2026.

SCB explains that annual and monthly changes are calculated from the shadow index. The fixed CPI totals are normally used for legal and contractual index-linking; shadow index numbers may differ in some months due to adjustments to the underlying price data/methods. The project therefore preserves the fixed and shadow index series separately. Annual and monthly changes are stored in percent; although the table's generic unit metadata says "index", the SCB CPI news release reports the November 2026 annual inflation rate as 1.9% and the monthly change as 0.6%, matching the table's published change values.

### Labour Force Survey — table TAB6387

- Official table: [Population aged 15–74 by labour status, type of data, sex and age](https://statistikdatabasen2.scb.se/en/table/TAB6387).
- Selected dimensions: unemployment rate (percent), seasonally adjusted (not smoothed), total sex, ages 15–74.
- Coverage: January 2001–November 2026, 311 monthly observations.
- The source notes that the 2001–2020 linked series has no margins of error and unavailable estimates are marked as missing. The selected national total series has no missing periods in the integrated range.

### Quarterly GDP — table TAB3102

- Official table: [GDP by expenditure and use](https://statistikdatabasen2.scb.se/en/table/TAB3102).
- Selected series: GDP at market prices, constant prices with reference year 2025, SEK million; not seasonally adjusted.
- Real GDP level: 183 quarterly observations, Q1 1981–Q3 2026.
- Published change in volume compared with the corresponding quarter of the previous year: 179 quarterly observations, Q1 1982–Q3 2026, percent; not seasonally adjusted.

The first four real-GDP level periods and the earliest year-on-year comparison periods are not available in the selected series. They are not imputed or extrapolated.

## Reproducible implementation

- Extractor: `scripts/prepare_austria_sweden_national.py`.
- API discovery/probe configuration: `configs/official_api_sources.json`.
- Probe parser for Statistics Austria's all-items CSV: `scripts/probe_public_apis.py`.
- Tests: `tests/test_austria_sweden_extractor.py` and `tests/test_public_api_probe.py`.
- Normalized files: `data/processed/austria_national_observations.csv` and `data/processed/sweden_national_observations.csv`.
- Both files use the common ten-column national-observation schema and are included by `src/heterosignal/national_source_adapters.py`.

## Project-level result after integration

- 20 countries, 22,288 observations and 91 series in `national_official_observations.csv` (snapshot 2026-12-27; later integrations supersede the original Austria/Sweden batch).
- Provenance graph: 26,012 nodes and 77,141 edges, including 25,403 numeric observation nodes.
- 72 files covered by the processed-data integrity manifest.
