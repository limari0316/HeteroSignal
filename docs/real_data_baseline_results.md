# Real-data rolling-origin baseline results

## Experiment design

The committed World Bank WDI extract contains 20 countries and six annual indicators over the requested 2000–2025 window. The baseline script evaluates each country-indicator series separately using expanding-window, one-step-ahead forecasts:

- Minimum training history: 12 annual observations.
- Naive baseline: carry forward the last observed value.
- Moving-average baseline: mean of the last three observed values.
- Evaluation period: generally 2012–2025; the exact first forecast year varies with series coverage and available history.
- Metrics: MAE and RMSE, calculated separately for each series and model.

The latest run produced 240 metric rows (120 country-indicator series × two baselines). Each method generated 1,675 out-of-sample forecasts. The detailed outputs are `data/processed/forecast_baseline_metrics.csv` and `data/processed/forecast_baseline_predictions.csv`.

## Data coverage

There are 3,115 non-missing observations out of 3,120 possible country-indicator-year cells (99.84% overall cell coverage). 116 of 120 series are complete across the requested 26-year window. Three series have no 2025 observation: U.S. inflation, U.S. trade, and Japan trade. Luxembourg FDI is missing the first two years (2000–2001). Missing values are retained as missing; no artificial zero-filling is applied. See `data/processed/coverage_report.csv` and `data/processed/international_indicators.metadata.json`.

## Descriptive comparison

The table reports how often each baseline achieved lower MAE across the 20 countries for each indicator. This compares methods within each country-indicator series rather than averaging raw errors across countries with different scales.

| Indicator | Naive wins | Moving-average wins |
|---|---:|---:|
| GDP growth (annual %) | 2 | 18 |
| Inflation (annual %) | 18 | 2 |
| Unemployment (% of labour force) | 20 | 0 |
| Population (persons) | 20 | 0 |
| Trade (% of GDP) | 19 | 1 |
| FDI net inflows (% of GDP) | 5 | 15 |

The results show that no single simple baseline wins for every indicator. The moving average performs better more often for GDP growth and FDI in this evaluation, while the naive forecast performs better more often for inflation, unemployment, population, and trade.

## Interpretation limits

These are descriptive results for a small annual panel and one fixed evaluation design. They are not evidence that either baseline is universally superior, and they do not establish an operational early-warning capability. The evaluation does not yet account for publication delays, data vintages, structural breaks, alternative forecast horizons, or uncertainty intervals. Country-level win counts should not be read as a pooled accuracy score.

## Reproducibility

The World Bank API extract and its UTC retrieval timestamp are committed alongside the coverage report. WDI is periodically revised; results therefore describe the data vintage retrieved on 2026-12-22, not necessarily the values that would have been available in real time at each historical forecast origin.
