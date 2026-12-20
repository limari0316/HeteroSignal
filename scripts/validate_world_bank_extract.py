"""Validate country-indicator coverage in a World Bank extract."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd


def build_coverage_report(config_path: Path, input_path: Path) -> pd.DataFrame:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    data = pd.read_csv(input_path)
    required = {"country", "indicator", "date", "value"}
    missing_columns = required.difference(data.columns)
    if missing_columns:
        raise ValueError(f"Extract is missing columns: {sorted(missing_columns)}")

    countries = config["country_codes_iso3"]
    indicators = [item["code"] for item in config["indicators"]]
    start_year, end_year = int(config["start_year"]), int(config["end_year"])
    expected_years = set(range(start_year, end_year + 1))

    data["year"] = pd.to_datetime(data["date"], errors="raise").dt.year
    if data.duplicated(["country", "indicator", "date"]).any():
        raise ValueError("Duplicate country-indicator-date observations found")
    if not set(data["country"]).issubset(countries):
        raise ValueError("Extract contains country codes outside the configuration")
    if not set(data["indicator"]).issubset(indicators):
        raise ValueError("Extract contains indicators outside the configuration")
    if not data["year"].between(start_year, end_year).all():
        raise ValueError("Extract contains observations outside the configured period")

    rows = []
    for country in countries:
        for indicator in indicators:
            observed = set(
                data.loc[
                    (data["country"] == country) & (data["indicator"] == indicator),
                    "year",
                ].astype(int)
            )
            absent = sorted(expected_years - observed)
            rows.append(
                {
                    "country": country,
                    "indicator": indicator,
                    "expected_years": len(expected_years),
                    "observed_years": len(observed),
                    "missing_years": ";".join(map(str, absent)),
                    "completeness_pct": round(
                        100 * len(observed) / len(expected_years), 2
                    ),
                }
            )

    report = pd.DataFrame(rows)
    if not (report["observed_years"] > 0).all():
        empty = report.loc[report["observed_years"] == 0, ["country", "indicator"]]
        raise ValueError(
            "No observations for configured country-indicator pairs: "
            + empty.to_dict(orient="records").__repr__()
        )
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = build_coverage_report(args.config, args.input)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    report.to_csv(args.output, index=False)
    print(
        f"Validated {len(report)} country-indicator pairs; "
        f"mean annual coverage: {report['completeness_pct'].mean():.1f}%"
    )


if __name__ == "__main__":
    main()
