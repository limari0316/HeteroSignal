# Public statistical API integration

HeteroSignal uses `src/heterosignal/sdmx.py` for HTTP transport and
`src/heterosignal/statistical_adapters.py` for provider-catalogue parsing and
canonical observation mapping.

## Implemented foundation

- HTTP GET with explicit content negotiation and provider-specific headers.
- CSV, JSON and XML decoding.
- SDMX-ML dataflow catalogue extraction (dataflow ID, agency, version, label).
- CBS ODataCatalog table extraction (identifier, title, description, API URL).
- Canonical long-format observation mapping with country, indicator, date, value,
  unit, source, source series ID, frequency, period, status, source URL, raw
  dimensions and retrieval timestamp.
- Missing/suppressed values remain null; invalid non-empty numeric values raise
  an error. No silent zero-filling or unit conversion is performed.

## Provider discovery endpoints

- INSEE BDM — SDMX 2.1 dataflow catalogue.
- STATEC LUSTAT — SDMX dataflow catalogue.
- National Bank of Belgium — SDMX REST v2 structure/dataflow catalogue (HTTP 200
  confirmed for the configured quarterly national-accounts dataflow).
- Statistics Netherlands — StatLine ODataCatalog table catalogue.

The endpoint probe confirms all four configured services are reachable (HTTP 200).
A separate catalogue-discovery workflow now downloads their catalogue metadata,
selects candidate macroeconomic tables/dataflows, and records the result. This is
still catalogue discovery, not production observation ingestion. Reachability is
not proof of production ingestion. Provider-specific dataset and
series selection, query keys, pagination, unit harmonisation, revision handling,
licence review and reconciliation against provider metadata remain required.

## Canonical observation contract

The adapter returns one row per provider observation. The existing core columns
(`country`, `indicator`, `date`, `value`, `unit`, `source`) remain available
for compatibility with HeteroSignal's existing transformation layer. Additional
provenance columns preserve provider-specific context.

## Catalogue discovery

Run `python scripts/discover_official_catalogues.py --config configs/official_api_sources.json --output data/processed/official_api_catalogues.json`.
The script searches official catalogue labels for GDP, prices, inflation, labour,
trade and related terms. Matches are candidates only; they require manual review
before indicator mapping and data extraction.

## Running the endpoint probe

```bash
python scripts/probe_public_apis.py \
  --config configs/official_api_sources.json \
  --output data/processed/public_api_probe.metadata.json
```
