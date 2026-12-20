# Initial real-data baseline results

## Experiment design

The committed World Bank WDI extract contains 20 countries and six annual
indicators for 2000–2023. The baseline script evaluates each country-indicator
series separately using expanding-window, one-step-ahead forecasts:

- Minimum training history: 12 annual observations.
- Naive baseline: carry forward the last observed value.
- Moving-average baseline: mean of the last three observed values.
- Evaluation period: generally 2012–2023; Luxembourg's FDI series starts in
  2002, so its evaluation period is 2014–2023.
- Metrics: MAE and RMSE, calculated separately for each series and model.

The experiment produced 240 metric rows (120 series × two baselines) and
2,876 out-of-sample predictions. The detailed outputs are
`data/processed/forecast_baseline_metrics.csv` and
`data/processed/forecast_baseline_predictions.csv`.

## Descriptive comparison

The table reports how often each baseline achieved lower MAE across the 20
countries for each indicator. This win count compares models within each
country-indicator series, rather than averaging raw errors across countries
with different scales.

| Indicator | Naive wins | Moving-average wins |
|---|---:|---:|
| GDP growth (annual %) | 2 | 18 |
| Inflation (annual %) | 14 | 6 |
| Unemployment (% of labour force) | 20 | 0 |
| Population (persons) | 20 | 0 |
| Trade (% of GDP) | 16 | 4 |
| FDI net inflows (% of GDP) | 4 | 16 |

The results show that no single simple baseline wins for every indicator.
The moving average performs better more often for GDP growth and FDI in this
particular holdout, while the naive forecast performs better more often for
inflation, unemployment, population, and trade.

## Interpretation limits

These are descriptive results for a small annual panel and one fixed
evaluation design. They are not evidence that either baseline is universally
superior, and they do not establish an operational early-warning capability.
The evaluation does not yet account for publication delays, data revisions,
structural breaks, alternative horizons, or uncertainty intervals. The
country-level win counts should not be read as a pooled accuracy score.
