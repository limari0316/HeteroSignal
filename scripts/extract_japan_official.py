"""Normalize Japan's official CPI, unemployment and real GDP files."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from heterosignal.japan_official import (
    GDP_PROVIDER, LABOUR_PROVIDER, CPI_PROVIDER,
    normalize_japan_cpi, normalize_japan_unemployment, normalize_japan_real_gdp,
    write_japan_dataset,
)

RAW = Path("data/raw/japan")
OUT = Path("data/processed")
DATASETS = {
    "cpi": ("japan_cpi_2025_base_monthly.csv", normalize_japan_cpi,
            "japan_cpi_monthly_integrated.csv"),
    "labour": ("japan_labour_force_monthly_history.xlsx", normalize_japan_unemployment,
               "japan_unemployment_monthly_integrated.csv"),
    "gdp": ("japan_real_gdp_quarterly_sa.csv", normalize_japan_real_gdp,
            "japan_real_gdp_quarterly_integrated.csv"),
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    providers = {"cpi": CPI_PROVIDER, "labour": LABOUR_PROVIDER, "gdp": GDP_PROVIDER}
    summaries = {}
    for key, (filename, normalizer, output_name) in DATASETS.items():
        source_path = RAW / filename
        if not source_path.exists():
            raise FileNotFoundError(f"Missing Japan source file: {source_path}")
        frame = normalizer(source_path)
        output_path = OUT / output_name
        write_japan_dataset(frame, output_path)
        summaries[key] = {
            "country": "JPN",
            "provider": providers[key],
            "indicator": str(frame.iloc[0]["indicator"]),
            "unit": str(frame.iloc[0]["unit"]),
            "frequency": str(frame.iloc[0]["frequency"]),
            "index_base": None if frame.iloc[0]["index_base"] is None else str(frame.iloc[0]["index_base"]),
            "observations": len(frame),
            "first_date": frame["date"].min().strftime("%Y-%m-%d"),
            "last_date": frame["date"].max().strftime("%Y-%m-%d"),
            "first_value": float(frame.iloc[0]["value"]),
            "last_value": float(frame.iloc[-1]["value"]),
            "duplicate_dates": int(frame["date"].duplicated().sum()),
            "missing_date_or_value": int(frame[["date", "value"]].isna().any(axis=1).sum()),
            "output_file": str(output_path),
        }
    metadata = {
        "country": "JPN",
        "extracted_at_utc": datetime.now(timezone.utc).isoformat(),
        "method": "Official public downloadable CSV/XLSX files; no e-Stat API key required for these files",
        "series": summaries,
        "notes": [
            "CPI is the All items index, annual average 2025=100; it is not an inflation rate.",
            "Unemployment is the seasonally adjusted rate, both sexes, whole Japan.",
            "Real GDP is the expenditure-approach GDP series in chained 2020 prices, seasonally adjusted, annual-rate presentation.",
            "GDP dates use quarter-start months; frequency remains quarterly.",
            "Do not splice the 2025-base CPI series with historical CPI bases without explicit rebasing.",
        ],
    }
    (OUT / "japan_official_integrated.metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(metadata, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
