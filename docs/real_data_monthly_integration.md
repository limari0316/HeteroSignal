# Initial monthly BLS and RSS integration results

## Data retrieved

The BLS connector retrieved 103 monthly observations across three seasonally
adjusted U.S. series:

- CPI-U all items index.
- U-3 unemployment rate.
- Total nonfarm payroll employment.

The extract spans January 2024 through November 2026. Two observations carry
preliminary footnotes, which are preserved in the CSV. Missing values are not
imputed.

The official RSS pipeline contributed 46 recent items from the ECB, Federal
Reserve, Reserve Bank of Australia, and Bank of Canada.

## Integration result

The monthly full outer join produced 43 geography-month rows:

| Source coverage | Rows |
|---|---:|
| Numeric and text (both) | 1 |
| Numeric only (left_only) | 34 |
| Text only (right_only) | 8 |

The single matched month is USA, November 2026. The other publisher
geographies remain text-only because the current monthly numeric connector
covers the United States only. The numeric BLS observations end in November
2026, while several RSS items are from December 2026.

This demonstrates that the source keys and monthly aggregation can align
real observations without filling missing periods. One matched month is far
too little evidence for time-series inference, model training, or claims
about the relationship between central-bank language and macroeconomic
conditions. A broader historical text archive and additional national
monthly data sources are needed.
