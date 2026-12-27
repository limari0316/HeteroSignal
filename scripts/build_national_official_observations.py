"""Build the supplementary national official observations table."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from heterosignal.national_observations import combine_official_observations, period_coverage_details
from heterosignal.national_source_adapters import load_validated_national_sources

DATA = Path("data/processed")
INPUTS = [
    DATA / "japan_cpi_monthly_integrated.csv",
    DATA / "japan_unemployment_monthly_integrated.csv",
    DATA / "japan_real_gdp_quarterly_integrated.csv",
]


def main() -> None:
    national_source_frames = load_validated_national_sources(DATA)
    observations = combine_official_observations([*INPUTS, *national_source_frames])
    output = DATA / "national_official_observations.csv"
    observations.to_csv(output, index=False, date_format="%Y-%m-%d")

    series = []
    for (country, indicator), frame in observations.groupby(["country", "indicator"], sort=True):
        expected_periods, missing_periods, missing_period_labels = period_coverage_details(frame)
        series.append({
            "country": country,
            "indicator": indicator,
            "frequency": str(frame["frequency"].iloc[0]),
            "unit": str(frame["unit"].iloc[0]),
            "index_base": str(frame["index_base"].iloc[0]) or None,
            "source": str(frame["source"].iloc[0]),
            "source_url": str(frame["source_url"].iloc[0]),
            "aggregation": str(frame["aggregation"].iloc[0]),
            "observations": int(len(frame)),
            "expected_periods_within_range": int(expected_periods),
            "missing_periods_within_range": int(missing_periods),
            "missing_period_labels": missing_period_labels,
            "first_date": frame["date"].min().date().isoformat(),
            "last_date": frame["date"].max().date().isoformat(),
        })

    metadata = {
        "dataset": "national_official_observations",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "rows": int(len(observations)),
        "countries": sorted(observations["country"].unique().tolist()),
        "series_count": len(series),
        "series": series,
        "vintage_tracking": {
            "snapshot_timestamp_field": "generated_at_utc",
            "source_release_timestamps_recorded": False,
            "historical_source_vintages_preserved": False,
            "revision_deltas_available": False,
            "interpretation": (
                "This is a single assembled snapshot. generated_at_utc records assembly time, "
                "not each publisher's release time or source retrieval time. Historical source "
                "vintages and revision deltas cannot be reconstructed from this dataset alone."
            ),
        },
        "policy": (
            "Supplementary national-source layer. It preserves native frequency, "
            "units, index bases and source URLs. It does not replace the annual WDI panel."
        ),
    }
    (DATA / "national_official_observations.metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(metadata, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
