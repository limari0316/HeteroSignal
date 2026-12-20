# Contributing and development workflow

Thank you for taking an interest in HeteroSignal. The repository is an
educational prototype; contributions should preserve reproducibility and make
methodological limitations explicit.

## Development setup

Python 3.10 or later is required.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev,db,graph]"
```

On Windows PowerShell, activate the environment with
`.venv\\Scripts\\Activate.ps1`.

## Run checks

```bash
python -m compileall -q src examples scripts app.py
pytest -q
ruff check src tests scripts app.py
```

The PostgreSQL integration tests run when
`HETEROSIGNAL_TEST_DATABASE_URL` is set. Otherwise, those integration tests
are skipped. The GitHub Actions workflow starts a temporary PostgreSQL 16
service and runs the database integration tests.

## Run examples

Synthetic integration example:

```bash
python examples/run_demo.py
```

Dashboard:

```bash
python -m pip install -e ".[dashboard]"
streamlit run app.py
```

World Bank retrieval and RSS ingestion commands are documented in
[CLI instructions](docs/cli.md) and [RSS ingestion](docs/rss_ingestion.md).
Database setup and loaders are documented in [PostgreSQL persistence](docs/database.md).

## Data and privacy safeguards

- Never commit API keys, passwords, database URLs, or other credentials.
- Do not commit full article text or copied publisher content. The RSS
  workflow is designed to store provenance and derived signals only.
- Check source attribution, licensing, redistribution terms, and data
  revision policies before adding datasets.
- Label synthetic data as synthetic. Do not use fictional samples as evidence
  for economic claims.
- Preserve missing values unless a documented, justified method is applied.
- Record retrieval timestamps, source identifiers, configuration, and
  transformation choices for new processed extracts.
- Refresh the SHA-256 integrity manifest after changing processed datasets.

## Modelling and NLP standards

- Keep train/test splits chronological for forecasting tasks.
- Check that each feature would have been available at the prediction date.
- Compare complex models with simple baselines on identical evaluation rows.
- Report negative or weak results rather than hiding them.
- Do not describe keyword matching as a trained language model or a
  sentiment probability.
- Add manually reviewed labels and evaluation metrics before claiming that
  text-derived categories are accurate.

## Pull request expectations

A change should include relevant tests and documentation. Explain data-source
changes, new dependencies, assumptions, and known limitations. Avoid
presenting an unverified workflow or model as successful.
