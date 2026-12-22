# Real-data GDP growth modelling experiment

## Target and features

The experiment predicts current-year GDP growth
(`NY.GDP.MKTP.KD.ZG`) from macroeconomic observations dated before the
target year. For each country, all six WDI indicators are shifted by one
annual period. GDP growth lags two and three are also included. Country is
one-hot encoded.

This design avoids using same-year macro indicators as predictors. Rows with
missing lagged features are excluded rather than imputed. The current WDI
extract has two missing early Luxembourg FDI observations, so the complete
case filter removes the affected lag rows.

## Evaluation

- Random Forest regression with a fixed random seed and 200 trees.
- Chronological holdout split by distinct year; the final 25% of dates are
  reserved for testing.
- Naive baseline: previous year's GDP growth.
- Moving-average baseline: mean of the previous three years of GDP growth.
- All three models are evaluated on exactly the same test rows using MAE,
  RMSE, and R-squared.

The automated data workflow writes:

- `ml_gdp_growth_metrics.csv`: one metric row per model.
- `ml_gdp_growth_predictions.csv`: country-year actuals and predictions for
  all three models.
- `ml_gdp_growth_metadata.json`: feature definition, split, sample sizes,
  excluded rows, and caveats.

## Interpretation limits

This is an exploratory benchmark, not a validated early-warning system.
World Bank values are current-vintage historical observations; the experiment
does not reconstruct the data vintages or publication delays that would have
been available to a forecaster at each historical date. One chronological
holdout is not enough to establish robust predictive performance. The model
must be compared across multiple rolling-origin folds and tested for
sensitivity to indicator definitions, country composition, and structural
breaks before any substantive claim is made.

## Updated result (WDI 2000–2025)

The automated run used 460 complete country-year rows across 20 countries
after lag construction, with 340 training rows and 120 chronological test
rows. The training period ends in 2019; the test period covers 2020–2025.
The latest metrics are:

| Model | MAE | RMSE | R² |
|---|---:|---:|---:|
| Random Forest | 2.886 | 4.002 | -0.081 |
| Naive (previous year) | 4.022 | 5.850 | -1.310 |
| Three-year moving average | 3.379 | 4.496 | -0.365 |

On this holdout, Random Forest has lower MAE and RMSE than both simple
baselines, but its R² remains negative. The result is an exploratory
benchmark, not evidence of a validated early-warning model. The expanded
holdout includes the pandemic-era shock and subsequent recovery years, so
results should be interpreted with particular care. More rolling-origin
folds, alternative horizons, and real-time data-vintage controls are needed.
