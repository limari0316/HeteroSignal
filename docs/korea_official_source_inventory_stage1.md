# South Korea official source inventory — Stage 1

**Stage:** official source discovery and access assessment. No South Korean observations have been downloaded or normalized in this stage.

## National statistical source: Statistics Korea / KOSIS

Official portal: https://kosis.kr/

KOSIS provides statistical tables and a REST-style Open API with JSON, SDMX, XML and XLS outputs. The Open API requires membership/login and an authentication key. A Ministry of Data and Statistics Q&A answer dated 2026-12-17 states that foreign nationals currently cannot register because of the identity-authentication process. For a reproducible international project, do not make the pipeline depend solely on this API.

Official documentation also describes direct table-file downloads in CSV, Excel, TXT and SDMX. Large tables can be generated as downloadable CSV/Excel files. This is the preferred fallback to probe first; a direct-download workflow and exact table identifiers still need runtime verification.

### Candidate statistical tables

| Indicator | Candidate table / source | Frequency | Status |
|---|---|---|---|
| National CPI, All items | KOSIS Consumer Price Survey; current 2025=100 revision | Monthly | Current table is listed with data through 2026-11 (updated 2026-12-19); stable table ID and downloadable file route still need confirmation |
| Unemployment rate | Economically Active Population Survey, table `DT_1DA7004S` | Monthly | Table ID identified; select the national total (not province subgroup) and confirm exact unemployment-rate item and seasonal-adjustment status |
| Real GDP | KOSIS national accounts / Bank of Korea ECOS | Quarterly | Exact national real-GDP table and units to be selected and verified |

The CPI series requires special care: KOSIS announced the rebasing to 2025=100 on 2026-12-18, and stated that the former 2020=100 table would no longer be provided. Historical index levels before 2025 are linked to the new reference base, but historical weights are not retrospectively revised. Store the base and methodology in metadata; do not treat the index level as an inflation rate.

## Central bank source: Bank of Korea / ECOS

Official ECOS API: https://ecos.bok.or.kr/api/

The Bank of Korea provides an Economic Statistics Open API for retrieving ECOS statistics. The official service documents an API-key application workflow. This is a credible candidate for national accounts and monetary/financial series, but no specific time series has been extracted or runtime-tested in this stage.

## Phase 1 findings and constraints

1. KOSIS is the primary official statistical source for CPI and labour data.
2. KOSIS public table downloads (CSV/Excel) are a viable fallback to the API, but the automation route must be tested before implementation.
3. The KOSIS Open API should be treated as credential-gated; the latest official Q&A reports a registration barrier for foreign nationals.
4. ECOS is a secondary official source for GDP and financial statistics; its API requires an authentication key.
5. The legacy CPI table identifier `DT_1J20003` appears in older KOSIS references. Because KOSIS rebased CPI to 2025=100 in December 2026, do not assume that the legacy identifier still resolves to the current table until checked directly.

## Official references

- KOSIS Open API guide: https://kosis.kr/serviceInfo/openAPIGuide.do
- KOSIS statistical table download guide: https://kosis.kr/eng/guide/How%20to%20View%20Statistical%20Tables.pdf
- KOSIS Q&A on API membership restrictions for foreign nationals (2026-12-17): https://kosis.kr/eng/bulletinBoard/qnaView.do?boardIdx=340115
- KOSIS CPI rebasing notice / current CPI listing: https://kosis.kr/serviceInfo/newContrainDataDetail.do?boardIdx=1964001&boardOrgId=101
- KOSIS labour table reference: https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1DA7004S&language=en
- Bank of Korea ECOS Open API: https://ecos.bok.or.kr/api/
