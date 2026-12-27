# National-source series admission decision

## Decision scope

This register decides whether each national pilot may be used as (a) a side-by-side official-source comparator, (b) a distinct concept in a research/visualisation layer, or (c) a replacement for a WDI feature in the canonical modelling panel.

**No national series is approved to overwrite or silently replace a WDI value.** The current WDI panel remains the only common input panel for existing cross-country model results. Approval for side-by-side display is not approval for pooled modelling.

## Admission matrix

| Country / source | Native series | Side-by-side comparison | Canonical WDI replacement | Decision and reason |
|---|---|---|---|---|
| France / INSEE | Annual real GDP volume growth (IDBANK 011779995) | **Admit, parallel comparator** | **Hold** | Direct annual real-volume growth; 26 overlapping years; very small observed difference from WDI in the current vintage. Confirm national-accounts vintage and definition before any replacement. |
| Belgium / NBB | Annual real GDP growth derived from annual chain-linked-volume GDP level | **Admit, parallel comparator** | **Hold** | 25 overlapping years (2001–2025); mean absolute difference about 0.011 pp and maximum about 0.200 pp. This is a derived growth rate from a national level series; retain vintage and method. |
| Netherlands / CBS | Annual GDP volume growth (table 85865ENG) | **Admit, parallel comparator** | **Hold** | Direct annual volume growth; 26 years; close WDI reconciliation. 2025 is provisional; preserve CBS status and vintage. |
| Luxembourg / STATEC | Annual GDP growth in chain-linked volumes (DF_E2102, A.L24) | **Admit, parallel comparator** | **Hold** | Direct annual real growth; 26 years. Some revision-sensitive differences, especially at the end of the series, require vintage review. |
| France / INSEE | Quarterly ILO unemployment, seasonally adjusted (IDBANK 011818543), annual mean of four quarters | **Admit, parallel comparator** | **Hold** | Conceptually close to WDI unemployment and complete 2000–2025 coverage. Annual mean of quarterly rates is a derived annual statistic; document ILO/population scope and seasonal adjustment. |
| Netherlands / CBS | Monthly seasonally adjusted unemployment (table 80590ned), annual mean | **Admit with warning** | **Hold** | 2003–2025 only; larger discrepancies versus WDI (MAE about 0.93 pp, max about 2.33 pp). Investigate age scope, labour-force denominator, break/revision history before interpretation. |
| Luxembourg / STATEC | Monthly seasonally adjusted unemployment (DF_B3019, C11.M), annual mean | **Admit with warning** | **Hold** | Complete 2000–2025 coverage; moderate differences (MAE about 0.48 pp, max about 1.42 pp). Verify population/ILO definition and source revisions. |
| France / INSEE | Monthly HICP all-items index and published monthly HICP year-on-year rate | **Admit as separate HICP concept** | **Not a CPI replacement** | HICP is harmonised price inflation, not WDI CPI. Keep published monthly rate and annual-mean-index-derived rate distinct; do not compare index levels across bases. |
| Netherlands / CBS | Monthly HICP index | **Admit as separate HICP concept** | **Not a CPI replacement** | HICP is distinct from CPI. Annual inflation is derived from annual mean index; retain formula and source periods. |
| Luxembourg / STATEC | Monthly HICP all-items index, ECOICOP v1, 2015=100; derived monthly YoY rate | **Admit as separate HICP concept, with classification note** | **Not a CPI replacement** | Derived rate is not a provider-published annual rate. Preserve 2015 base and ECOICOP v1; inspect classification continuity before pooled comparison. |
| Netherlands / CBS | Monthly CPI index | **Admit as separate CPI source comparator** | **Hold** | Only 2011–2025 complete annual inflation comparisons. Near-zero differences from WDI likely reflect shared underlying national inputs; this is not independent validation. |
| United Kingdom / ONS | Monthly all-items CPI index, CDID D7BT, 2015=100 | **Admit as separate CPI index source** | **Hold** | 467 monthly observations from 1988-01 to 2026-11. This is an index level, not an inflation rate; derive a separately labelled YoY series before comparing with annual WDI CPI inflation. |
| Spain / INE | Monthly all-items CPI index (2021=100) and published annual-change rate | **Admit as separate CPI source comparator** | **Hold** | 288 index observations from 2002-01 to 2025-12 and 312 published annual-change observations from 2000-01 to 2025-12. Preserve the 2021 base and published rate; identify newer 2026 series before treating coverage as current. |
| Austria / Statistics Austria | Monthly all-items CPI index and published MoM/YoY changes on 2020=100 and 2025=100 bases | **Admit as separate CPI source comparator** | **Hold** | 71 months on the 2020 base and 11 months on the 2025 base. Keep bases separate; compare published inflation rates, not index levels, with WDI annual CPI inflation. |
| Sweden / SCB | CPI shadow index (2020=100), fixed index, published annual and monthly changes | **Admit as separate CPI source comparator** | **Hold** | Shadow index has 563 months; fixed index begins 2026-01. Published annual/monthly changes are based on the shadow index. Preserve both index concepts and do not compare index levels directly with WDI inflation. |
| Sweden / SCB | Monthly seasonally adjusted LFS unemployment, ages 15–74 | **Admit with population-scope warning** | **Hold** | 311 monthly observations from 2001-01 to 2026-11. The 15–74 population scope and seasonal adjustment must be reconciled with WDI's annual unemployment definition before comparison or pooling. |
| Sweden / SCB | Quarterly real GDP at constant 2025 prices and published YoY volume change | **Admit as quarterly national-accounts comparator** | **Hold** | 183 real-GDP level observations and 179 YoY growth observations. Series are not seasonally adjusted; annualisation and price-reference-year alignment are required before comparison with WDI annual real GDP growth. |
| All three | Population, trade openness, FDI | **Not in this pilot** | **No** | No national-source pilot series for these concepts has been validated here. Continue using WDI only. |

## Reconciliation interpretation

The current reconciliation file contains 295 country-indicator-year comparisons across Belgium, France, Luxembourg and the Netherlands (12 country-indicator groups). It is a limited diagnostic, not a complete 20-country harmonisation. The following summary statistics are descriptive and depend on the exact downloaded vintage:

| Country | Comparison | Common years | Mean absolute difference |
|---|---|---:|---:|
| Belgium | Derived annual real GDP growth from NBB chain-linked level | 25 | approximately 0.011 pp |
| France | Annual real GDP growth | 26 | approximately 0.0003 pp |
| Netherlands | Annual real GDP growth | 26 | approximately 0.023 pp |
| Luxembourg | Annual real GDP growth | 26 | approximately 0.095 pp |
| France | Annual mean quarterly unemployment | 26 | approximately 0.183 pp |
| Netherlands | Annual mean monthly unemployment | 23 | approximately 0.929 pp |
| Luxembourg | Annual mean monthly unemployment | 26 | approximately 0.475 pp |
| France | HICP YoY mean vs WDI CPI | 26 | approximately 0.205 pp |
| Netherlands | HICP from annual mean index vs WDI CPI | 25 | approximately 0.320 pp |
| Luxembourg | Derived HICP YoY mean vs WDI CPI | 25 | approximately 0.496 pp |
| Netherlands | CPI from annual mean index vs WDI CPI | 15 | effectively 0.000 pp |

These comparisons cover only four of the 20 countries; the remaining national series have not been fully reconciled against WDI. Differences are not acceptance thresholds. Small differences do not prove conceptual identity; larger differences do not automatically mean extraction failure. CPI and HICP comparisons are deliberately labelled cross-concept diagnostics.

## Implementation policy

1. **Keep the WDI panel unchanged.** Existing dashboard totals, forecasts, metrics and country comparisons continue to use the current WDI panel.
2. **Create a separate national-source comparison view.** Show national and WDI values side by side, with provider, series ID, source frequency, annualisation rule, unit, adjustment status and retrieval vintage.
3. **Do not pool HICP with CPI.** Expose HICP as its own measure. A user must explicitly select the price concept before comparing countries.
4. **Do not pool direct annual rates with derived annual means without a method field.** Preserve direct_annual, mean_of_quarters, mean_of_months, and annual_mean_index_pct_change as distinct aggregation labels.
5. **Do not fill missing years.** In particular, Netherlands unemployment begins in 2003 and Netherlands CPI has a shorter complete-year span.
6. **Keep provisional observations visible as provisional.** The Netherlands 2025 GDP observation must carry its CBS provisional status through to the comparison layer.
7. **No automatic source switching.** A preferred source can only be selected after a documented definition review, vintage comparison, and explicit versioned decision.

## Conditions to revisit replacement eligibility

For each candidate, record and review:
- exact target population and denominator;
- national versus ILO unemployment definition and seasonal adjustment;
- GDP volume measure, chain-linking and annual growth calculation;
- CPI/HICP concept, classification and index-base history;
- source revision date and observation status, especially for 2025;
- WDI source lineage where a national source may be reused by WDI;
- full-period differences and structural breaks, not only an overall mean.

Until those checks are completed and a versioned decision is recorded, all admitted series are parallel comparators only.
