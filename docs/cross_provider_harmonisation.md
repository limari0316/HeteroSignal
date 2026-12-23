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
| Netherlands / CBS | Real GDP growth | Annual GDP volume change, production approach, 2000–2025 | Direct annual percentage change in GDP volume | Extracted and committed: 26 annual observations; 2025 is provisional in the CBS release. |
| Netherlands / CBS | Unemployment | Monthly seasonally adjusted unemployment observations, 2003–2025 | Mean of 12 monthly rates, complete years only | Extracted; reconcile population and labour-force definitions against WDI before comparison. |
| Netherlands / CBS | Inflation | Monthly HICP and CPI index series | Annual inflation derived from percentage change in annual mean index; HICP and CPI remain separate | Extracted; use HICP for harmonised cross-country price comparison where suitable, but do not relabel it as CPI. |
| Luxembourg / STATEC | Unemployment | Monthly seasonally adjusted rate, 2000-01–2025-12 | Mean of 12 monthly rates; retain month count and completeness flag | Extracted and committed: 312 monthly observations; 26 annual means, all with 12 months. |
| Luxembourg / STATEC | Inflation | Monthly all-items HICP index, ECOICOP v1, 2015=100 | Derive monthly year-on-year rate, then annual mean; keep index and rate distinct | Series selection and extraction code implemented; 2015-base index must not be compared as a level with France's 2025-base index. |
| Luxembourg / STATEC | Real GDP growth | Direct annual percentage change in chain-linked volumes, 2000–2025 | Use direct annual observation | Extracted and committed: 26 annual observations; no substitution with nominal GDP or contributions. |

## Extraction and WDI reconciliation diagnostics

All three country pilots now have source-native raw files, annual comparison files and provider metadata committed under `data/processed/`. These are reproducible pilot layers, not replacements for the WDI panel. The latest extraction outputs cover:

| Country | Provider | Raw observations | Annual output rows | Key coverage |
|---|---|---:|---:|---|
| France | INSEE BDM | 870 | 130 | 2000–2025; quarterly unemployment and GDP, monthly HICP, direct annual GDP |
| Netherlands | CBS OData | 807 | 91 | 2000–2025 annual GDP; 2003–2025 unemployment; 2000–2025 HICP; 2010–2025 complete CPI years |
| Luxembourg | STATEC LUSTAT | 650 | 26 | 2000–2025 monthly unemployment/HICP and direct annual GDP |

Counts refer to source observations and annual indicator rows, not unique country-years. Annualisation is performed only on complete calendar years for monthly and quarterly aggregates. For Luxembourg, 2000 HICP inflation is unavailable because a 12-month lag is required; the HICP index and annual GDP values remain available.

A descriptive overlap check was performed against the existing WDI annual panel. Mean absolute differences below are in percentage points, except GDP growth which is also expressed in percentage points. They are diagnostics, not automatic acceptance thresholds.

| Country | Measure compared | Common years | Mean absolute difference vs WDI |
|---|---|---:|---:|
| France | Direct annual real GDP growth | 2000–2025 (26) | 0.000 |
| France | Annual mean quarterly SA unemployment | 2000–2025 (26) | 0.183 |
| France | Mean monthly HICP year-on-year inflation | 2000–2025 (26) | 0.205 |
| France | HICP inflation from annual mean index | 2000–2025 (26) | 0.204 |
| Netherlands | Direct annual GDP volume growth | 2000–2025 (26) | 0.023 |
| Netherlands | Annual mean monthly SA unemployment | 2003–2025 (23) | 0.929 |
| Netherlands | HICP inflation from annual mean index | 2001–2025 (25) | 0.320 |
| Netherlands | CPI inflation from annual mean index | 2011–2025 (15) | 0.000 |
| Luxembourg | Direct annual real GDP growth | 2000–2025 (26) | 0.095 |
| Luxembourg | Annual mean monthly SA unemployment | 2000–2025 (26) | 0.475 |
| Luxembourg | Mean monthly HICP year-on-year inflation | 2001–2025 (25) | 0.496 |

Interpretation and controls:

- France annual GDP is numerically aligned with WDI in this vintage; this is a reconciliation result, not evidence that all French indicators can be substituted.
- The Netherlands CPI comparison is numerically identical over the overlapping years, but the CBS source and WDI series may share underlying national-source inputs; do not treat this as independent validation.
- HICP and CPI are not interchangeable. The HICP-to-WDI CPI differences are descriptive only and should not be read as extraction errors.
- Unemployment gaps, particularly for the Netherlands in earlier years, require definition and vintage review before selection. Preserve both national and WDI values.
- Luxembourg 2025 GDP differs more than earlier years; retain the discrepancy for revision-vintage review rather than forcing values to match.
- No national-source observations have been merged into, or used to overwrite, the 20-country WDI panel.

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


## Admission decision register

The series-by-series admission outcome, including which national series are suitable for parallel comparison and which remain blocked from replacing WDI, is maintained in [National-source series admission decision](national_series_admission_matrix.md). The decision register does not authorise silent substitution or pooled modelling; the WDI panel remains unchanged.
