# South Korea — OECD monthly CPI and labour indicators

## Access route

The KOSIS Open API requires an issued API key. Its registration route is a practical barrier for some overseas applicants because the account verification flow relies on Korean domestic mobile authentication. HeteroSignal therefore uses OECD Data Explorer's public SDMX API as a reproducible cross-country alternative. OECD states that its API is free of charge subject to its terms and rate limiting; its current FAQ specifies a limit of 60 downloads per hour.

## Integrated indicators

| Indicator | Frequency | Unit | Definition |
|---|---|---|---|
| `cpi_all_items_oecd_index` | Monthly | Index points | OECD national all-items CPI index; index base is left unspecified rather than assumed |
| `cpi_inflation_yoy_oecd` | Monthly | Percent | Published year-on-year CPI growth |
| `unemployment_rate_monthly_sa_15plus_oecd` | Monthly | Percent | Total sex, age 15+, calendar and seasonally adjusted |

The adapter preserves source URLs, native monthly frequency and published transformations. It does not derive inflation from the CPI index and does not interpolate missing observations.

## GDP coverage

Quarterly real GDP has not been added from the OECD QNA dataflow in this step because the selected transaction/unit/adjustment dimensions have not yet been validated for a single Korean national series. Korea remains covered by the existing annual WDI baseline. A quarterly GDP series will be added only after the SDMX dimensions and units are verified.

## Reproducibility

Run `python scripts/prepare_korea_national.py --output-dir data/processed`. The output is loaded by the national source adapter and included in the supplementary national observations layer; it does not replace the canonical WDI panel.
