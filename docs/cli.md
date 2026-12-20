# Reproducible command-line data retrieval

After installing the project, retrieve annual observations from the World Bank
Indicators API and write both a CSV extract and a JSON provenance sidecar:

```bash
python -m pip install -e .
python -m heterosignal.cli fetch-world-bank \
  --country USA \
  --indicators NY.GDP.MKTP.CD,FP.CPI.TOTL.ZG \
  --start-year 2000 \
  --end-year 2023 \
  --output data/processed/usa_indicators.csv
```

The command creates:

- `usa_indicators.csv`: normalised long-form observations.
- `usa_indicators.metadata.json`: API source, country codes, indicator codes,
  requested period, retrieval timestamp (UTC), row count, and review reminder.

The command requires an internet connection. Automated tests mock the API and
do not establish live service availability. Review each indicator's metadata,
units, frequency, source notes, and licence or third-party restrictions before
using the extract in analysis. The output is not committed automatically; keep
raw extracts separate from code and record any transformation steps.


The initial multi-country comparison set includes the United Kingdom (GBR),
Italy (ITA), Spain (ESP), Belgium (BEL), Austria (AUT), France (FRA), the
United States (USA), Australia (AUS), Russia (RUS), and Luxembourg (LUX).
Brussels is a city/region rather than a sovereign country, so it is not
represented by Belgium's national observations. Brussels-Capital regional
indicators require a separate regional source and will be integrated as a
distinct geographic level when that connector is implemented.
