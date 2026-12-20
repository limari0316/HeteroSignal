from __future__ import annotations

import pandas as pd
import pytest

from heterosignal.text_evaluation import evaluate_text_signals


def _frames():
    annotations = pd.DataFrame(
        {
            "document_id": ["a", "b", "c"],
            "inflation_pressure": [1, 0, 1],
            "labour_weakness": [0, 1, 0],
            "economic_slowdown": [0, 0, 1],
        }
    )
    predictions = pd.DataFrame(
        {
            "document_id": ["a", "b", "c"],
            "inflation_pressure": [2, -1, 1],
            "labour_weakness": [0, 1, 0],
            "economic_slowdown": [0, 0, 1],
        }
    )
    return annotations, predictions


def test_text_signal_evaluation_reports_binary_classification_metrics():
    annotations, predictions = _frames()

    result = evaluate_text_signals(annotations, predictions).set_index("category")

    assert result.loc["inflation_pressure", "precision"] == pytest.approx(1.0)
    assert result.loc["inflation_pressure", "recall"] == pytest.approx(1.0)
    assert result.loc["labour_weakness", "f1"] == pytest.approx(1.0)
    assert result.loc["economic_slowdown", "support"] == 1


def test_text_signal_evaluation_rejects_missing_prediction_ids():
    annotations, predictions = _frames()
    predictions = predictions.loc[predictions["document_id"] != "c"]

    with pytest.raises(ValueError, match="No signal predictions"):
        evaluate_text_signals(annotations, predictions)


def test_text_signal_evaluation_requires_binary_human_labels():
    annotations, predictions = _frames()
    annotations.loc[0, "inflation_pressure"] = 2

    with pytest.raises(ValueError, match="binary 0/1"):
        evaluate_text_signals(annotations, predictions)
