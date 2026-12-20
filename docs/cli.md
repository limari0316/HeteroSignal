# Reproducible command-line data retrieval

After installing the project, retrieve the documented 20-country annual
comparison sample from the World Bank Indicators API using the committed
configuration:

```bash
python -m pip install -e .
python -m heterosignal.cli fetch-world-bank \
  --config configs/international_comparison.json \
  --output data/processed/international_indicators.csv
```
The command creates:

- `international_indicators.csv`: normalised long-form observations.
- `international_indicators.metadata.json`: API source, country codes, indicator codes,
  requested period, retrieval timestamp (UTC), row count, WDI source ID, and review reminder.

The command requires an internet connection. Automated tests mock the API and
do not establish live service availability. Review each indicator's metadata,
units, frequency, source notes, and licence or third-party restrictions before
using the extract in analysis. The repository includes an automated GitHub Actions workflow that retrieves the configured
extract, validates country-indicator coverage, and commits the CSV, provenance sidecar,
and coverage report under `data/processed/`. The workflow can also be started manually
from the repository's Actions tab. Missing years are reported, not filled or imputed.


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
