# Stage 3 — Data extraction queue and first extraction decisions

Status: extraction preparation and source selection, 2026-12-25. No new national observation CSV is declared complete in this commit. Existing national pilots are intentionally excluded from re-extraction.

## Extraction policy

- Extract only after a provider-specific request or downloadable file has been identified.
- Keep source-native observations and metadata; do not overwrite or merge into the WDI baseline until frequency, unit, concept, seasonal adjustment and reference period are harmonised.
- Store raw response/probe separately from the normalized dataset.
- A source that requires an API key cannot be treated as an unattended public integration until credentials are provisioned as GitHub Actions secrets.
- Record failed probes as access/transport failures, not as evidence that the statistical provider is offline.

## First extraction batch — approved candidates

| Country | Source | First dataset to target | Extraction route | Gate / status |
|---|---|---|---|---|
| CHE | Swiss Federal Statistical Office | CPI global index across all index bases, monthly, 1914 onward | Official XLSX download: https://dam-api.bfs.admin.ch/hub/api/dam/assets/orderNr:cc-e-05.02.08/master | Public OPEN-BY; direct download and workbook parsing still need runner validation. Do not mix index bases as one continuous index series. |
| BRA | Central Bank of Brazil SGS | One or more high-priority public time series (first select GDP/price/interest series IDs from the new OData catalogue) | OData: https://www3.bcb.gov.br/sgspub/rest/odata ; Swagger: https://www3.bcb.gov.br/sgspub/rest/odata-docs | New OData service announced for 2026-12-15; sample series query and schema validation required. SOAP retirement date 2027-01-15 makes this time-critical. |
| AUS | Australian Bureau of Statistics | CPI, Labour Force and National Accounts headline dataflows | ABS Indicator API: https://indicator.api.abs.gov.au/v1/dataflows/json | API key required; extraction blocked until a project key is available. The broader ABS Data API (Beta) remains a separate route to assess. |
| IND | Reserve Bank of India DBIE | CPI, GDP and external-sector time series where DBIE exposes reusable downloads | Official portal: https://data.rbi.org.in/ | Public browser portal supports reusable Excel/CSV downloads; stable direct download URLs and reproducible export procedure need validation. Do not label it an API. |
| SGP | SingStat Developer API | GDP, CPI, labour and merchandise trade table resources | Official API documentation: https://www.tablebuilder.singstat.gov.sg/view-api/for-developers | Table IDs and exact request/authentication requirements must be validated before bulk extraction. |
| CHE/AUT/SWE/GBR/ESP/RUS/DEU/JPN/KOR | National statistical APIs already catalogued in Stage 1/2 | First series selected only after exact table/dataflow identifier is confirmed | Provider-specific API | Do not bulk download catalogue-wide or fabricate series identifiers. |
| FRA/BEL/NLD/LUX/USA | Existing national numeric pilots | No duplicate extraction | Existing CSV + metadata | Preserve current outputs; only run integrity/coverage checks or add missing indicators. |
| ITA | WDI baseline + Banca d'Italia RSS | No Istat retry | Existing WDI/RSS | Istat SDMX observation exploration remains closed. |

## Confirmed public source facts

- Swiss FSO publishes a monthly CPI indexation workbook covering all available index bases since 1914, updated monthly, under OPEN-BY terms requiring source attribution. The latest version surfaced in the portal on 2026-12-02 and covers through 2026-11. Source: https://statistik.admin.ch/en/asset/37071045 and direct download https://dam-api.bfs.admin.ch/hub/api/dam/assets/orderNr:cc-e-05.02.08/master
- Brazil's Central Bank states that the new SGS OData interface became available on 2026-12-15 and that legacy SOAP will be retired on 2027-01-15. Source: https://www.bcb.gov.br/estabilidadefinanceira/exibenormativo?numero=46468&tipo=Comunicado
- ABS Indicator API exposes selected headline datasets in SDMX JSON/CSV/XML but requires an API key sent in the `x-api-key` header. Source: https://www.abs.gov.au/statistics/application-programming-interfaces-apis/indicator-api
- RBI DBIE is the official public repository for current and historical Indian economy data; RBI describes its time-series tables as downloadable and reusable in Excel. Source: https://data.rbi.org.in/ and https://rbi.org.in/scriptS/AboutUsDisplay.aspx?pg=AllPublications.htm
- The FSO STAT-TAB portal describes open use with source attribution, and the newer Swiss Statistics Portal provides the CPI asset and metadata. Source: https://www.pxweb.bfs.admin.ch/?px_language=en

## Why this batch is not marked extracted yet

The research environment can inspect official documentation, but its direct outbound HTTP runtime is unavailable for raw binary downloads and provider POST requests. GitHub repository access is available, but a successful CI/runner execution is needed to validate the real payload before committing generated CSV data. This document therefore records exact first targets and access gates without inventing observations or claiming unverified extraction.

## Required completion evidence

For each extracted dataset, commit:
1. raw response or source workbook (when licensing and size permit);
2. normalized CSV with stable schema;
3. metadata JSON (source, retrieval timestamp, frequency, unit, transformations, coverage, provisional status);
4. probe/validation JSON with HTTP status, content type, row count and key checks;
5. parser tests and a successful GitHub Actions run.
