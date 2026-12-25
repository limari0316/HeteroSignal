# South Korea official source inventory — Stage 1

**Stage:** official source discovery and access assessment. No South Korean observations have been downloaded or normalized in this stage.

## National statistical source: Statistics Korea / KOSIS

Official portal: https://kosis.kr/

KOSIS provides statistical tables and a REST-style Open API with JSON, SDMX, XML and XLS outputs. The Open API requires membership/login and an authentication key. A Ministry of Data and Statistics Q&A answer dated 2026-12-17 states that foreign nationals currently cannot register because of the identity-authentication process. For a reproducible international project, do not make the pipeline depend solely on this API.

Official documentation describes table-file downloads in CSV, Excel, TXT and SDMX, including bulk CSV/Excel for large tables. However, the actual national CPI and labour table-page requests from the GitHub Actions runner redirected to the KOSIS SSO login flow. Therefore the existence of a manual download feature is documented, but automated unauthenticated download access is **not verified** and must not be assumed.

### Candidate statistical tables

| Indicator | Candidate table / source | Frequency | Status |
|---|---|---|---|
| National CPI, All items | KOSIS Consumer Price Survey, table `DT_1M25003` (2025=100) | Monthly | Current table ID identified from the 2025-base table family; current listing reports data through 2026-11 (updated 2026-12-19). Automated table-page request redirected to KOSIS SSO in the GitHub Actions runner; no observations downloaded |
| Unemployment rate | Economically Active Population Survey, table `DT_1DA7001S` (Overall Economically Active Population by Sex) | Monthly | National table ID identified from the official KOSIS trend listing; the table page redirected to KOSIS SSO in the runner. Series is the original monthly survey table; seasonal adjustment is not assumed |
| Real GDP | KOSIS national accounts / Bank of Korea ECOS | Quarterly | Exact national real-GDP table and units to be selected and verified |

The CPI series requires special care: KOSIS announced the rebasing to 2025=100 on 2026-12-18, and stated that the former 2020=100 table would no longer be provided. Historical index levels before 2025 are linked to the new reference base, but historical weights are not retrospectively revised. Store the base and methodology in metadata; do not treat the index level as an inflation rate.

## Stage 2 access probe (GitHub Actions, 2026-12-25)

- KOSIS current CPI listing page: HTTP 200; page contains the current 2025-base table family including `DT_1M25003`.
- KOSIS national labour table page (`DT_1DA7001S`): request redirected to an SSO login URL; no table data retrieved.
- KOSIS current CPI table page (`DT_1M25003`): request redirected to an SSO login URL; no table data retrieved.
- Legacy CPI table (`DT_1J20003`): returned a KOSIS “No information on statistical tables” error page.
- KOSIS Open API guide and statistical-table download guide: HTTP 200.
- Bank of Korea ECOS API portal: HTTP 200; the API-key application workflow is documented.

The probe only checked source-page access; it did not submit API requests or download observations. The probe JSON is retained as a CI artifact from workflow run https://github.com/limari0316/HeteroSignal/actions/runs/51837376550.

## Central bank source: Bank of Korea / ECOS

Official ECOS API: https://ecos.bok.or.kr/api/

The Bank of Korea provides an Economic Statistics Open API for retrieving ECOS statistics. The official service documents an API-key application workflow. This is a credible candidate for national accounts and monetary/financial series, but no specific time series has been extracted or runtime-tested in this stage.

## Phase 1 findings and constraints

1. KOSIS is the primary official statistical source for CPI and labour data.
2. KOSIS documents CSV/Excel table downloads, but automated unauthenticated access to the selected table pages is not verified; both page requests redirected to SSO in the runner.
3. The KOSIS Open API should be treated as credential-gated; the latest official Q&A reports a registration barrier for foreign nationals.
4. ECOS is a secondary official source for GDP and financial statistics; its API requires an authentication key.
5. The legacy CPI identifier `DT_1J20003` no longer resolved to a current table in the runner probe. The new 2025-base national CPI table is `DT_1M25003`. Do not use the legacy ID or splice the old 2020-base series into the new base without an explicit method.

## Official references

- KOSIS Open API guide: https://kosis.kr/serviceInfo/openAPIGuide.do
- KOSIS statistical table download guide: https://kosis.kr/eng/guide/How%20to%20View%20Statistical%20Tables.pdf
- KOSIS Q&A on API membership restrictions for foreign nationals (2026-12-17): https://kosis.kr/eng/bulletinBoard/qnaView.do?boardIdx=340115
- KOSIS CPI rebasing notice / current CPI listing: https://kosis.kr/serviceInfo/newContrainDataDetail.do?boardIdx=1964001&boardOrgId=101
- KOSIS national labour table reference: https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1DA7001S&language=en
- KOSIS official trend listing (latest month and table links): https://kosis.kr/rss/trendRss.do?menuId=B
- Bank of Korea ECOS Open API: https://ecos.bok.or.kr/api/
