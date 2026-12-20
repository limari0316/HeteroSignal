"""Evaluate committed rule-based signals against a manually annotated CSV."""

from __future__ import annotations

import argparse
from pathlib import Path

from heterosignal.text_evaluation import evaluate_text_signals
import pandas as pd


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate rule-based text signals against human labels."
    )
    parser.add_argument("--annotations", type=Path, required=True)
    parser.add_argument(
        "--predictions",
        type=Path,
        default=Path("data/processed/official_economic_text_signals.csv"),
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--threshold", type=float, default=0.0)
    args = parser.parse_args()

    for path in (args.annotations, args.predictions):
        if not path.is_file():
            parser.error(f"Input file does not exist: {path}")

    annotations = pd.read_csv(args.annotations)
    predictions = pd.read_csv(args.predictions)
    metrics = evaluate_text_signals(
        annotations,
        predictions,
        threshold=args.threshold,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    metrics.to_csv(args.output, index=False)
    print(metrics.to_string(index=False))
    print(f"Saved evaluation metrics to {args.output}")


if __name__ == "__main__":
    main()
