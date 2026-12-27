# Brazil — BCB SGS OData discovery

## Purpose

This stage validates the Banco Central do Brasil (BCB) replacement interface for
the Sistema Gerenciador de Séries Temporais (SGS). It is deliberately separate
from the existing IBGE SIDRA IPCA index integration: BCB SGS contains candidate
inflation rates and other macro-financial series, not a duplicate copy of the
same index-level measure.

BCB Comunicado nº 46.468 (9 December 2026) states that the OData service became
available on 15 December 2026 and the legacy SOAP service is scheduled for
permanent deactivation on 15 January 2027. Official endpoints:

- OData service: https://www3.bcb.gov.br/sgspub/rest/odata
- Swagger documentation: https://www3.bcb.gov.br/sgspub/rest/odata-docs
- Official notice: https://www.bcb.gov.br/estabilidadefinanceira/exibenormativo?numero=46468&tipo=Comunicado

## Discovery implementation

`scripts/probe_bcb_sgs_odata.py` searches the OData `/Series` catalogue for
IPCA, IBC-Br, GDP (PIB), unemployment (desemprego) and Selic. It records the
series code, exact provider name, status, native frequency and last observation
date. For active series with a last-value date, it requests at most three latest
observations from `/Valores`.

The probe writes `data/processed/bcb_sgs_odata_discovery.json` as a workflow
artifact. It does not modify the canonical national observations, annual WDI
panel, or dashboard indicators.

## Admission gate

A series may be integrated only after the exact BCB metadata and sample have
been reviewed for:

1. economic concept (index level, monthly rate, year-on-year rate, etc.);
2. unit and scale;
3. native frequency and date continuity;
4. seasonal adjustment and population/coverage where relevant;
5. overlap and methodological differences against existing IBGE, Eurostat and
   WDI series.

A successful HTTP response is transport validation, not proof of semantic
comparability. No missing observations are imputed and no series is renamed
to a generic CPI, GDP or unemployment indicator before these checks.

## Reproduction

```bash
PYTHONPATH=src python scripts/probe_bcb_sgs_odata.py
pytest tests/test_bcb_sgs_odata.py
```

## Runtime result — 27 December 2026

The GitHub Actions runner completed the probe, but all five `/Series` catalogue
searches (IPCA, IBC-Br, PIB, desemprego and Selic) returned HTTP 403 Forbidden.
Consequently, the snapshot contains zero discovered series and zero observation
samples. The successful workflow step means the diagnostic script completed and
saved its result; it does **not** mean the provider granted access.

This is recorded as a runner-side access restriction. It is not evidence that
the BCB service is globally unavailable. No BCB numeric observations are added
to the canonical panel. The dashboard exposes the 403 result in the Brazil
source-validation section, and the full diagnostic JSON is retained in
`data/processed/bcb_sgs_odata_discovery.json`.
