# Forecasting baseline methodology

HeteroSignal begins forecasting with transparent statistical baselines before introducing more complex machine-learning models.

## Implemented methods

- **Naive baseline:** every forecast equals the last observed value.
- **Moving-average baseline:** every forecast equals the mean of the last configurable number of observations.
- **Evaluation:** mean absolute error (MAE) and root mean squared error (RMSE) on aligned actual and predicted series.

The functions are implemented in src/heterosignal/forecasting.py.

## Why baselines first?

A complex model is useful only if it improves on simple alternatives under a fair evaluation design. Baselines make it possible to detect whether additional complexity contributes predictive value.

## Current limitations

These are deliberately simple level forecasts. They do not model seasonality, structural breaks, exogenous variables, uncertainty intervals, or multiple geographic groups. They are not yet a validated early-warning system.

## Evaluation protocol for future work

When real licensed data is selected, evaluation should use chronological splits or rolling-origin validation. Random shuffling is inappropriate for forecasting because it can leak future information into training. Metrics should be reported by indicator and geography, with a clearly stated forecast horizon and baseline comparison.

## Expanding-window evaluation

The `rolling_origin_evaluation` helper compares one-step naive and moving-average forecasts over sequential origins. At each origin, the model uses only observations strictly before the target period. It returns predictions and absolute/squared errors in long form for transparent model-wise aggregation.

This is a simple expanding-window evaluation, not a substitute for source-aware validation. Real economic series may have publication delays, revisions, seasonal patterns, and different frequencies that must be handled before comparing models.

## Real-data baseline experiment

`scripts/evaluate_world_bank_baselines.py` applies the expanding-window
one-step evaluation to each country-indicator series in the processed WDI
extract. The default experiment uses the first 12 available annual observations
as the minimum training history and compares the naive forecast with a
three-observation moving average. It writes:

- `forecast_baseline_metrics.csv`: MAE, RMSE, observation count, forecast
  count, and evaluated date range for each country-indicator-model group.
- `forecast_baseline_predictions.csv`: each out-of-sample prediction and its
  actual value and errors.

Metrics should be compared only within the same country-indicator series:
the six indicators have different units and scales. The current experiment
is a baseline benchmark, not a validated early-warning system, and it does
not establish performance on future years beyond the available extract.
Missing observations are not imputed; each series is evaluated from its first
available observation.

