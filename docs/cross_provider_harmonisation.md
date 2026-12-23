# Cross-provider harmonisation plan

## Purpose

This document defines how national statistical pilots may be compared with the existing World Bank Development Indicators (WDI) panel. It is a reconciliation specification, not evidence that national series have already been merged. Source-native observations must remain intact.

## Canonical WDI panel

The current international panel uses these WDI series:

| Canonical concept | WDI code | WDI definition / unit |
|---|---|---|
| Real GDP growth | `NY.GDP.MKTP.KD.ZG` | GDP growth (annual %), real GDP |
| Consumer-price inflation | `FP.CPI.TOTL.ZG` | Inflation, consumer prices (annual %) |
| Unemployment | `SL.UEM.TOTL.ZS` | Unemployment, total (% of total labour force) |
| Population | `SP.POP.TOTL` | Total population, persons |
| Trade openness | `NE.TRD.GNFS.ZS` | Trade (% of GDP) |
| Net FDI inflows | `BX.KLT.DINV.WD.GD.ZS` | Foreign direct investment, net inflows (% of GDP) |

The country panel covers 20 countries and 2000–2025. WDI is the current common comparison baseline, not a guarantee that every national statistical series has an identical definition or vintage.

## National-source pilot crosswalk

| Country / provider | Concept | Native frequency and measure | Annual comparison candidate | Current status / caveat |
|---|---|---|---|---|
| France / INSEE | Unemployment | Quarterly ILO unemployment, total, seasonally adjusted; 2000-Q1–2025-Q4 | Mean of four quarterly rates, only complete years | Extracted; national ILO series is conceptually close to WDI but source and adjustment methods may differ. |
| France / INSEE | Real GDP growth | Separate quarterly volume-growth series and annual national-accounts volume-growth series | Direct annual series; do not average quarterly growth rates into it | Extracted; annual and quarterly series remain separate. |
| France / INSEE | Inflation | Monthly all-items HICP index (2025=100) and published monthly year-on-year HICP rate | Mean of 12 monthly year-on-year rates; retain annual-mean-index-derived rate separately | Extracted; HICP is not identical to WDI CPI inflation. Index level cannot be compared directly with another base year. |
| Netherlands / CBS | Unemployment | Monthly seasonally adjusted unemployment observations, 2003–2025 | Mean of 12 monthly rates, complete years only | Extracted; reconcile population and labour-force definitions against WDI before comparison. |
| Netherlands / CBS | Inflation | Monthly HICP and CPI index series | Annual inflation derived from percentage change in annual mean index; HICP and CPI remain separate | Extracted; use HICP for harmonised cross-country price comparison where suitable, but do not relabel it as CPI. |
| Luxembourg / STATEC | Unemployment | Monthly seasonally adjusted rate | Mean of 12 monthly rates; retain month count and completeness flag | Series selection and extraction code implemented; generated files are awaiting persistence after a workflow fix. |
| Luxembourg / STATEC | Inflation | Monthly all-items HICP index, ECOICOP v1, 2015=100 | Derive monthly year-on-year rate, then annual mean; keep index and rate distinct | Series selection and extraction code implemented; 2015-base index must not be compared as a level with France's 2025-base index. |
| Luxembourg / STATEC | Real GDP growth | Direct annual percentage change in chain-linked volumes | Use direct annual observation | Series selection and extraction code implemented; generated files are awaiting persistence after a workflow fix. |

## Harmonisation rules

1. **Keep source-native data.** Never overwrite the original value, unit, period, series identifier or publisher.
2. **Do not equate CPI and HICP.** Both describe consumer prices, but their baskets, coverage and construction can differ. Store separate canonical sub-concepts and select a comparison definition explicitly.
3. **Compare inflation rates, not index levels.** Index bases differ across providers. Preserve the index base in metadata. Prefer a provider-published monthly year-on-year rate when available; if derived from an index, record the exact formula and source months.
4. **Preserve frequency.** Store monthly, quarterly and annual observations separately. An annual mean of monthly or quarterly rates is a derived statistic, not a direct annual source observation.
5. **Require complete years for annual means.** A year with fewer than 12 monthly or four quarterly observations must be flagged incomplete and excluded from a strict complete-year comparison. Never fill missing months with zero.
6. **Keep direct annual GDP growth separate.** Do not average quarterly growth rates or use GDP contributions as a substitute for annual real GDP growth.
7. **Record adjustment and population definitions.** Seasonal adjustment, ILO methodology, population scope, chain-linking and revision vintage can affect comparability even when the unit is percent.
8. **Reconcile WDI and national values before choosing a preferred series.** For overlapping years, calculate differences and inspect breaks, revisions and definition changes. A national source should not silently replace WDI in the 20-country panel.
9. **Maintain provenance.** Every harmonised observation must retain provider, source series ID, original frequency, original period, retrieval timestamp, aggregation method and any transformation.

## Proposed data model

Use two layers:

- **Source observation layer:** one record per provider series and source period, preserving original labels, values, units, status flags and URLs.
- **Harmonised comparison layer:** derived annual records with a canonical concept, explicit definition version, annualisation method, completeness flag and links back to source observations.

The harmonised layer should support side-by-side comparisons and quality diagnostics before any national-source series is selected for the dashboard or forecasting dataset.

## Merge gate

A national-source series may enter the canonical comparison panel only after:

- the exact provider series and definition have been verified;
- extraction outputs and metadata are committed and reproducible;
- units, period, frequency, seasonal adjustment and annualisation are documented;
- complete-year and missing-value tests pass;
- overlapping years have been reconciled against WDI;
- source and revision provenance are retained.

Until these conditions are met, France, the Netherlands and Luxembourg remain separate official-source pilots. No national pilot is silently merged into the WDI panel by this document.
