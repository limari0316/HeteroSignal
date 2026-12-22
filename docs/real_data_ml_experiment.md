# Real-data GDP growth modelling experiment

## Target and features

The experiment predicts current-year GDP growth (NY.GDP.MKTP.KD.ZG) from macroeconomic observations dated before the target year. For each country, all six WDI indicators are shifted by one annual period. GDP growth lags two and three are also included. Country is one-hot encoded.

This design avoids using same-year macro indicators as predictors. Rows with missing lagged features are excluded rather than imputed. The refreshed WDI extract contains 520 possible country-year rows; after lag construction and complete-case filtering, 460 rows remain for modelling: 340 training rows through 2019 and 120 test rows from 2020–2025.

## Holdout evaluation

Five methods are evaluated on the same chronological holdout:

- Random Forest (200 trees).
- Extra Trees (200 trees, minimum leaf size 2).
- Gradient Boosting (100 shallow trees with Huber loss).
- Naive baseline: previous year's GDP growth.
- Moving-average baseline: mean of the previous three years of GDP growth.

| Model | Train rows | Test rows | MAE | RMSE | R² |
|---|---:|---:|---:|---:|---:|
| Extra Trees | 340 | 120 | 2.528 | 3.695 | 0.079 |
| Gradient Boosting | 340 | 120 | 2.712 | 3.824 | 0.013 |
| Random Forest | 340 | 120 | 2.886 | 4.002 | -0.081 |
| Three-year moving average | 340 | 120 | 3.379 | 4.496 | -0.365 |
| Naive (previous year) | 340 | 120 | 4.022 | 5.850 | -1.310 |

Extra Trees has the lowest aggregate MAE and RMSE on this holdout. Its R² is only 0.079, however, so the improvement is modest and does not establish a reliable forecasting model. Random Forest's R² is negative.

## Expanding-window temporal validation

Four successive three-year test windows are evaluated. Each model is trained only on observations dated before that window.

| Fold | Training data through | Test window |
|---|---:|---:|
| 1 | 2013 | 2014–2016 |
| 2 | 2016 | 2017–2019 |
| 3 | 2019 | 2020–2022 |
| 4 | 2022 | 2023–2025 |

The table below reports the unweighted mean of the four fold-level metrics. It is an average of fold metrics, not a pooled metric across all predictions.

| Model | Mean fold MAE | Mean fold RMSE |
|---|---:|---:|
| Gradient Boosting | 1.737 | 2.188 |
| Random Forest | 1.855 | 2.361 |
| Extra Trees | 1.888 | 2.462 |
| Three-year moving average | 2.225 | 2.696 |
| Naive (previous year) | 2.478 | 3.150 |

The best model changes by period. For 2023–2025, Gradient Boosting has the lowest MAE (1.022), while in 2020–2022 all models have substantially larger errors. This variation is a reason to avoid choosing a model based only on the aggregate holdout result.

## Feature importance

Random Forest permutation importance is calculated on the chronological holdout. The strongest positive mean importance values are:

| Feature | Mean increase in MAE | Standard deviation |
|---|---:|---:|
| Previous-year GDP growth | 0.273 | 0.134 |
| Previous-year inflation | 0.208 | 0.059 |
| GDP growth, three years earlier | 0.096 | 0.048 |
| Previous-year population | 0.043 | 0.030 |
| Previous-year trade (% GDP) | 0.025 | 0.020 |

Permutation importance is descriptive, not causal. Correlated macroeconomic variables can share or dilute importance. Negative importance values mean that shuffling a feature did not worsen error on this particular holdout; they do not imply that the variable is economically harmful.

## Reproducible outputs

The automated workflow writes:

- ml_gdp_growth_metrics.csv: holdout metrics for all five methods.
- ml_gdp_growth_predictions.csv: country-year actuals and predictions.
- ml_gdp_growth_metadata.json: feature design, split, sample sizes, model list, and caveats.
- ml_gdp_growth_diagnostics.csv: year-level and country-level MAE, RMSE, and signed mean error.
- ml_gdp_growth_temporal_validation.csv: fold-level expanding-window metrics.
- ml_gdp_growth_feature_importance.csv: Random Forest permutation importance.

## Interpretation limits

This is an exploratory benchmark, not a validated early-warning system. World Bank values are current-vintage historical observations; the experiment does not reconstruct data vintages or publication delays that would have been available to a forecaster at each historical date. The four temporal windows are useful robustness checks, but they do not simulate real-time information availability. The models should be tested across alternative indicator definitions, country composition, structural breaks, and forecast horizons before substantive predictive claims are made.
