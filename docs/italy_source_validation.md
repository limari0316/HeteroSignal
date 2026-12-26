# Italy — official statistical source validation and integration

## Scope

Italy (ITA) is integrated from Eurostat's public Statistics REST API as a harmonized first-pass national series set. Eurostat is an official EU statistical source; this is not yet a direct Istat extraction. Istat SDMX remains the national-source validation route for a later cross-check.

## Included series

| Measure | Dataset and filters | Unit / interpretation |
|---|---|---|
| HICP | `prc_hicp_minr`, IT, monthly, all-items, `unit=I25` | Index points, 2025=100 |
| Unemployment | `une_rt_m`, IT, monthly, total sex and age, seasonally adjusted, `PC_ACT` | Percent of labour force |
| Real GDP | `namq_10_gdp`, IT, quarterly, `B1GQ`, `CLV20_MEUR`, `SCA` | Million euro, chain-linked volumes 2020, seasonally and calendar adjusted |

HICP is explicitly pinned to `I25`; index levels, monthly rates and annual rates are distinct measures and are not mixed. Unemployment is queried without a single-period filter. GDP remains quarterly and is not converted into annual values in this layer.

## Data handling

The extractor decodes Eurostat JSON-stat with the time dimension last and exactly one national series per request. Sparse/null observations are omitted rather than interpolated. The integration builder validates required columns, country code, numeric values, duplicate country-indicator-date keys and frequency consistency.

## Source URLs

- HICP: https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hicp_minr?lang=EN&format=JSON&geo=IT&freq=M&coicop18=TOTAL&unit=I25
- Unemployment: https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/une_rt_m?lang=EN&format=JSON&freq=M&s_adj=SA&age=TOTAL&unit=PC_ACT&sex=T&geo=IT
- GDP: https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/namq_10_gdp?lang=EN&format=JSON&freq=Q&na_item=B1GQ&unit=CLV20_MEUR&s_adj=SCA&geo=IT

## Limitations and next validation

Eurostat provides cross-country comparability but does not replace national-source provenance. Next, cross-check selected Italian series against Istat SDMX (public REST service) and document any methodological breaks or revisions. No claim is made that the Istat API has been fully queried or reconciled in this integration.
