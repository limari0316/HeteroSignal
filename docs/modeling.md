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

## Real-data benchmark

The first lagged-feature Random Forest benchmark on the committed WDI panel is documented in [real-data ML experiment](real_data_ml_experiment.md). It predicts current-year GDP growth from lagged macro indicators and compares the same chronological holdout with naive and moving-average baselines. The first Random Forest result improved MAE/RMSE over both baselines but retained a negative R-squared, so it is not considered a validated model.

## Next steps

1. Extend the single holdout to multiple expanding-window folds and alternative horizons.
2. Audit historical publication delays and data revisions; use real-time data vintages if available.
3. Compare feature sets and country generalisation, and report uncertainty.
4. Evaluate model stability around structural breaks and outlier years.


## Expanding-window Random Forest evaluation utility

The reusable `run_rolling_origin_random_forest` function supports multiple
expanding-window folds. Each fold trains only on earlier dates and evaluates
a configurable number of subsequent dates. It returns fold-level MAE, RMSE,
and R-squared together with out-of-sample predictions. Tests verify the
temporal ordering and fold sizes on a synthetic panel.

This utility is available for future real-data experiments, but the currently
committed real-data result above remains the single chronological holdout.
No multi-fold real-data performance claim is made until a separately
reproducible run produces and documents those results.
