# Brazil IBGE SIDRA — historical IPCA index integration

## Source and series

- Provider: Brazilian Institute of Geography and Statistics (IBGE).
- Dataset: SIDRA table 1737, historical IPCA index.
- Variable: 2266, IPCA index number with reference base December 1993 = 100.
- Endpoint: https://apisidra.ibge.gov.br/values/t/1737/n1/all/v/2266/p/all
- Country: BRA.
- Output indicator: `ipca_index_1993_12`.
- Frequency: monthly.
- Unit: `index_points`.
- Explicit base: `1993-12-01`.

## Normalization

SIDRA returns a JSON array whose first object describes the fields. The adapter maps `D3C` (YYYYMM) to a month-start date and `V` to a numeric index level. The output follows the common HeteroSignal observation shape and retains provider, source URL, frequency, and index-base provenance.

This is an index level, **not** a monthly inflation rate. The adapter does not calculate inflation, rebase the series, or splice it with another CPI base. Missing periods and duplicate periods are validated rather than silently repaired.

## Reproduction

```bash
python -m pip install pandas requests
PYTHONPATH=src python scripts/extract_ibge_sidra_ipca.py
PYTHONPATH=src pytest tests/test_ibge_sidra.py
```

The CI workflow downloads the full history and uploads the raw SIDRA response, normalized CSV, and metadata as a workflow artifact. These generated data files are artifacts, not committed source files.

## Runtime validation

A GitHub Actions probe on 2026-12-25 received HTTP 200 from the official SIDRA endpoint for the latest 12 periods (12 observations), confirming the response schema and latest period. The full-history extraction is separately validated by the extraction step in CI.
