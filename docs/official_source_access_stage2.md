# Stage 2 — Endpoint accessibility and integration feasibility

Checked: 2026-12-25
Scope: first-pass public endpoint checks and access constraints for the 20-country panel. This is not a full GitHub Actions/runtime integration test. A web fetch that can display an endpoint is evidence of reachability from the research environment only; it does not prove that the endpoint returns the required observations to the project runner.

## Result codes

- **Existing / preserve** — a project dataset or integration already exists; do not rebuild during this stage.
- **Docs confirmed** — official documentation confirms the interface, but a provider-specific data request is still required.
- **Reachable at root** — the base endpoint or portal could be opened during this check; table/series-level tests remain.
- **Credential / access gate** — credentials, registration, subscription, or user authentication is needed or likely.
- **Blocked / uncertain** — browser probe failed or no stable machine endpoint is confirmed; do not label the provider itself down based on this alone.

## Country status

| ISO-3 | Provider / endpoint | Stage 2 result | Next technical action |
|---|---|---|---|
| GBR | ONS current MM23 CSV https://www.ons.gov.uk/file?uri=%2Feconomy%2Finflationandpriceindices%2Fdatasets%2Fconsumerpriceindices%2Fcurrent%2Fmm23.csv | HTTP 200; CSV; 4,054 columns; selected CPI all-items CDID D7BT; 467 complete monthly observations, 1988-01 to 2026-11. The older cpih01 beta API is stale through 2026-01 and was not used. | CPI source integrated; next test official ONS GDP and labour series. |
| ITA | Istat SDMX | Prior exploration returned no observations / timeout; do not repeat. Banca d'Italia RSS already configured. | Keep Istat out of repeat work; identify an alternative official MEF/MIMIT/labour dataset only if it fills a missing topic. |
| ESP | INE Tempus3 JSON API series IPC251852 and IPC251856 | HTTP 200 JSON; national all-items CPI index base 2021=100 (288 complete months, 2002-01 to 2025-12) and published annual-change rate (312 complete months, 2000-01 to 2025-12); final values, no gaps or duplicate dates. | CPI source integrated; exact series stop in 2025-12, so identify current 2026 series and then select GDP/labour tables. |
| BEL | NBB REST v2 / Statbel Open Data | Existing NBB GDP and Statbel unemployment/CPI pilots; preserve. | Do not rerun extraction. Check workflow/manifest integrity only; explore missing federal topics separately. |
| AUT | Statistics Austria OGD VPI COICOP 2018 CSVs | Both 2020=100 and 2025=100 files returned HTTP 200; selected all-items code VPICOICOP18-0. The 2020-base file has 71 complete months (2021-01–2026-11); the 2025-base file has 11 complete months (2026-01–2026-11). | CPI integrated as six separate index/change series; bases are not spliced. STATcube subscription API remains excluded. |
| FRA | INSEE Melodi/BDM | Existing numeric pilots and mappings validated 2026-12-23; preserve. | No repeat extraction. Discover only missing topics from Banque de France/DARES/France Travail. |
| USA | BLS monthly dataset; Federal Reserve RSS | Existing BLS numeric dataset and Fed RSS; preserve. BLS RSS had prior runner HTTP 403. | Do not re-add BLS RSS; check missing BEA/Census data only if needed. |
| AUS | ABS SDMX REST https://data.api.abs.gov.au/rest/ | Official docs confirm base URL and XML/JSON/CSV formats; root was not fully inspected in this check. | Make a small SDMX dataflow/series request and verify runner response, pagination and formats. |
| RUS | Bank of Russia statistical API and English RSS | Official API and feeds are documented; RSS integration already exists. API series request not yet runtime-validated in this pass. | Select one public statistical series and test request schema; keep RSS unchanged. |
| LUX | STATEC LUSTAT REST SDMX | Existing GDP/unemployment/HICP pilots; preserve. | No repeat extraction. Only validate outstanding missing topics and BCL RSS exact channel URLs. |
| DEU | Destatis GENESIS REST API | Official Swagger/API documented; token/login required. | Determine whether a project-owned token can be stored as GitHub Actions secret; otherwise use open downloadable Destatis tables. |
| NLD | CBS OData | Existing CBS GDP/unemployment/HICP/CPI pilots and RSS; preserve. DNB API requires My DNB registration/subscription. | No repeat CBS extraction. DNB API is gated; use public DNB RSS feeds for news if needed. |
| SWE | SCB PxWebApi v2 tables TAB6596, TAB6387 and TAB3102 | Metadata and selected JSON-stat2 data requests returned HTTP 200. CPI: shadow index 563 months, fixed index 11 months, annual change 551 and monthly change 562; LFS unemployment SA 311 months; quarterly real GDP 183 and YoY growth 179. No missing periods within integrated ranges. | Seven series integrated. Full time dimensions are requested without defaultSelection; data queries are validated in 100-period batches. |
| CHE | FSO STAT-TAB PxWeb API https://www.pxweb.bfs.admin.ch/api/v1/en | Root endpoint returned a response to web fetch; official guide confirms table-specific POST JSON queries and JSON-stat response. | Discover tables and test one indicator query; table-specific paths are mandatory. |
| CAN | Statistics Canada WDS/SDMX + Atom feeds | Official WDS/API documented; RSS feeds are already configured. Prices feed has a prior intermittent failure. | Test WDS against a chosen table; recheck the prices feed only as part of normal feed-health monitoring. |
| JPN | e-Stat API v3.0 | Official API documented; application ID required. | Obtain/confirm API ID availability for automated use; test one table after credentials are available. |
| KOR | KOSIS Open API | Official API documented; registration/authentication is an access gate. Prior official support response indicates foreign-user membership authentication difficulty. | Do not build an adapter dependent on a credential the project cannot obtain; test official CSV/XLS exports or another official open-data interface. |
| IND | RBI DBIE https://data.rbi.org.in/ | Public portal reachable; RBI confirms time-series downloads in reusable formats. This check does not establish a stable public API. RBI's 2024-25 annual report described machine-readable API dissemination as advanced-stage development. | Use reproducible official downloads only if a stable file URL can be identified; inspect MoSPI open data for API/CSV alternatives. |
| BRA | BCB SGS OData https://www3.bcb.gov.br/sgspub/rest/odata | Official 9 Dec 2026 notice says OData service became available 15 Dec 2026 and legacy SOAP is to be disabled 15 Jan 2027. Direct root was not accessible through the web fetcher; this is not proof of provider outage. | Test Swagger/OpenAPI and a sample series from the GitHub runner. Prioritise this before SOAP retirement. |
| SGP | SingStat Developer API | Official developer API and table catalogue documented; exact table endpoint and access conditions still need a sample request. | Select GDP/CPI/labour/trade table IDs and test JSON/CSV response, pagination and request limits. |

## Key conclusions

1. The repository already contains national numeric pilots for FRA, BEL, NLD and LUX, plus a separate US BLS monthly dataset. Those are preservation items, not new extraction tasks.
2. Documentation availability and endpoint reachability are not equivalent to a working scheduled ingestion. Most remaining providers still need a real table/series request from GitHub Actions.
3. Authentication/access risks are material for DEU (GENESIS token), JPN (e-Stat application ID), KOR (KOSIS registration), and DNB in NLD (My DNB registration/subscription). Austria's STATcube API is subscription-based; use the free open-data portal instead.
4. India DBIE is a public data portal with downloadable reusable time series; do not call it a public API until a stable machine endpoint is confirmed.
5. Brazil's SGS migration is time-critical: build against OData, not the legacy SOAP service, before 2027-01-15.
6. Italy's Istat SDMX exploration is closed as requested; avoid repeating it. WDI remains the national macro baseline unless a distinct reliable alternative is identified.
7. The current stage is an accessibility and feasibility assessment, not an all-country successful runtime test.

## Official evidence consulted

- Switzerland FSO PxWeb API guide: https://dam-api.bfs.admin.ch/hub/api/dam/assets/orderNr%3Ado-e-00.00-PXWEB-01/master
- RBI DBIE portal: https://data.rbi.org.in/ ; RBI public statement on reusable time-series downloads: https://www.rbi.org.in/scripts/aboutusdisplay.aspx/AboutUsDisplay.aspx?pg=AllPublications.htm
- RBI 2024-25 annual report on API dissemination status: https://www.rbi.org.in/Scripts/AnnualReportPublications.aspx?Id=1440
- Brazil Central Bank Communicado 46.468 (9 Dec 2026): https://www.bcb.gov.br/estabilidadefinanceira/exibenormativo?numero=46468&tipo=Comunicado
- ONS API base: https://api.beta.ons.gov.uk/v1
- Existing endpoint documentation: `data/source_registry/documented_endpoints.csv`

## Exit criteria before Stage 3

For every source intended for extraction, obtain a successful provider-specific request from the same execution environment used by the project, record HTTP status/content type/response sample, confirm a valid time series/table identifier, and capture auth/rate-limit requirements. Only then proceed to bulk observation extraction.
