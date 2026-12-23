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

## Validated observation pilots

### Netherlands (CBS StatLine)

- Monthly unemployment (table `80590ned`), HICP (`86144NED`) and CPI (`86141NED`) observations are extracted separately.
- Annual real GDP volume growth is extracted directly from CBS national accounts table `85865ENG`, field `GrossDomesticProduct_63` (production approach; 2000–2025).
- Raw monthly data: `data/processed/cbs_nld_monthly_raw.csv`.
- Raw annual GDP source data: `data/processed/cbs_nld_annual_gdp_raw.csv`.
- Annual aggregates and direct annual GDP: `data/processed/cbs_nld_annual_pilot.csv` (91 indicator-year rows).
- Source metadata: `data/processed/cbs_nld_pilot_metadata.json`.
- Extraction entry point: `scripts/extract_cbs_pilot.py`.
- CBS status labels are preserved where exposed by the table API; the 2025 GDP value is marked provisional.

### France (INSEE BDM)

The INSEE SDMX structures and exact series identifiers were inspected before
observation extraction. The selected IDBANKs are recorded in
`configs/official_indicator_candidates.json` under `validated_mappings.FRA`.

- ILO unemployment rate: quarterly, seasonally adjusted, total population,
  France (IDBANK `011818543`).
- Real GDP growth: quarterly series (IDBANK `011794844`) and a separate
  annual national-accounts series (IDBANK `011779995`). These frequencies are
  intentionally not collapsed into one series.
- HICP: monthly all-items index (IDBANK `011812231`) and monthly year-on-year
  rate (IDBANK `011812232`), using the 2025 reference base.
- Raw observations: `data/processed/insee_fr_monthly_quarterly_raw.csv`.
- Annual pilot: `data/processed/insee_fr_annual_pilot.csv`.
- Source metadata and coverage: `data/processed/insee_fr_pilot_metadata.json`.
- Extraction entry point: `scripts/extract_insee_pilot.py`.

The France pilot contains 870 raw observations across five validated series:
104 quarterly unemployment observations, 104 quarterly GDP observations, 26
annual GDP observations, 324 monthly HICP index observations (1999 is retained
only as the baseline for 2000 inflation), and 312 monthly HICP year-on-year
observations. No missing values were reported in these extracted series.
The annual output contains 130 rows for 2000–2025. It is not yet merged into
the canonical multi-country panel.

The annualisation rules are tested in `tests/test_insee_pilot.py`. Complete
calendar years are required for monthly and quarterly aggregates. HICP index
levels, monthly year-on-year rates, and inflation derived from annual mean
indices remain separate measures.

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


### Luxembourg (STATEC LUSTAT)

The STATEC SDMX-CSV extraction script and aggregation tests are implemented. The selected series are:

- Monthly seasonally adjusted unemployment rate: dataflow `DF_B3019`, key `C11.M`.
- Monthly all-items HICP index: `DSD_ECOICOP_PRIX@DF_E5400`, key `IND.IPCH.M.CP00.2015._Z`; the pilot uses the 2015 reference base and ECOICOP v1.
- Annual real GDP growth: `DF_E2102`, key `A.L24`; annual change in chain-linked volumes.

The extraction workflow completed and the raw and annual pilot files are committed under `data/processed/`. The workflow force-adds generated files because the processed-data directory is ignored by Git. The three series remain source-native and have not been merged into the canonical WDI panel.

The annualisation routine keeps monthly unemployment and HICP means separate from direct annual GDP growth, derives monthly year-on-year inflation from the HICP index, and records the number of monthly observations and completeness flags. Partial calendar years must not be treated as directly comparable with complete years. The HICP index level is not comparable to the French 2025-base index without rebasing; the monthly year-on-year rate is the more appropriate candidate for cross-country price comparison, subject to a definition check against WDI CPI inflation.

### Cross-provider harmonisation rules

The provider pilots are not automatically interchangeable with WDI merely because they share a label or percent unit. Before merging, retain the provider series and a separate canonical comparison field, and document:

- concept and population coverage (for example, ILO unemployment versus a national rate);
- price index concept (HICP versus CPI), all-items coverage and reference base;
- GDP measure (real volume growth, not nominal growth or contribution);
- source frequency and annual aggregation rule;
- seasonal adjustment, revision vintage, units and missing-period treatment.

Do not rebase or convert a series silently. Keep source-native values and metadata, and only create harmonised comparison variables when the transformation is explicit and tested.
