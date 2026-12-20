"""Run the synthetic end-to-end feature-integration demonstration.

From the repository root:
    python examples/run_demo.py
"""

from pathlib import Path

import pandas as pd

from heterosignal.feature_integration import build_integrated_features


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    observations = pd.read_csv(ROOT / "data/sample/economic_indicators.csv")
    documents = pd.read_csv(ROOT / "data/sample/economic_news_aligned_sample.csv")
    integrated = build_integrated_features(observations, documents)

    print("HeteroSignal synthetic country-month feature table")
    print("All inputs are fictional demonstration data.\n")
    print(integrated.to_string(index=False))


if __name__ == "__main__":
    main()
