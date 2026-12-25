# Stage 1 — Official-source inventory (20-country panel)

Status: first-pass inventory, 2026-12-25. This document separates existing project integrations from discovery candidates. A documented API or portal is not considered runtime-verified until a provider-specific request has been tested by HeteroSignal.

## Coverage rules

- Keep all 20 countries in the panel.
- Do not repeat work for national datasets already extracted and tested.
- Keep the World Bank WDI panel as the common cross-country baseline; it is not a substitute for national-source coverage.
- Keep RSS/news ingestion separate from numeric macroeconomic observations.
- Do not count a directory, landing page, or API documentation page as a functioning integration.
- Preserve national concepts, frequencies, units, seasonal adjustment, provisional status, and vintages. Do not silently replace WDI observations.

## Country-by-country inventory

| ISO-3 | Country | Already present in HeteroSignal | First-stage gaps / candidates |
|---|---|---|---|
| GBR | United Kingdom | ONS release-calendar RSS; current MM23 CPI CSV extracted and integrated (467 monthly observations, 1988-01 to 2026-11) | Preserve the CPI pilot; next select ONS GDP and labour series, then discover Bank of England, HM Treasury, DBT and OBR endpoints. |
| ITA | Italy | Banca d'Italia English press RSS; WDI baseline | Istat SDMX exploration yielded no observations and timed out; do not repeat that exploration. Discover MEF, MIMIT and Labour Ministry sources. Use WDI for national macro baseline unless a distinct reliable national source is found. |
| ESP | Spain | INE novedades RSS; Tempus3 CPI index and annual-change series integrated (600 monthly observations across two series, through 2025-12) | Preserve the CPI pilot; identify newer 2026 series and select INE GDP/labour data, then discover Banco de España, Economy Ministry, SEPE and Labour Ministry endpoints. |
| BEL | Belgium | NBB GDP pilot; Statbel unemployment and CPI datasets; NBB/Statbel documented interfaces | Preserve existing datasets. Discover Federal Public Service Economy, Federal Planning Bureau and Finance endpoints only for missing topics. |
| AUT | Austria | Statistics Austria VPI COICOP 2018 CSVs integrated: 2020=100 and 2025=100 bases, 246 observations across six series | Preserve both CPI bases separately; next select free GDP and labour datasets. Discover OeNB, Finance Ministry, AMS and WIFO endpoints. |
| FRA | France | INSEE annual GDP/unemployment/HICP pilots; INSEE RSS; INSEE APIs documented | Preserve existing pilots. Discover Banque de France stable data endpoints, Treasury, DARES and France Travail sources for missing topics. |
| USA | United States | BLS monthly CPI, unemployment and payroll dataset; Federal Reserve RSS; WDI baseline | Preserve BLS and Fed integrations. Identify any missing BEA, Census and Treasury datasets; BLS RSS remains excluded after runner HTTP 403. |
| AUS | Australia | RBA RSS; ABS SDMX API documented | Select ABS national-accounts, CPI, labour and trade dataflows and validate; discover Treasury, Jobs and Skills Australia and Productivity Commission sources. |
| RUS | Russia | Bank of Russia English RSS feeds and statistical API documented; WDI baseline | Validate/select Bank of Russia statistical series; discover Rosstat downloadable datasets and Ministry of Economic Development, Finance and Rostrud sources. |
| LUX | Luxembourg | STATEC GDP, unemployment and HICP national pilots; STATEC SDMX interface documented | Preserve existing pilots. Discover exact BCL RSS channel URLs and Finance, Economy Ministry and ADEM sources for missing topics. |
| DEU | Germany | Destatis RSS; GENESIS API documented (credentials/token required) | Select GENESIS datasets and determine credential feasibility; discover Bundesbank, Finance Ministry, Federal Employment Agency and ifo sources. |
| NLD | Netherlands | CBS GDP, unemployment, HICP and CPI pilots; CBS RSS; CBS OData documented | Preserve existing pilots. Discover exact DNB RSS channels and assess DNB statistics API access; discover CPB, Finance Ministry and UWV sources for missing topics. |
| SWE | Sweden | SCB PxWebApi v2 CPI, LFS and quarterly GDP integrated: 2,360 observations across seven series; Swedish-language RSS/lexicon retained | Preserve shadow/fixed CPI distinction and native frequencies; next select additional GDP, trade and labour series. Discover Riksbank, NIER, Public Employment Service and Finance Ministry endpoints. |
| CHE | Switzerland | No national numeric pilot or national RSS integration recorded in the current inventory | FSO STAT-TAB PxWeb API identified as a strong official candidate; validate table-specific API queries. Discover SNB, SECO, Federal Finance Department and KOF sources. |
| CAN | Canada | Statistics Canada Atom feeds and WDS/SDMX API; Bank of Canada RSS | Preserve current feeds. Select StatCan national datasets; check the intermittent prices-feed failure. Discover Finance Canada, ESDC and CMHC sources for missing topics. |
| JPN | Japan | e-Stat API v3.0 documented; registration/application ID required | Select e-Stat tables and resolve API access; discover Bank of Japan, Cabinet Office, Finance Ministry and METI sources. |
| KOR | South Korea | KOSIS API documented; registration required | Confirm practical API registration/access before planning adapter work; an official KOSIS support response dated 2026-12-17 says foreign nationals cannot currently complete membership authentication. Identify an official alternative/export route. Discover BOK, MOEF, KDI and MOEL sources. |
| IND | India | WDI baseline; RBI Database on Indian Economy (DBIE) public portal identified | Identify machine-readable access and stable download/API routes for MoSPI and RBI. RBI documentation describes DBIE downloads; API-based machine-readable transmission was described as still in advanced development in its 2024–25 annual report. Discover Finance, Commerce and Labour Ministry datasets. |
| BRA | Brazil | WDI baseline; national-source API candidates in registry | IBGE/SIDRA and IPEA data routes still need exact table/API selection. Brazil's Central Bank announced a new SGS OData service at https://www3.bcb.gov.br/sgspub/rest/odata with Swagger docs at https://www3.bcb.gov.br/sgspub/rest/odata-docs, available from 2026-12-15; validate this current interface rather than relying on the legacy SOAP service scheduled for deactivation 2027-01-15. Discover Finance and MDIC sources. |
| SGP | Singapore | SingStat Developer API documented | Select exact GDP, CPI, labour and trade table resources and test retrieval. Official API documentation describes JSON retrieval and a 100-calls/minute/IP limit. Discover MAS, MTI, MOM and MOF publication/data endpoints. |

## Newly identified official discovery leads

- Switzerland: FSO STAT-TAB provides a PxWeb API; table-specific endpoints and JSON queries are required. Documentation: https://dam-api.bfs.admin.ch/hub/api/dam/assets/orderNr%3Ado-e-00.00-PXWEB-01/master
- India: RBI DBIE is the current public portal for historical and current economic time series. The portal supports reusable downloads; do not describe it as a fully available public API until the API route is confirmed. https://data.rbi.org.in/
- Brazil: Central Bank SGS OData endpoint and Swagger documentation are published at https://www3.bcb.gov.br/sgspub/rest/odata and https://www3.bcb.gov.br/sgspub/rest/odata-docs. The transition away from legacy SOAP is time-sensitive.
- Singapore: SingStat Developer API provides JSON retrieval; resource IDs should be discovered by topic/table, then queried with provider metadata preserved. https://www.tablebuilder.singstat.gov.sg/view-api/for-developers
- South Korea: KOSIS is technically documented, but registration is a material access risk for a foreign individual user. Confirm an alternative before committing implementation effort.

## Stage 1 exit criteria

For each remaining candidate, record: official institution, exact endpoint/table/API, data topics, format, language, authentication and rate limits, licence/terms, expected frequency, historical coverage, update cadence, and date checked. Mark each item as existing integration, documentation-backed candidate, access-constrained, or not yet found. Runtime verification and observation extraction belong to Stage 2 and Stage 3, not this inventory stage.

## Sources and evidence

The existing repository inventory is in `data/source_registry/national_organization_registry.csv` and `data/source_registry/documented_endpoints.csv`. The current numeric national pilot scope is documented in `docs/national_series_admission_matrix.md`. This stage adds discovery leads from official provider documentation; those leads are not yet runtime-verified.
