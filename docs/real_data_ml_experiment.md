# Real-data GDP growth modelling experiment

## Target and features

The experiment predicts current-year GDP growth (`NY.GDP.MKTP.KD.ZG`) from macroeconomic observations dated before the target year. For each country, all six WDI indicators are shifted by one annual period. GDP growth lags two and three are also included. Country is one-hot encoded.

This design avoids using same-year macro indicators as predictors. Rows with missing lagged features are excluded rather than imputed. The refreshed WDI extract has two missing early Luxembourg FDI observations and three missing 2025 observations in other country-indicator series; only missing values that affect the model's lagged features are excluded from this GDP-growth experiment.

## Evaluation

- Random Forest regression with a fixed random seed and 200 trees.
- Chronological holdout split by distinct year; the final 25% of dates are reserved for testing.
- Naive baseline: previous year's GDP growth.
- Moving-average baseline: mean of the previous three years of GDP growth.
- All three models are evaluated on exactly the same test rows using MAE, RMSE, and R-squared.

The automated data workflow writes:

- `ml_gdp_growth_metrics.csv`: one metric row per model.
- `ml_gdp_growth_predictions.csv`: country-year actuals and predictions for all three models.
- `ml_gdp_growth_metadata.json`: feature definition, split, sample sizes, excluded rows, and caveats.\n- `ml_gdp_growth_diagnostics.csv`: year-level and country-level MAE, RMSE, and signed mean error for each model.

## Latest refreshed result

The 2000–2025 WDI extract contains 520 possible country-year rows (20 countries × 26 years). After lag construction and complete-case filtering, 460 rows remain for modelling: 340 training rows through 2019 and 120 test rows from 2020–2025. The first three years of each country series supply lag history rather than direct target rows.

| Model | Train rows | Test rows | MAE | RMSE | R² |
|---|---:|---:|---:|---:|---:|
| Random Forest | 340 | 120 | 2.886 | 4.002 | -0.081 |
| Naive (previous year) | 340 | 120 | 4.022 | 5.850 | -1.310 |
| Three-year moving average | 340 | 120 | 3.379 | 4.496 | -0.365 |

On this chronological holdout, the Random Forest has lower MAE and RMSE than both simple baselines. Its R² remains negative, however, so it still does not explain test-set variation well relative to a constant-mean predictor. The result is a modest improvement over the earlier 2018–2023 holdout, not evidence of a validated forecasting system.

## Interpretation limits

This is an exploratory benchmark, not a validated early-warning system. World Bank values are current-vintage historical observations; the experiment does not reconstruct the data vintages or publication delays that would have been available to a forecaster at each historical date. Year-level diagnostics show whether errors are concentrated in particular periods; country-level diagnostics reveal cross-country variation. One chronological holdout is not enough to establish robust predictive performance. The model should be compared across multiple rolling-origin folds and tested for sensitivity to indicator definitions, country composition, structural breaks, and forecast horizons before any substantive claim is made.


## Expanded model comparison and temporal validation

The GDP-growth experiment compares Random Forest, Extra Trees, and Gradient Boosting against the naive last-year and three-year moving-average baselines on the same chronological holdout. It also runs expanding-window validation using successive three-year test blocks beginning in 2014, 2017, 2020, and 2023 where the available panel permits. Each fold trains only on earlier years. Fold-level metrics are stored in `ml_gdp_growth_temporal_validation.csv`.

Random Forest permutation importance is calculated on the chronological holdout and stored in `ml_gdp_growth_feature_importance.csv`. It is used for interpretation only, not feature selection or tuning. Correlated macroeconomic indicators can share or dilute importance. Country indicators are included, and importance does not imply causality.

The scheduled workflow supplies all output paths. These experiments still use revised historical WDI values and do not simulate publication-vintage availability.


## Expanded model comparison and temporal validation

The GDP-growth experiment compares Random Forest, Extra Trees, and Gradient Boosting against the naive last-year and three-year moving-average baselines on the same chronological holdout. It also runs expanding-window validation using successive three-year test blocks beginning in 2014, 2017, 2020, and 2023 where the available panel permits. Each fold trains only on earlier years. Fold-level metrics are stored in `ml_gdp_growth_temporal_validation.csv`.

Random Forest permutation importance is calculated on the chronological holdout and stored in `ml_gdp_growth_feature_importance.csv`. It is used for interpretation only, not feature selection or tuning. Correlated macroeconomic indicators can share or dilute importance. Country indicators are included, and importance does not imply causality.

The scheduled workflow supplies all output paths. These experiments still use revised historical WDI values and do not simulate publication-vintage availability.
