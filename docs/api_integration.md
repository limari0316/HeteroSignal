# Public statistical API integration

HeteroSignal uses a small transport client in `src/heterosignal/sdmx.py` for public SDMX and compatible OData endpoints.

## Scope

The client handles:
- HTTP GET with explicit content negotiation and provider-specific headers;
- CSV decoding into pandas DataFrames;
- JSON decoding;
- XML parsing for SDMX structure/data messages.

It deliberately does not guess provider-specific dataflow identifiers or dimension keys. Those belong in provider adapters and reviewed configuration.

## Documented discovery endpoints

`configs/official_api_sources.json` records four public discovery endpoints:
- INSEE BDM — SDMX 2.1 dataflow catalogue;
- STATEC LUSTAT — SDMX dataflow catalogue;
- National Bank of Belgium — SDMX REST v2 catalogue;
- Statistics Netherlands — StatLine OData service root.

The probe workflow checks HTTP reachability and records response metadata. A reachable endpoint is not yet a production data integration. Before ingestion, select relevant dataflows/tables, map dimensions and units, handle pagination and revisions, document licence/access conditions, and test the resulting observations against source metadata.

## Running locally

```bash
python scripts/probe_public_apis.py \
  --config configs/official_api_sources.json \
  --output data/processed/public_api_probe.metadata.json
```

The client is dependency-light and uses Python's standard HTTP/XML libraries plus pandas, already required by HeteroSignal.
