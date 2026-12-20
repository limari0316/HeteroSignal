from __future__ import annotations

import pandas as pd

from scripts.build_us_monthly_integration import build_us_monthly_integration


def test_build_us_monthly_integration_aligns_real_source_shapes(tmp_path) -> None:
    observations = pd.DataFrame(
        [
            {"country": "USA", "indicator": "cpi", "date": "2026-01-01", "value": 325.1},
            {"country": "USA", "indicator": "cpi", "date": "2026-02-01", "value": 325.5},
        ]
    )
    documents = pd.DataFrame(
        [
            {
                "document_id": "doc-1",
                "country": "USA",
                "published_at": "2026-01-15T12:00:00+00:00",
                "inflation_pressure": 1,
                "labour_weakness": 0,
                "economic_slowdown": 0,
            },
            {
                "document_id": "doc-2",
                "country": "CAN",
                "published_at": "2026-03-15T12:00:00+00:00",
                "inflation_pressure": 0,
                "labour_weakness": 1,
                "economic_slowdown": 0,
            },
        ]
    )
    observations_path = tmp_path / "bls.csv"
    documents_path = tmp_path / "rss.csv"
    output_path = tmp_path / "integrated.csv"
    observations.to_csv(observations_path, index=False)
    documents.to_csv(documents_path, index=False)

    metadata = build_us_monthly_integration(
        observations_path, documents_path, output_path
    )
    result = pd.read_csv(output_path)

    assert output_path.exists()
    assert output_path.with_suffix(".metadata.json").exists()
    assert metadata["both_source_rows"] == 1
    assert set(result["source_coverage"]) == {"both", "left_only", "right_only"}
    usa_january = result.loc[
        (result["country"] == "USA") & (result["period"] == "2026-01")
    ].iloc[0]
    assert usa_january["source_coverage"] == "both"
    assert usa_january["inflation_pressure"] == 1
