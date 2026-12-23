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
