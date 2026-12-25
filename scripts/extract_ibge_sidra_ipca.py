"""Download and normalize the complete IBGE SIDRA historical IPCA index."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import requests

from heterosignal.ibge_sidra import SOURCE_URL, normalize_ibge_ipca

OUT = Path("data/processed")
OUT.mkdir(parents=True, exist_ok=True)
HEADERS = {"User-Agent": "HeteroSignal/0.1 (official-statistics research)"}


def main() -> None:
    response = requests.get(SOURCE_URL, headers=HEADERS, timeout=90)
    response.raise_for_status()
    rows = response.json()
    raw_path = OUT / "ibge_sidra_ipca_source.json"
    raw_path.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")

    normalized = normalize_ibge_ipca(rows)
    output = OUT / "ibge_ipca_monthly_integrated.csv"
    normalized.to_csv(output, index=False, date_format="%Y-%m-%d")
    metadata = {
        "country": "BRA",
        "provider": "Brazilian Institute of Geography and Statistics (IBGE)",
        "dataset": "SIDRA table 1737, variable 2266",
        "indicator": "ipca_index_1993_12",
        "unit": "index_points",
        "frequency": "monthly",
        "index_base": "1993-12-01",
        "source_url": SOURCE_URL,
        "extracted_at_utc": datetime.now(timezone.utc).isoformat(),
        "observations": len(normalized),
        "first_date": normalized["date"].min().strftime("%Y-%m-%d"),
        "last_date": normalized["date"].max().strftime("%Y-%m-%d"),
        "first_value": float(normalized.iloc[0]["value"]),
        "last_value": float(normalized.iloc[-1]["value"]),
        "raw_file": str(raw_path),
        "normalized_file": str(output),
        "notes": "Index level only; not a monthly inflation rate. No rebasing or cross-base splicing performed.",
    }
    (OUT / "ibge_ipca_monthly_integrated.metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8"
    )
    print(json.dumps(metadata, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
