# Updated real-data baseline results (WDI 2000–2025)

## Experiment design

The committed World Bank WDI extract contains 20 countries and six annual
indicators over the requested 2000–2025 period. The current extract has 3,115
non-null observations out of 3,120 possible country-indicator-year cells
(99.84% coverage). Four series contain gaps: U.S. inflation in 2025, U.S.
trade in 2025, Japan trade in 2025, and Luxembourg FDI in 2000–2001. Missing
observations are retained as missing; no values are imputed.

The baseline script evaluates each country-indicator series separately using
expanding-window, one-step-ahead forecasts:

- Minimum training history: 12 annual observations.
- Naive baseline: carry forward the last observed value.
- Moving-average baseline: mean of the last three observed values.
- Evaluation period: generally 2012–2025; series missing 2025 end at 2024,
  and Luxembourg FDI begins its evaluation period in 2014.
- Metrics: MAE and RMSE, calculated separately for each series and model.

The automated workflow produced 240 metric rows (120 series × two baselines)
and updated out-of-sample prediction records. Detailed outputs are
`data/processed/forecast_baseline_metrics.csv` and
`data/processed/forecast_baseline_predictions.csv`.

## Interpretation

No single simple baseline should be treated as universally superior. Errors
must be compared within each country-indicator series because units and scales
differ substantially. These results are descriptive benchmarks, not evidence
of an operational early-warning capability.

## Limitations

The extract is the current WDI vintage, which may revise historical values.
The experiment does not reconstruct publication delays or the information
available to a forecaster at each historical date. It also does not yet
provide uncertainty intervals or a full multi-horizon evaluation. The 2025
endpoint is available for most, but not all, country-indicator pairs; users
should consult `coverage_report.csv` before selecting a series.
