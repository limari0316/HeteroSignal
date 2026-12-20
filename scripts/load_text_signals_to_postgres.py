"""Load a derived text-signal CSV into PostgreSQL without storing article text."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import pandas as pd

from heterosignal.database import load_text_documents_and_signals


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Persist document provenance and derived signals to PostgreSQL."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("data/processed/official_economic_text_signals.csv"),
        help="CSV containing document metadata and precomputed signal columns.",
    )
    parser.add_argument(
        "--method-name",
        default="multilingual_rule_lexicon",
        help="Identifier for the signal extraction method.",
    )
    parser.add_argument(
        "--method-version",
        default="1.0",
        help="Version identifier for the signal extraction method.",
    )
    args = parser.parse_args()

    connection_url = os.getenv("HETEROSIGNAL_DATABASE_URL")
    if not connection_url:
        parser.error("Set HETEROSIGNAL_DATABASE_URL to a PostgreSQL connection URL.")
    if not args.input.is_file():
        parser.error(f"Input CSV does not exist: {args.input}")

    documents = pd.read_csv(args.input)
    result = load_text_documents_and_signals(
        connection_url,
        documents,
        method_name=args.method_name,
        method_version=args.method_version,
    )
    print(
        "Loaded "
        f"{result['document_count']} documents and "
        f"{result['signal_count']} signal records from "
        f"{result['source_count']} publishers."
    )


if __name__ == "__main__":
    main()
