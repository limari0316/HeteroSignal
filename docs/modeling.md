# Supervised modelling baseline

## Model

`run_random_forest_experiment` provides an initial Random Forest regression
experiment using scikit-learn. The caller supplies a prepared table, a target,
a date column, and explicit numeric feature columns.

## Evaluation design

- Records are sorted chronologically.
- The final share of distinct dates is held out for testing.
- All rows from the same date remain on the same side of the split.
- No shuffling is performed.
- Missing and non-finite numeric values are rejected rather than silently
  imputed.
- MAE, RMSE, and R-squared are reported on the held-out portion.

The split is a simple chronological holdout, not rolling-origin validation.
Feature availability must be checked by the researcher: the utility cannot
know whether a supplied feature would have been available at prediction time.

## Interpretation

The included unit test uses generated values only to verify software behaviour.
It does not demonstrate predictive skill. No economic performance claim is
made. The model must be evaluated on sufficiently large, licensed, real data,
compared with naive and moving-average baselines, and assessed across multiple
time-based folds before any substantive interpretation.

## Next steps

1. Build a documented real-data dataset with stable country/indicator/date keys.
2. Define a forecasting target and its prediction horizon before feature design.
3. Audit each feature for publication delay and look-ahead leakage.
4. Use expanding-window or rolling-origin validation.
5. Compare against naive and moving-average baselines and report uncertainty.
