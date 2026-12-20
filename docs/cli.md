# Reproducible command-line data retrieval

After installing the project, retrieve annual observations from the World Bank
Indicators API and write both a CSV extract and a JSON provenance sidecar:

```bash
python -m pip install -e .
python -m heterosignal.cli fetch-world-bank \
  --countries GBR,ITA,ESP,BEL,AUT,FRA,USA,AUS,RUS,LUX,DEU,NLD,SWE,CHE,CAN,JPN,KOR,IND,BRA,SGP \
  --indicators NY.GDP.MKTP.CD,FP.CPI.TOTL.ZG \
  --start-year 2000 \
  --end-year 2023 \
  --output data/processed/international_indicators.csv
```

The command creates:

- `international_indicators.csv`: normalised long-form observations.
- `international_indicators.metadata.json`: API source, country codes, indicator codes,
  requested period, retrieval timestamp (UTC), row count, and review reminder.

The command requires an internet connection. Automated tests mock the API and
do not establish live service availability. Review each indicator's metadata,
units, frequency, source notes, and licence or third-party restrictions before
using the extract in analysis. The output is not committed automatically; keep
raw extracts separate from code and record any transformation steps.


The initial 20-country comparison set includes the United Kingdom (GBR),
Italy (ITA), Spain (ESP), Belgium (BEL), Austria (AUT), France (FRA), the
United States (USA), Australia (AUS), Russia (RUS), Luxembourg (LUX), Germany
(DEU), the Netherlands (NLD), Sweden (SWE), Switzerland (CHE), Canada (CAN),
Japan (JPN), South Korea (KOR), India (IND), Brazil (BRA), and Singapore (SGP). The added
countries broaden the sample across advanced European economies, North America,
East and Southeast Asia, and large emerging economies. Singapore adds a
financial, trade, and logistics hub with a distinct city-state economic profile.
Brussels is a city/region rather than a sovereign country, so it is not
represented by Belgium's national observations. Brussels-Capital regional
indicators require a separate regional source and will be integrated as a
distinct geographic level when that connector is implemented.
