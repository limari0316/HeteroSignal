"""Build the supplementary national official observations table."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from heterosignal.national_observations import combine_official_observations
from heterosignal.national_source_adapters import load_validated_national_sources

DATA = Path("data/processed")
INPUTS = [
    DATA / "japan_cpi_monthly_integrated.csv",
    DATA / "japan_unemployment_monthly_integrated.csv",
    DATA / "japan_real_gdp_quarterly_integrated.csv",
]


def _period_coverage(frame: pd.DataFrame) -> tuple[int, int]:
    frequency = str(frame["frequency"].iloc[0])
    dates = pd.to_datetime(frame["date"], errors="raise")
    first, last = dates.min(), dates.max()
    if frequency == "monthly":
        first_index = first.year * 12 + first.month - 1
        last_index = last.year * 12 + last.month - 1
    elif frequency == "quarterly":
        first_index = first.year * 4 + (first.month - 1) // 3
        last_index = last.year * 4 + (last.month - 1) // 3
    elif frequency == "annual":
        first_index, last_index = first.year, last.year
    else:
        return len(frame), 0
    expected = last_index - first_index + 1
    return expected, expected - len(frame)


def main() -> None:
    national_source_frames = load_validated_national_sources(DATA)
    observations = combine_official_observations([*INPUTS, *national_source_frames])
    output = DATA / "national_official_observations.csv"
    observations.to_csv(output, index=False, date_format="%Y-%m-%d")

    series = []
    for (country, indicator), frame in observations.groupby(["country", "indicator"], sort=True):
        expected_periods, missing_periods = _period_coverage(frame)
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
