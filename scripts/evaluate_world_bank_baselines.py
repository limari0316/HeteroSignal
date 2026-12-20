"""Evaluate transparent one-step forecasting baselines on a processed WDI extract."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from heterosignal.forecasting import rolling_origin_evaluation


def evaluate_world_bank_baselines(
    input_path: Path,
    metrics_output: Path,
    predictions_output: Path,
    *,
    min_train_size: int = 12,
    moving_average_window: int = 3,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Evaluate naive and moving-average forecasts by country and indicator.

    Each series is evaluated independently in chronological order. Missing
    observations are not filled; the current extract omits null API values, so
    a series begins at its first available observation.
    """
    data = pd.read_csv(input_path)
    required = {"country", "indicator", "date", "value"}
    missing = required.difference(data.columns)
    if missing:
        raise ValueError(f"Input extract is missing columns: {sorted(missing)}")

    data["date"] = pd.to_datetime(data["date"], errors="raise")
    data["value"] = pd.to_numeric(data["value"], errors="raise")
    if data[["country", "indicator", "date", "value"]].isna().any().any():
        raise ValueError("Country, indicator, date, and value must be non-missing")
    if data.duplicated(["country", "indicator", "date"]).any():
        raise ValueError("Duplicate country-indicator-date observations found")

    metric_rows: list[dict[str, object]] = []
    prediction_frames: list[pd.DataFrame] = []

    for (country, indicator), group in data.groupby(["country", "indicator"], sort=True):
        series_frame = group.sort_values("date").reset_index(drop=True)
        values = series_frame["value"]
        if len(values) <= min_train_size:
            raise ValueError(
                f"Series {country}/{indicator} has {len(values)} observations; "
                f"need more than min_train_size={min_train_size}"
            )

        evaluated = rolling_origin_evaluation(
            values,
            min_train_size=min_train_size,
            moving_average_window=moving_average_window,
        )
        evaluated["country"] = country
        evaluated["indicator"] = indicator
        evaluated["target_date"] = evaluated["origin_index"].map(
            series_frame["date"].dt.strftime("%Y-%m-%d")
        )
        prediction_frames.append(evaluated)

        for model, model_rows in evaluated.groupby("model", sort=True):
            metric_rows.append(
                {
                    "country": country,
                    "indicator": indicator,
                    "model": model,
                    "n_observations": len(series_frame),
                    "n_forecasts": len(model_rows),
                    "first_forecast_date": model_rows["target_date"].min(),
                    "last_forecast_date": model_rows["target_date"].max(),
                    "mae": float(model_rows["absolute_error"].mean()),
                    "rmse": float(model_rows["squared_error"].mean() ** 0.5),
                }
            )

    metrics = pd.DataFrame(metric_rows).sort_values(
        ["indicator", "country", "model"]
    ).reset_index(drop=True)
    predictions = pd.concat(prediction_frames, ignore_index=True).sort_values(
        ["indicator", "country", "origin_index", "model"]
    ).reset_index(drop=True)

    metrics_output.parent.mkdir(parents=True, exist_ok=True)
    predictions_output.parent.mkdir(parents=True, exist_ok=True)
    metrics.to_csv(metrics_output, index=False)
    predictions.to_csv(predictions_output, index=False)
    return metrics, predictions


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate naive and moving-average baselines on WDI observations."
    )
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--metrics-output", required=True, type=Path)
    parser.add_argument("--predictions-output", required=True, type=Path)
    parser.add_argument("--min-train-size", type=int, default=12)
    parser.add_argument("--moving-average-window", type=int, default=3)
    args = parser.parse_args()

    metrics, predictions = evaluate_world_bank_baselines(
        args.input,
        args.metrics_output,
        args.predictions_output,
        min_train_size=args.min_train_size,
        moving_average_window=args.moving_average_window,
    )
    print(
        f"Evaluated {metrics[['country', 'indicator']].drop_duplicates().shape[0]} "
        f"country-indicator series; wrote {len(metrics)} metric rows and "
        f"{len(predictions)} rolling-origin predictions."
    )


if __name__ == "__main__":
    main()
