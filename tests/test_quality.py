"""Tests for descriptive data quality diagnostics."""

import pandas as pd
import pytest

from heterosignal.quality import build_quality_report


def test_quality_report_counts_missing_and_duplicate_rows() -> None:
    data = pd.DataFrame(
        {
            "country": ["A", "A", "B"],
            "value": [1.2, 1.2, None],
        }
    )

    report = build_quality_report(data)

    assert report["row_count"] == 3
    assert report["column_count"] == 2
    assert report["total_missing_values"] == 1
    assert report["missing_values_by_column"] == {"country": 0, "value": 1}
    assert report["duplicate_rows"] == 1


def test_quality_report_handles_empty_dataframe() -> None:
    report = build_quality_report(pd.DataFrame())

    assert report["row_count"] == 0
    assert report["column_count"] == 0
    assert report["total_missing_values"] == 0


def test_quality_report_rejects_non_dataframe_input() -> None:
    with pytest.raises(TypeError, match="pandas DataFrame"):
        build_quality_report([1, 2, 3])  # type: ignore[arg-type]
