"""Integration tests for the initial CSV pipeline."""

from pathlib import Path

from heterosignal.pipeline import run_csv_pipeline


def test_sample_csv_pipeline_returns_standardised_data() -> None:
    sample_path = (
        Path(__file__).resolve().parents[1]
        / "data"
        / "sample"
        / "economic_indicators.csv"
    )

    data, report = run_csv_pipeline(sample_path)

    assert len(data) == 6
    assert list(data.columns) == [
        "country",
        "indicator",
        "date",
        "value",
        "unit",
        "source",
    ]
    assert report["row_count"] == 6
    assert report["total_missing_values"] == 0
    assert data["value"].dtype.kind in {"f", "i"}
