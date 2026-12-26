# Russia — official monthly inflation and policy-rate integration

## Source and coverage

The first national-source integration uses the Bank of Russia's public **Inflation and key rate** page and its linked XLSX workbook. The page labels the three measures as monthly year-on-year inflation, the key rate (quoted at the last day of the month), and the inflation target. It attributes the inflation data to Rosstat and the policy rate to the Bank of Russia.

The extractor discovers the XLSX URL from the official page at run time instead of hard-coding a dated download URL. This preserves the source's currently published history and avoids relying on the older January 2021–November 2026 static URL.

## Measures

| Indicator | Frequency | Unit | Interpretation |
|---|---|---|---|
| `inflation_yoy_monthly` | Monthly | Percent | Published year-on-year CPI inflation; source attribution to Rosstat |
| `key_rate_month_end` | Monthly | Percent | Bank of Russia key rate at month end |
| `inflation_target` | Monthly | Percent | Published inflation target |

The workbook's month labels are converted to the first calendar day of the represented month solely as the common monthly period key. The key-rate measure's source definition remains month-end. No interpolation or synthetic CPI index is created.

## Additional source validation

The public OECD SDMX Russia CPI series was reachable, but the general prices dataset contained stale/disordered recent periods and the G20-specific series currently inspected ended in 2022. These OECD series are therefore **not** used as the current Russia CPI source in this integration. The Rosstat page itself is accessible in public web indexing and lists a monthly CPI workbook back to 1991, but direct TLS access from the previous automated probe failed; a direct Rosstat index series is not claimed as integrated here.

## Reproducibility and validation

Run `python scripts/prepare_russia_national.py --output-dir data/processed`. Unit tests validate the workbook schema, monthly date conversion, measure mapping, source provenance and duplicate-key rejection. The national observations builder then validates and merges the resulting CSV without changing the existing WDI panel.
