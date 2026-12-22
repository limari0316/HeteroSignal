"""Run a lagged-feature Random Forest benchmark on the real WDI country panel."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from sklearn.metrics import r2_score

from heterosignal.forecasting import evaluate_forecast
from heterosignal.modeling import run_random_forest_experiment

GDP_GROWTH = "NY.GDP.MKTP.KD.ZG"
INDICATORS = [
    GDP_GROWTH,
    "FP.CPI.TOTL.ZG",
    "SL.UEM.TOTL.ZS",
    "SP.POP.TOTL",
    "NE.TRD.GNFS.ZS",
    "BX.KLT.DINV.WD.GD.ZS",
]


def run_world_bank_ml_experiment(
    input_path: Path,
    metrics_output: Path,
    predictions_output: Path,
    metadata_output: Path,
    diagnostics_output: Path,
    *,
    test_fraction: float = 0.25,
    n_estimators: int = 200,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, object]]:
    """Predict current-year GDP growth from prior-year macro indicators.

    All macro features are lagged within country. The country identifier is
    one-hot encoded. Rows with incomplete lagged features are excluded rather
    than imputed. The model and naive/moving-average baselines share the same
    chronological holdout dates.
    """
    raw = pd.read_csv(input_path)
    required = {"country", "indicator", "date", "value"}
    missing = required.difference(raw.columns)
    if missing:
        raise ValueError(f"Input extract is missing columns: {sorted(missing)}")
    raw["date"] = pd.to_datetime(raw["date"], errors="raise")
    raw["value"] = pd.to_numeric(raw["value"], errors="raise")
    if raw[["country", "indicator", "date", "value"]].isna().any().any():
        raise ValueError("Country, indicator, date, and value must be non-missing")
    if raw.duplicated(["country", "indicator", "date"]).any():
        raise ValueError("Duplicate country-indicator-date observations found")

    available = set(raw["indicator"])
    missing_indicators = set(INDICATORS).difference(available)
    if missing_indicators:
        raise ValueError(f"Input extract is missing indicators: {sorted(missing_indicators)}")

    wide = (
        raw.pivot(index=["country", "date"], columns="indicator", values="value")
        .reset_index()
        .sort_values(["country", "date"], kind="stable")
        .reset_index(drop=True)
    )
    wide.columns.name = None

    lag_columns: list[str] = []
    for indicator in INDICATORS:
        lag_name = f"lag1_{indicator}"
        wide[lag_name] = wide.groupby("country", sort=False)[indicator].shift(1)
        lag_columns.append(lag_name)

    for lag in (2, 3):
        lag_name = f"lag{lag}_{GDP_GROWTH}"
        wide[lag_name] = wide.groupby("country", sort=False)[GDP_GROWTH].shift(lag)
        lag_columns.append(lag_name)

    target = "target_gdp_growth"
    wide[target] = wide[GDP_GROWTH]
    country_dummies = pd.get_dummies(wide["country"], prefix="country", dtype=int)
    frame = pd.concat([wide[["country", "date", target, *lag_columns]], country_dummies], axis=1)

    feature_columns = [*lag_columns, *country_dummies.columns.tolist()]
    rows_before_drop = len(frame)
    frame = frame.dropna(subset=[target, *feature_columns]).reset_index(drop=True)
    dropped_rows = rows_before_drop - len(frame)
    if frame.empty:
        raise ValueError("No complete lagged-feature rows remain for model evaluation")

    experiment = run_random_forest_experiment(
        frame,
        target=target,
        date_column="date",
        feature_columns=feature_columns,
        test_fraction=test_fraction,
        random_state=42,
        n_estimators=n_estimators,
    )
    ordered = frame.sort_values("date", kind="stable").reset_index(drop=True)
    test = ordered.loc[experiment.test_index].copy().reset_index(drop=True)
    actual = test[target].astype(float).reset_index(drop=True)

    random_forest_prediction = experiment.predictions.reset_index(drop=True)
    naive_prediction = test[f"lag1_{GDP_GROWTH}"].astype(float).reset_index(drop=True)
    moving_average_prediction = test[
        [f"lag1_{GDP_GROWTH}", f"lag2_{GDP_GROWTH}", f"lag3_{GDP_GROWTH}"]
    ].mean(axis=1).reset_index(drop=True)

    prediction_frames = []
    metrics_rows = []
    predictions_by_model = {
        "random_forest": random_forest_prediction,
        "naive": naive_prediction,
        "moving_average": moving_average_prediction,
    }
    for model_name, predicted in predictions_by_model.items():
        scores = evaluate_forecast(actual, predicted)
        metrics_rows.append(
            {
                "model": model_name,
                "n_train": len(experiment.train_index),
                "n_test": len(test),
                "train_end_date": (test["date"].min() - pd.DateOffset(years=1)).date().isoformat(),
                "test_start_date": test["date"].min().date().isoformat(),
                "test_end_date": test["date"].max().date().isoformat(),
                "mae": scores["mae"],
                "rmse": scores["rmse"],
                "r2": float(r2_score(actual, predicted)),
            }
        )
        prediction_frames.append(
            pd.DataFrame(
                {
                    "country": test["country"],
                    "date": test["date"].dt.strftime("%Y-%m-%d"),
                    "actual_gdp_growth": actual,
                    "predicted_gdp_growth": predicted,
                    "model": model_name,
                }
            )
        )

    metrics = pd.DataFrame(metrics_rows)
    predictions = pd.concat(prediction_frames, ignore_index=True).sort_values(
        ["date", "country", "model"]
    ).reset_index(drop=True)

    metrics_output.parent.mkdir(parents=True, exist_ok=True)
    predictions_output.parent.mkdir(parents=True, exist_ok=True)
    metadata_output.parent.mkdir(parents=True, exist_ok=True)
    metrics.to_csv(metrics_output, index=False)
    predictions.to_csv(predictions_output, index=False)

    diagnostic_rows = []
    for group_level, group_column in (("year", "date"), ("country", "country")):
        grouped = predictions.copy()
        grouped["group"] = (
            pd.to_datetime(grouped[group_column]).dt.year.astype(str)
            if group_level == "year"
            else grouped[group_column].astype(str)
        )
        for (group, model_name), part in grouped.groupby(["group", "model"], sort=True):
            errors = part["predicted_gdp_growth"].astype(float) - part["actual_gdp_growth"].astype(float)
            diagnostic_rows.append({
                "group_level": group_level,
                "group": group,
                "model": model_name,
                "n": len(part),
                "mae": float(errors.abs().mean()),
                "rmse": float((errors.pow(2).mean()) ** 0.5),
                "mean_error": float(errors.mean()),
            })
    diagnostics_output.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(diagnostic_rows).to_csv(diagnostics_output, index=False)

    metadata: dict[str, object] = {
        "experiment": "lagged macroeconomic features to predict annual GDP growth",
        "source_file": input_path.name,
        "target_indicator": GDP_GROWTH,
        "feature_indicators": INDICATORS,
        "feature_lag_design": {
            "all_indicators": [1],
            "gdp_growth_additional_lags": [2, 3],
        },
        "country_encoding": "one-hot",
        "test_fraction": test_fraction,
        "n_estimators": n_estimators,
        "random_state": 42,
        "rows_before_complete_case_filter": rows_before_drop,
        "rows_excluded_for_incomplete_lags": dropped_rows,
        "rows_used": len(frame),
        "n_countries": int(frame["country"].nunique()),
        "n_train": len(experiment.train_index),
        "n_test": len(experiment.test_index),
        "split_date": experiment.split_date.date().isoformat(),
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "caveat": (
            "Exploratory single chronological holdout using revised annual WDI data. "
            "Lagged features reduce direct look-ahead leakage but do not reproduce "
            "real-time data vintages or publication delays. Compare with simple "
            "baselines; this is not a validated early-warning model."
        ),
    }
    metadata_output.write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return metrics, predictions, metadata


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate a lagged-feature Random Forest on World Bank GDP growth."
    )
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--metrics-output", type=Path, required=True)
    parser.add_argument("--predictions-output", type=Path, required=True)
    parser.add_argument("--metadata-output", type=Path, required=True)
    parser.add_argument("--diagnostics-output", type=Path, required=True)
    parser.add_argument("--test-fraction", type=float, default=0.25)
    parser.add_argument("--n-estimators", type=int, default=200)
    args = parser.parse_args()

    metrics, predictions, metadata = run_world_bank_ml_experiment(
        args.input,
        args.metrics_output,
        args.predictions_output,
        args.metadata_output,
        args.diagnostics_output,
        test_fraction=args.test_fraction,
        n_estimators=args.n_estimators,
    )
    print(
        f"Evaluated {metadata['n_countries']} countries; "
        f"{metadata['n_train']} train rows, {metadata['n_test']} test rows; "
        f"wrote {len(metrics)} model metrics and {len(predictions)} predictions."
    )


if __name__ == "__main__":
    main()
