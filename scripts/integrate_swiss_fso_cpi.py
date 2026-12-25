"""Build a single-base Swiss FSO CPI dataset for HeteroSignal integration."""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from heterosignal.swiss_fso import DEFAULT_INDEX_BASE, load_swiss_fso_cpi


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("data/processed/swiss_fso_cpi_monthly_long.csv"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/processed/swiss_fso_cpi_monthly_integrated.csv"),
    )
    parser.add_argument("--index-base", default=DEFAULT_INDEX_BASE)
    args = parser.parse_args()

    frame = load_swiss_fso_cpi(args.input, index_base=args.index_base)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(args.output, index=False)

    summary = {
        "dataset": "swiss_fso_cpi_monthly_integrated",
        "country": "CHE",
        "source": "Swiss Federal Statistical Office",
        "source_url": "https://dam-api.bfs.admin.ch/hub/api/dam/assets/37071044/master",
        "index_base": args.index_base,
        "frequency": "monthly",
        "indicator": str(frame["indicator"].iloc[0]),
        "unit": "index_points",
        "rows": int(len(frame)),
        "first_period": frame["date"].min().date().isoformat(),
        "last_period": frame["date"].max().date().isoformat(),
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "integration_note": (
            "This is a selected single-base CPI index series. It is compatible "
            "with HeteroSignal's country-indicator-date-value observation shape. "
            "It is not an inflation rate and is not appended to the annual WDI panel."
        ),
    }
    summary_path = args.output.with_name("swiss_fso_cpi_monthly_integrated.metadata.json")
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
