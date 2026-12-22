# World Bank Indicators API source

## Connector

`heterosignal.world_bank.download_world_bank_indicators` uses the World Bank
Indicators API v2 (World Development Indicators, source ID 2) to retrieve annual observations for one ISO3 country and a
list of indicator codes. The API does not require an API key. The connector
handles pagination, explicitly pins requests to WDI source 2, omits null-valued observations, and returns the project's
long-form schema:

`country, indicator, date, value, unit, source`.

Official API documentation:
- https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api-documentation
- https://datahelpdesk.worldbank.org/knowledgebase/articles/898581-api-basic-call-structures

## Licensing and attribution

World Bank datasets are generally made available under CC BY 4.0 unless the
dataset or indicator metadata states otherwise. Some datasets include
third-party data with additional restrictions. Check metadata for each
indicator before redistribution or research use.

Attribution should identify The World Bank, the dataset name, and the data
source where known. The project must not imply World Bank endorsement.

License and terms:
- https://datacatalog.worldbank.org/public-licenses
- https://data.worldbank.org/summary-terms-of-use

## Example

```python
from heterosignal.world_bank import download_world_bank_indicators

observations = download_world_bank_indicators(
    country_code="USA",
    indicator_codes=["NY.GDP.MKTP.CD", "FP.CPI.TOTL.ZG"],
    start_year=2000,
    end_year=2025,
)
print(observations.head())
```

The committed comparison configuration requests 2000–2025. Actual availability varies by country and indicator; the latest extract (retrieved 2026-12-22) contains 3,115 non-missing observations out of 3,120 possible cells. The example is illustrative; check indicator definitions, availability,
periodicity, units, and source notes before comparing or modelling series.
The connector does not impute missing observations, convert currencies, or
make annual data monthly. Retrieval date and exact indicator metadata should
be recorded in each experiment.
