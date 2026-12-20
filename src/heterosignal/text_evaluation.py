"""Evaluate rule-based text signals against manually reviewed annotations."""

from __future__ import annotations

import pandas as pd
from sklearn.metrics import precision_recall_fscore_support

SIGNAL_CATEGORIES = (
    "inflation_pressure",
    "labour_weakness",
    "economic_slowdown",
)


def evaluate_text_signals(
    annotations: pd.DataFrame,
    predictions: pd.DataFrame,
    *,
    id_column: str = "document_id",
    threshold: float = 0.0,
) -> pd.DataFrame:
    """Compare positive rule-based scores with binary human-reviewed labels.

    Each annotation column must contain 0 (category absent) or 1 (category
    present). A rule-based score greater than *threshold* is treated as a
    positive prediction. Only annotated document IDs are evaluated.
    """
    if not isinstance(annotations, pd.DataFrame) or not isinstance(predictions, pd.DataFrame):
        raise TypeError("annotations and predictions must be pandas DataFrames")
    label_columns = list(SIGNAL_CATEGORIES)
    required_annotations = {id_column, *label_columns}
    required_predictions = {id_column, *label_columns}
    missing_annotations = required_annotations.difference(annotations.columns)
    missing_predictions = required_predictions.difference(predictions.columns)
    if missing_annotations:
        raise ValueError(f"Annotations are missing columns: {sorted(missing_annotations)}")
    if missing_predictions:
        raise ValueError(f"Predictions are missing columns: {sorted(missing_predictions)}")
    if annotations.empty:
        raise ValueError("At least one human annotation is required")
    if annotations[id_column].isna().any() or annotations[id_column].duplicated().any():
        raise ValueError("Annotation document IDs must be present and unique")
    if predictions[id_column].isna().any() or predictions[id_column].duplicated().any():
        raise ValueError("Prediction document IDs must be present and unique")

    missing_ids = set(annotations[id_column]) - set(predictions[id_column])
    if missing_ids:
        raise ValueError(f"No signal predictions found for annotated IDs: {sorted(missing_ids)}")

    joined = annotations[[id_column, *label_columns]].merge(
        predictions[[id_column, *label_columns]],
        on=id_column,
        how="left",
        validate="one_to_one",
        suffixes=("_human", "_rule"),
    )
    rows: list[dict[str, float | int | str]] = []
    for category in label_columns:
        human = pd.to_numeric(joined[f"{category}_human"], errors="raise")
        score = pd.to_numeric(joined[f"{category}_rule"], errors="raise")
        if human.isna().any() or not human.isin([0, 1]).all():
            raise ValueError(f"Human labels for {category} must be binary 0/1 values")
        if score.isna().any() or not score.map(lambda value: abs(float(value)) != float("inf")).all():
            raise ValueError(f"Rule scores for {category} must be finite and non-missing")
        predicted = (score > threshold).astype(int)
        precision, recall, f1, support = precision_recall_fscore_support(
            human.astype(int),
            predicted,
            average="binary",
            zero_division=0,
        )
        rows.append(
            {
                "category": category,
                "n_annotated": int(len(joined)),
                "human_positive": int(human.sum()),
                "rule_positive": int(predicted.sum()),
                "precision": float(precision),
                "recall": float(recall),
                "f1": float(f1),
                "support": int(support),
                "threshold": float(threshold),
            }
        )
    return pd.DataFrame(rows)
