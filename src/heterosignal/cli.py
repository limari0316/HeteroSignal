"""Command-line entry points for reproducible HeteroSignal data retrieval."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from heterosignal.world_bank import download_world_bank_countries, download_world_bank_indicators


def fetch_world_bank(
    *,
    country: str | None = None,
    countries: list[str] | None = None,
    indicators: list[str],
    start_year: int,
    end_year: int,
    output: str | Path,
    indicator_units: dict[str, str] | None = None,
    indicator_metadata: list[dict[str, str]] | None = None,
) -> Path:
    """Download a documented World Bank extract and write CSV plus metadata."""

    destination = Path(output)
    if destination.suffix.lower() != ".csv":
        raise ValueError("output path must have a .csv extension")
    destination.parent.mkdir(parents=True, exist_ok=True)

    selected_countries = [code.upper() for code in (countries or ([country] if country else []))]
    if not selected_countries:
        raise ValueError("provide country or countries")
    if len(selected_countries) == 1:
        observations = download_world_bank_indicators(
            selected_countries[0], indicators, start_year, end_year
        )
    else:
        observations = download_world_bank_countries(
            selected_countries, indicators, start_year, end_year
        )
    if indicator_units:
        missing_unit = observations["unit"].fillna("").astype(str).str.strip().eq("")
        observations.loc[missing_unit, "unit"] = (
            observations.loc[missing_unit, "indicator"].map(indicator_units).fillna("")
        )
    observations.to_csv(destination, index=False)

    metadata = {
        "source": "The World Bank Indicators API v2",
        "api_root": "https://api.worldbank.org/v2",
        "world_bank_dataset": "World Development Indicators (WDI)",
        "world_bank_source_id": 2,
        "country_codes": selected_countries,
        "indicator_codes": indicators,
        "indicator_metadata": indicator_metadata or [],
        "start_year": start_year,
        "end_year": end_year,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "row_count": len(observations),
        "output_file": destination.name,
        "note": (
            "Review indicator metadata, source notes, units, frequency, and "
            "applicable licence or third-party restrictions before analysis."
        ),
    }
    metadata_path = destination.with_suffix(".metadata.json")
    metadata_path.write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return destination


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="heterosignal",
        description="Retrieve and prepare heterogeneous economic data.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    world_bank = subparsers.add_parser(
        "fetch-world-bank",
        help="download annual observations from the World Bank Indicators API",
    )
    world_bank.add_argument(
        "--config",
        help="JSON configuration file containing country_codes_iso3, indicators, and year range",
    )
    world_bank.add_argument(
        "--countries",
        "--country",
        dest="countries",
        help="comma-separated ISO3 codes (used when --config is not supplied)",
    )
    world_bank.add_argument(
        "--indicators",
        help="comma-separated World Bank indicator codes (used when --config is not supplied)",
    )
    world_bank.add_argument("--start-year", type=int)
    world_bank.add_argument("--end-year", type=int)
    world_bank.add_argument("--output", required=True, help="destination CSV path")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.command == "fetch-world-bank":
        if args.config:
            configuration = json.loads(Path(args.config).read_text(encoding="utf-8"))
            countries = configuration["country_codes_iso3"]
            indicators = [item["code"] for item in configuration["indicators"]]
            indicator_units = {
                item["code"]: item["unit"]
                for item in configuration["indicators"]
                if item.get("unit")
            }
            indicator_metadata = configuration["indicators"]
            start_year = int(configuration["start_year"])
            end_year = int(configuration["end_year"])
        else:
            if not all([args.countries, args.indicators, args.start_year, args.end_year]):
                raise SystemExit(
                    "Provide --config or all of --countries, --indicators, "
                    "--start-year, and --end-year."
                )
            countries = [code.strip() for code in args.countries.split(",") if code.strip()]
            indicators = [code.strip() for code in args.indicators.split(",") if code.strip()]
            indicator_units = {}
            indicator_metadata = []
            start_year = args.start_year
            end_year = args.end_year

        output = fetch_world_bank(
            countries=countries,
            indicators=indicators,
            start_year=start_year,
            end_year=end_year,
            output=args.output,
            indicator_units=indicator_units,
            indicator_metadata=indicator_metadata,
        )
        print(f"Saved World Bank observations to {output}")
        print(f"Saved retrieval metadata to {output.with_suffix('.metadata.json')}")


if __name__ == "__main__":
    main()
