# National economic source registry

## Current operational snapshot — 2026-12-24

The latest committed text-ingestion metadata snapshot (retrieved 2026-12-24 15:54 UTC) records 464 unique publication records. Twenty-three of 24 configured RSS/Atom feeds returned records. Eleven national countries are represented (CAN, RUS, USA, AUS, GBR, DEU, FRA, ESP, NLD, ITA and SWE), alongside separate EMU regional records.

- Istat's RSS endpoint timed out in the runner and has been removed from active ingestion. Its SDMX service remains documented as an exploratory interface; the tested GDP dataflow queries returned no observations or timed out. No Istat observations have been added to the canonical panel.
- Banca d'Italia's official English press RSS returned 3 records, and INE's official novedades RSS returned 40 records after the parser correction.
- Statistics Sweden's official statistical-news RSS returned 10 Swedish-language records; a Swedish rule lexicon is now supported.
- Three of four Statistics Canada feeds returned records in this snapshot; the prices feed returned a transient HTTP 522 error. It remains configured for later retry.
- The 464-record snapshot includes four rule-based risk-direction matches (0.86%). These are screening flags, not measured NLP accuracy or evidence of economic risk prevalence.

## Scope

The registry in `data/source_registry/national_organization_registry.csv` contains **100 organization-level candidates across the project's 20-country panel (five per country)**. It is a discovery backlog, not a claim that 100 feeds are already operational.

The metadata file defines the statuses:

- `configured_rss`: an organization already represented by at least one endpoint in `configs/official_rss_sources.json`.
- `candidate_unverified`: the institution and its official domain are listed for discovery, but a concrete endpoint has not yet been checked.

The current registry covers 100 national organizations across 20 countries. Twelve national organizations currently have at least one configured RSS/Atom channel: Federal Reserve, Reserve Bank of Australia, Bank of Canada, Statistics Canada, Bank of Russia, ONS, Destatis, INSEE, INE, Statistics Netherlands (CBS), Bank of Italy and Statistics Sweden. Other registry entries remain discovery candidates or documented API providers; they are not counted as operational feeds until runtime validation. The ECB is a separate euro-area institution and is not counted among the 100 national organizations. Eurostat is a regional statistical provider and is also tracked separately.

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
- Sweden: Statistics Sweden's official statistical-news RSS feed (`https://www.scb.se/Feed/statistiknyheter/`); the Swedish lexicon is now supported, while feed runtime validation is pending.

These are documentation-verified interfaces, not successful HeteroSignal runtime tests. The Canada Atom feeds and Bank of Russia English RSS feeds have been added to the production RSS configuration and verified from the GitHub Actions runner. API interfaces remain separate from the RSS config; a generic SDMX/OData transport client and reachability probe are now implemented, while provider-specific dataflow/table adapters are still needed.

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

The RSS connector supports RSS 2.0 and Atom. A separate generic HTTP transport supports CSV, JSON, and XML responses from SDMX/OData-compatible statistical services; it does not yet normalize provider-specific SDMX dimensions or JSON-stat schemas.

## Current endpoint-discovery status (2026-12-23)

- 9 national organizations have documentation-backed API interfaces recorded.
- Istat is no longer active after repeated timeouts; the active configuration includes Statistics Canada, Bank of Russia, INE, INSEE, CBS, ONS, Destatis, Banca d’Italia, Statistics Sweden and other official providers. In the 2026-12-24 15:54 UTC snapshot, three of four Statistics Canada feeds succeeded (the prices feed returned HTTP 522), while all three Bank of Russia English feeds succeeded.
- Statistics Austria's open-data portal is documented, but its API route still needs adapter-specific selection. The subscription-gated STATcube API is not treated as a free endpoint.
- 0 of the newly documented API interfaces have yet been tested end-to-end by the HeteroSignal ingestion code.
- Three of four Statistics Canada feeds succeeded in the latest retrieval; the prices feed returned HTTP 522. All three Bank of Russia English feeds succeeded. Istat timed out and has been removed from active ingestion; its SDMX exploration is archived rather than pursued further.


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


### Runtime verification — 2026-12-23

The latest official-feed retrieval workflow completed successfully at the workflow level. It attempted 19 configured sources: 15 succeeded and four Istat topic feeds timed out. The successful sources included all four Statistics Canada Atom feeds and all three Bank of Russia English RSS feeds. The snapshot contains 284 unique documents after 13 duplicate source URLs were removed. Four documents (1.4%) matched at least one risk-direction phrase; no resilience-direction or mixed-evidence matches were recorded. These are rule activations, not measured precision/recall or a prevalence estimate.

The Python CI run passed 98 tests, and the integrated provenance graph build completed successfully with 3,444 nodes and 9,917 edges. See the workflow links in the repository Actions tab for the exact run history.


## Swedish-language expansion — 2026-12-24

Statistics Sweden's official monitoring page links a dedicated RSS feed for newly published statistical news: https://www.scb.se/Feed/statistiknyheter/. The feed is configured as a Swedish-language national source and returned 10 parsed records in the 2026-12-24 15:54 UTC GitHub Actions retrieval. A transparent Swedish rule lexicon has been added for inflation pressure, labour-market weakness and economic slowdown, with unit tests for positive and neutral examples. Official feed directory: https://www.scb.se/om-scb/nyheter-och-press/bevaka-nyheter/.
