# India official source inventory — Stage 1

**Stage:** official source discovery and access assessment. No India observations have been downloaded or normalized in this stage.

## Primary national statistics source: MoSPI / eSankhyiki

- eSankhyiki portal: https://esankhyiki.mospi.gov.in/
- MoSPI website: https://www.mospi.gov.in/
- Aggregated tables and data: https://www.mospi.gov.in/download-tables-data
- Official FAQ: https://mospi.gov.in/faq

The Ministry of Statistics and Programme Implementation's eSankhyiki portal is an open-access platform. Its official FAQ says registration is not required to browse and download data. The Macro Indicators and Economic Census modules provide CSV downloads; Data Catalogue datasets can be downloaded in Excel format.

The official MoSPI dataset catalogue identifies these relevant statistical families:
- PLFS — Periodic Labour Force Survey
- CPI — Consumer Price Index
- NAS — National Accounts Statistics
- WPI — Wholesale Price Index
- IIP — Index of Industrial Production

MoSPI's data-dissemination policy distinguishes open-access aggregated data from registered-access microdata. Category A open-access data are available free without registration; Category B microdata require registration and an application/data-access agreement. HeteroSignal should use aggregated datasets unless microdata are specifically needed.

## Central bank source: Reserve Bank of India / DBIE

- Database on Indian Economy: https://data.rbi.org.in/DBIE/#/dbie/home
- RBI DBIE overview: https://www.rbi.org.in/scripts/aboutusdisplay.aspx/AboutUsDisplay.aspx?pg=AllPublications.htm

RBI describes DBIE as a public browser-based source of historical economic time series. Tables can be downloaded as Excel files for reuse. The database is a strong candidate for monetary, financial, exchange-rate, balance-of-payments and selected national-accounts indicators. Exact tables and automated download routes have not yet been verified.

## Candidate indicator mapping

| HeteroSignal domain | Preferred official source | Expected frequency | Stage 1 status |
|---|---|---|---|
| CPI / retail inflation | MoSPI eSankhyiki CPI dataset | Monthly | Dataset family identified; exact series, base year and CSV download route to verify |
| Unemployment / labour force | MoSPI PLFS | Monthly/quarterly/annual depending on release/table | Dataset family identified; select consistent national unemployment measure and verify frequency/seasonal adjustment |
| Real GDP | MoSPI National Accounts Statistics (NAS), cross-check with RBI DBIE | Quarterly/annual | Dataset family identified; exact table, chain base, seasonality and units to verify |
| WPI / producer prices | MoSPI WPI | Monthly | Candidate secondary price indicator |
| Industrial production | MoSPI IIP | Monthly | Candidate activity indicator |
| Monetary, FX, reserves, external accounts | RBI DBIE | Monthly/quarterly/annual depending on series | Downloadable time-series platform documented; selected series not yet tested |

## Access and implementation constraints

1. eSankhyiki is the preferred starting point because MoSPI documents open access without registration and direct CSV/XLSX downloads.
2. Use aggregated official tables, not registered microdata, for the first extraction.
3. Preserve CPI base year and classification; do not merge index levels across bases without an explicit rebasing method.
4. PLFS definitions and frequency may vary by release and table. Store survey round, frequency, population scope and unemployment concept in metadata.
5. For GDP, distinguish current-price and constant-price series, base year, seasonally adjusted status, and quarterly versus annual frequency.
6. RBI DBIE is a complementary official source. Confirm the selected series' units, reference period and download mechanics before implementation.

## Official references

- MoSPI eSankhyiki portal and FAQ: https://esankhyiki.mospi.gov.in/
- MoSPI FAQ on open access, registration and data categories: https://mospi.gov.in/faq
- MoSPI DI Lab / eSankhyiki dataset catalogue: https://datainnovation.mospi.gov.in/mospi-mcp
- RBI DBIE and downloadable historical time series: https://data.rbi.org.in/DBIE/#/dbie/home
- RBI overview of reusable Excel time-series downloads: https://www.rbi.org.in/scripts/aboutusdisplay.aspx/AboutUsDisplay.aspx?pg=AllPublications.htm
