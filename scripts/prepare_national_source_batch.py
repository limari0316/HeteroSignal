"""Prepare validated Swiss, Australian and Canadian national observations."""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

COLUMNS = [
    "country", "indicator", "date", "value", "unit", "source",
    "frequency", "index_base", "source_url", "aggregation",
]


def _validate(frame: pd.DataFrame, country: str, expected_rows: int) -> pd.DataFrame:
    missing = sorted(set(COLUMNS) - set(frame.columns))
    if missing:
        raise ValueError(f"{country}: missing columns {missing}")
    result = frame[COLUMNS].copy()
    for column in ("country", "indicator", "unit", "source", "frequency", "source_url", "aggregation"):
        result[column] = result[column].fillna("").astype(str).str.strip()
    result["index_base"] = result["index_base"].fillna("").astype(str).str.strip()
    result["frequency"] = result["frequency"].str.lower()
    result["date"] = pd.to_datetime(result["date"], errors="raise")
    result["value"] = pd.to_numeric(result["value"], errors="raise")
    if len(result) != expected_rows:
        raise ValueError(f"{country}: expected {expected_rows} rows, received {len(result)}")
    if result["country"].ne(country).any():
        raise ValueError(f"{country}: unexpected country code in source file")
    required = ["country", "indicator", "date", "value", "unit", "source", "frequency", "source_url", "aggregation"]
    if result[required].isna().any().any():
        raise ValueError(f"{country}: missing required observation values")
    if result[required].astype(str).apply(lambda col: col.str.strip().eq("")).any().any():
        raise ValueError(f"{country}: blank required observation metadata")
    if result["value"].isna().any():
        raise ValueError(f"{country}: missing numeric observations")
    if not result["frequency"].isin(["monthly", "quarterly", "annual", "daily", "irregular"]).all():
        raise ValueError(f"{country}: unsupported frequency")
    if result.duplicated(["country", "indicator", "date"]).any():
        raise ValueError(f"{country}: duplicate country/indicator/date keys")
    if result.groupby("indicator")["frequency"].nunique().gt(1).any():
        raise ValueError(f"{country}: inconsistent frequency within indicator")
    return result.sort_values(["country", "indicator", "date"]).reset_index(drop=True)


def _source_file(root: Path, filename: str) -> Path:
    matches = list(root.rglob(filename))
    if len(matches) != 1:
        raise FileNotFoundError(f"Expected exactly one {filename} under {root}; found {len(matches)}")
    return matches[0]


def prepare_swiss(rba_dir: Path) -> pd.DataFrame:
    frame = pd.read_csv(_source_file(rba_dir, "swiss_fso_cpi_monthly_integrated.csv"))
    frame["index_base"] = "2020-12=100"
    frame["aggregation"] = "published monthly national all-items CPI index; December 2020=100"
    return _validate(frame, "CHE", 72)


def prepare_australia(rba_dir: Path) -> pd.DataFrame:
    frame = pd.read_csv(_source_file(rba_dir, "rba_australia_monthly_integrated.csv"))
    definitions = {
        "cpi_index_sep_2025_100": (
            "index_points", "September 2025=100",
            "published monthly all-groups CPI index; original series; September 2025=100",
        ),
        "cpi_monthly_change_original": (
            "percent", "",
            "published monthly all-groups CPI percentage change; original series",
        ),
        "cpi_monthly_change_sa": (
            "percent", "",
            "published monthly all-groups CPI percentage change; seasonally adjusted",
        ),
        "cpi_yoy_change": (
            "percent", "",
            "published monthly all-groups CPI year-ended percentage change",
        ),
        "unemployment_rate_sa": (
            "percent", "",
            "published monthly unemployment rate; seasonally adjusted",
        ),
        "unemployment_rate_trend": (
            "percent", "",
            "published monthly unemployment rate; trend series",
        ),
    }
    unknown = sorted(set(frame["indicator"]) - set(definitions))
    if unknown:
        raise ValueError(f"AUS: unrecognised RBA series: {unknown}")
    frame["unit"] = frame["indicator"].map(lambda key: definitions[key][0])
    frame["index_base"] = frame["indicator"].map(lambda key: definitions[key][1])
    frame["aggregation"] = frame["indicator"].map(lambda key: definitions[key][2])
    frame["frequency"] = frame["frequency"].str.lower()
    return _validate(frame, "AUS", 1282)


def prepare_brazil(rba_dir: Path) -> pd.DataFrame:
    """Preserve the official long-run IBGE IPCA index on its published base."""
    frame = pd.read_csv(_source_file(rba_dir, "ibge_ipca_monthly_integrated.csv"))
    frame["index_base"] = "1993-12=100"
    frame["aggregation"] = (
        "published monthly national IPCA index number; December 1993=100; "
        "index levels are not monthly inflation rates"
    )
    return _validate(frame, "BRA", 564)


def prepare_canada(canada_dir: Path) -> pd.DataFrame:
    definitions = {
        "statcan_canada_cpi_integrated.csv": (
            "cpi_all_items_2002_100",
            "published monthly all-items CPI index; 2002=100",
            1355,
        ),
        "statcan_canada_labour_integrated.csv": (
            "unemployment_rate_sa",
            "published monthly unemployment rate; seasonally adjusted",
            611,
        ),
        "statcan_canada_gdp_integrated.csv": (
            "real_gdp_chained_2017_sa_annual_rate",
            "published quarterly real GDP; chained 2017 Canadian dollars; seasonally adjusted at annual rates",
            263,
        ),
    }
    frames = []
    for filename, (expected_indicator, aggregation, expected_rows) in definitions.items():
        frame = pd.read_csv(_source_file(canada_dir, filename))
        if set(frame["indicator"]) != {expected_indicator}:
            raise ValueError(f"CAN: unexpected indicator in {filename}")
        frame["aggregation"] = aggregation
        frames.append(_validate(frame, "CAN", expected_rows))
    combined = pd.concat(frames, ignore_index=True)
    if combined.duplicated(["country", "indicator", "date"]).any():
        raise ValueError("CAN: duplicate keys across source tables")
    return combined.sort_values(["country", "indicator", "date"]).reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rba-dir", type=Path, required=True)
    parser.add_argument("--canada-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=Path("data/processed"))
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    outputs = {
        "switzerland_national_observations.csv": prepare_swiss(args.rba_dir),
        "australia_national_observations.csv": prepare_australia(args.rba_dir),
        "canada_national_observations.csv": prepare_canada(args.canada_dir),
        "brazil_national_observations.csv": prepare_brazil(args.rba_dir),
    }
    for filename, frame in outputs.items():
        path = args.output_dir / filename
        frame.to_csv(path, index=False, date_format="%Y-%m-%d")
        print(f"{filename}: {len(frame)} rows, {frame['indicator'].nunique()} series")


if __name__ == "__main__":
    main()
