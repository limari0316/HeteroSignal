# U.S. monthly BLS data and text integration

## Official source and series

The project uses the U.S. Bureau of Labor Statistics (BLS) Public Data API
version 1.0 to retrieve three monthly, seasonally adjusted U.S. series:

- `CUSR0000SA0` — CPI-U all items, U.S. city average (index, 1982–84=100).
- `LNS14000000` — U-3 unemployment rate (% of civilian labour force).
- `CES0000000001` — total nonfarm payroll employment (thousands of jobs).

The BLS documents its public API signatures at
https://www.bls.gov/developers/api_signature.htm and its public API access at
https://www.bls.gov/bls/api_features.htm. Version 1.0 accepts date ranges up
to ten years and does not require API registration. The connector requests
2024–2026 in one batch.

Monthly periods M01–M12 are retained; annual-average M13 rows are excluded.
Missing values are not imputed. BLS preliminary footnotes are retained in the
extract as both a status and source footnote.

## Numeric-text integration

The BLS panel is joined to official RSS-derived central-bank signals using
country-month keys. The monthly integration uses a full outer join:

- USA numeric observations can align with Federal Reserve RSS signals in the
  same month.
- ECB, Bank of Canada, and Reserve Bank of Australia signals remain separate
  geography rows when no matching numeric BLS observations exist.
- Unmatched periods and geographies are retained and labelled in
  `source_coverage`; no zero filling or country inference is performed.

Run manually:

```bash
python scripts/fetch_bls_monthly.py \
  --config configs/us_monthly_bls.json \
  --output data/processed/us_monthly_indicators.csv

python scripts/build_us_monthly_integration.py \
  --observations data/processed/us_monthly_indicators.csv \
  --documents data/processed/official_economic_text_signals.csv \
  --output data/processed/us_monthly_integrated_features.csv
```

The GitHub Actions workflow runs this process weekly and stores the numeric
extract, integration output, and JSON provenance sidecars.

## Interpretation limits

This adds one genuine monthly numeric-text overlap for the United States; it
does not make the entire 20-country dataset monthly. The BLS series represent
specific national measures and must not be treated as directly comparable to
the annual WDI indicators without frequency and definition reconciliation.
RSS signals are rule-based counts from titles and summaries, not trained
sentiment scores or causal indicators.
