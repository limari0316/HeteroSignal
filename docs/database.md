# PostgreSQL persistence

## Schema and loader

The PostgreSQL schema is defined in `sql/schema.sql`. The optional loader in
`heterosignal.database.load_wdi_observations` creates the schema if needed,
registers the WDI source and indicator metadata, and loads annual numeric
observations into `economic_observations`.

The loader uses an idempotent upsert key consisting of source, indicator,
observation date, and geography code. Re-running the same extract updates
existing values instead of duplicating rows.

## Installation and use

Install the optional database dependencies:

```bash
python -m pip install -e ".[db]"
```

Set a PostgreSQL connection URL in an environment variable rather than
committing credentials:

```bash
export HETEROSIGNAL_DATABASE_URL="postgresql+psycopg://user:password@localhost:5432/heterosignal"
```

Example:

```python
import os
import pandas as pd

from heterosignal.database import load_wdi_observations

observations = pd.read_csv("data/processed/international_indicators.csv")
metadata = [
    {
        "code": "NY.GDP.MKTP.KD.ZG",
        "name": "GDP growth (annual %)",
        "unit": "%",
        "role": "real economic growth",
    }
    # Supply the remaining indicator definitions from the project config.
]

result = load_wdi_observations(
    os.environ["HETEROSIGNAL_DATABASE_URL"],
    observations,
    metadata,
)
print(result)
```

The example metadata list should include all indicators in the input extract.
The project also provides `load_text_documents_and_signals`, which persists
publisher, geography, publication time, language, source URL, and three
derived signal categories with category-specific matched phrases. It stores
no raw article text. The optional content-hash field remains null because the
RSS adapter does not retrieve full article bytes. The loader uses an idempotent
key based on document, signal category, extraction method, and method version.

## Verification

The CI workflow starts a temporary PostgreSQL 16 service and runs integration
tests for schema creation, metadata registration, idempotent numeric upserts,
and idempotent text-document/signal upserts, including the committed RSS extract. Tests can be skipped outside CI when
`HETEROSIGNAL_TEST_DATABASE_URL` is not configured.


## Persist derived RSS signals

The repository includes a command-line wrapper for the committed derived
signal extract. It reads the connection URL from the environment, not from
command-line arguments:

```bash
export HETEROSIGNAL_DATABASE_URL="postgresql+psycopg://user:password@localhost:5432/heterosignal"
python -m pip install -e ".[db]"
python scripts/load_text_signals_to_postgres.py
```

The default input is
`data/processed/official_economic_text_signals.csv`. Override it with
`--input path/to/signals.csv`. The loader upserts each document and its
category scores; changing the extraction logic should use a new method version
so historical outputs remain distinguishable.
