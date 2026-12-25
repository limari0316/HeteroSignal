# Swiss FSO CPI integration

## Source and coverage

HeteroSignal ingests the Swiss Federal Statistical Office (FSO) CPI indexation
workbook, which publishes monthly and annual index values on multiple historical
index bases. The source is updated monthly and the November 2026 release covers
observations through 30 November 2026.

- Provider: Swiss Federal Statistical Office
- Dataset: CPI, global index on all index bases (indexation tables)
- Download: https://dam-api.bfs.admin.ch/hub/api/dam/assets/37071044/master
- Dataset page: https://statistik.admin.ch/en/asset/37071045
- Licence: FSO Open Use (OPEN-BY); attribute the Federal Statistical Office.
- Raw workbook: `data/processed/swiss_fso_cpi_all_bases_source.xlsx` (CI artifact)
- Long-form normalized tables: `swiss_fso_cpi_monthly_long.csv` and
  `swiss_fso_cpi_annual_long.csv` (CI artifacts).

## Integration contract

The source workbook contains several index bases. Values from different bases
must not be averaged, stitched, or treated as one continuous time series.
The normalized long tables therefore retain `index_base` as a dimension.

For compatibility with HeteroSignal's common numeric observation interface,
the integration adapter selects one monthly base at a time. The default is
December 2020 = 100, producing:

- `country`: ISO-3 code `CHE`
- `indicator`: `cpi_index_2020_12`
- `date`: monthly observation date
- `value`: CPI index points
- `unit`: `index_points`
- `source`: Swiss Federal Statistical Office
- `index_base`, `frequency`, `source_url`: retained provenance fields

The selected series is written to
`data/processed/swiss_fso_cpi_monthly_integrated.csv`. It can be passed to
`build_integrated_features` after combining with other monthly observations.
It is intentionally not appended to `international_indicators.csv`, which is
the annual WDI panel, and it must not be relabelled as an inflation rate.

## Reproduction

```bash
python scripts/normalize_swiss_fso_cpi.py
python scripts/integrate_swiss_fso_cpi.py
pytest tests/test_swiss_fso.py
```

The CI workflow downloads the current workbook, normalizes both frequencies,
builds the selected-base monthly integration extract, and uploads all outputs
as a workflow artifact. The raw workbook and derived CSVs are not committed as
source files by this workflow; the reproducible transformation is committed.
