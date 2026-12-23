# National economic source registry

## Scope

The registry in `data/source_registry/national_organization_registry.csv` contains **100 organization-level candidates across the project's 20-country panel (five per country)**. It is a discovery backlog, not a claim that 100 feeds are already operational.

The metadata file defines the statuses:

- `configured_rss`: an organization already represented by at least one endpoint in `configs/official_rss_sources.json`.
- `candidate_unverified`: the institution and its official domain are listed for discovery, but a concrete endpoint has not yet been checked.

The current registry therefore has 4 national organizations already represented in the RSS configuration (Federal Reserve, Reserve Bank of Australia, Istat, Bank of Canada) and 96 candidates awaiting endpoint discovery. The ECB is a separate euro-area institution and is not counted among the 100 national organizations. Eurostat is a regional statistical provider and is also tracked separately.

## Why organization count is not feed count

Keep these quantities separate in all reports:

1. **Organizations** — distinct institutions publishing information.
2. **Endpoints** — RSS/Atom feeds, APIs, SDMX dataflows, or structured publication pages.
3. **Documents/records** — individual releases, bulletins, or data updates retrieved.
4. **Country coverage** — countries represented by retrieved records, not merely by candidate rows.

Several feeds can belong to one institution, and one API can expose many datasets. Neither should inflate the organization count.

## Verification workflow

For every candidate, record the exact endpoint and test it before activation:

1. Open the institution's official domain and locate its data, publications, newsroom, RSS, or API documentation.
2. Prefer machine-readable RSS/Atom, REST, SDMX, JSON-stat, CSV, or XLSX endpoints.
3. Store the exact endpoint, format, language, topic coverage, update cadence, access constraints, and date checked.
4. Make a small test request and validate response format, dates, title/summary fields, pagination, and rate limits.
5. Assign a status such as `verified_rss`, `verified_api`, `verified_page`, `blocked`, or `unavailable`. Do not add a candidate to the production RSS config unless the endpoint is an actual compatible feed.
6. Where no feed exists, use a dedicated API or publication-page adapter. Do not force non-RSS sources through the RSS parser.

## Documentation-backed national endpoints discovered

The detailed machine-readable inventory is in `data/source_registry/documented_endpoints.csv`. This pass identified documented API or feed access for:

- United Kingdom: ONS REST API (beta; open, no API key stated).
- Spain: INE JSON API (covers INEbase; query route selection remains).
- Australia: ABS SDMX REST API (beta; XML/JSON/CSV).
- Sweden: Statistics Sweden open-data API (free; documented rate and table-size limits).
- Canada: four exact Atom feeds (economic accounts, labour, international trade, prices) plus the Web Data Service API.
- Germany: Destatis GENESIS REST/JSON API (POST; credentials/token required).
- South Korea: KOSIS Open API (JSON/SDMX/XML/XLS; registration required).
- Japan: e-Stat API v3.0 (XML/JSON/CSV; registration and application ID required).
- Singapore: SingStat Developer API (JSON/CSV table endpoints).
- Austria: machine-readable open-data portal; the separate STATcube API requires a subscription.

These are documentation-verified interfaces, not successful HeteroSignal runtime tests. The Canada Atom feeds have been added to the production RSS configuration so the scheduled GitHub Actions retrieval can test actual runner access. The API interfaces remain outside the RSS config and need dedicated adapters.

## Verified technical starting points

- Bank of Canada documents RSS feeds for announcements, news, press releases, publications, and research: https://www.bankofcanada.ca/rss-feeds/
- Reserve Bank of Australia publishes an RSS directory covering media releases, speeches, Bulletin, Financial Stability Review, and monetary-policy statements: https://www.rba.gov.au/rss/
- ECB provides RSS feeds for press releases, statistical releases, publications, and working papers: https://www.ecb.europa.eu/home/html/rss.ro.html
- Eurostat provides free REST APIs, including Statistics, SDMX 2.1/3.0, and Catalogue: https://ec.europa.eu/eurostat/web/user-guides/data-browser/api-data-access/api-introduction
- Eurostat's catalogue RSS reports dataset and code-list changes; it is a metadata-update feed, not a general economic-news feed: https://ec.europa.eu/eurostat/api/dissemination/catalogue/rss/en/statistics-update.rss

## Next implementation stages

1. Validate official domains and endpoints for all 96 candidates in country batches.
2. Prioritise national statistical offices and central banks, then labour, finance, trade, and economic research institutions.
3. Add source-specific adapters for APIs and structured publication pages.
4. Add automated source health checks and a country/topic coverage report.
5. Only after endpoint validation, increase the active source configuration and rerun ingestion/CI.

The current RSS connector supports RSS 2.0 and Atom. It does not yet implement a generic adapter framework for SDMX, JSON-stat, or arbitrary publication pages.

## Current endpoint-discovery status (2026-12-23)

- 9 national organizations have documentation-backed API interfaces recorded.
- 1 national organization (Statistics Canada) has exact official Atom feed URLs recorded and those feeds have been added to the RSS configuration for a live runner test.
- Statistics Austria's open-data portal is documented, but its API route still needs adapter-specific selection. The subscription-gated STATcube API is not treated as a free endpoint.
- 0 of the newly documented API interfaces have yet been tested end-to-end by the HeteroSignal ingestion code.
- The 4 newly configured Statistics Canada feeds are individually error-isolated by the RSS retrieval script; inspect `official_economic_text_signals.metadata.json` after the workflow completes to see which feeds succeeded.


## Second endpoint-discovery batch (2026-12-23)

The following institutions now have documentation-backed access methods recorded in `data/source_registry/documented_endpoints.csv`:

- **France — INSEE:** Melodi REST API for the statistical catalogue, BDM SDMX 2.1 REST for time series, and a documented RSS feed for BDM data updates. Melodi is free without subscription, with a documented limit of 30 requests per minute. The RSS is a data-update feed, not a general press/news feed.
- **France — Banque de France:** public statistical database with query, metadata and export features; a stable machine endpoint still needs discovery.
- **Belgium — Statbel:** open-data catalogue with DCAT metadata and downloadable machine-readable datasets. A general API URL is not assumed.
- **Belgium — National Bank of Belgium:** NBB.Stat .Stat REST API with SDMX outputs; dataflow identifiers and query dimensions must be selected.
- **Netherlands — Statistics Netherlands (CBS):** StatLine OData API, catalog and bulk feed. Standard API requests are limited to 10,000 cells; the bulk feed is intended for larger retrieval.
- **Netherlands — De Nederlandsche Bank:** official RSS directory for news/publications and a separate statistics API. Statistics API access requires My DNB registration; exact feed links still need extraction.
- **Luxembourg — STATEC:** LUSTAT REST API based on SDMX; the official Open Data portal documents a dataflow listing request and CSV data retrieval.
- **Luxembourg — Central Bank of Luxembourg:** official RSS directory identified; individual feed URLs still need to be extracted before activation.
- **Russia — Bank of Russia:** official RSS v2.0 directory lists English press, news and events feeds, plus a separate statistical time-series API.
- **Russia — Rosstat:** official open-data catalogue with more than 1,600 datasets and a downloadable CSV register; no generic API is claimed.

### New active RSS candidates

Three Bank of Russia English RSS feeds were added to the production RSS configuration:

- `https://www.cbr.ru/rss/EngRssPress`
- `https://www.cbr.ru/rss/EngRssNews`
- `https://www.cbr.ru/rss/engeventrss`

They are documented official RSS v2.0 endpoints, but their success from the GitHub Actions runner remains pending until the retrieval workflow finishes. Russian-language feeds are not enabled because the current text-signal lexicons do not support Russian.

### Current limitations

Documentation verification does not mean end-to-end ingestion success. Newly found APIs require endpoint-specific query selection, credentials where applicable, pagination, schema normalization, and tests. Do not count an API directory or open-data landing page as a functioning feed. Preserve access constraints and source licences in the registry.
