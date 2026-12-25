"""Extract Australian CPI and labour indicators from official RBA statistical tables."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests
from openpyxl import load_workbook

from heterosignal.rba_tables import normalize_rba_rows

OUT = Path("data/processed")
TABLES = [
    {
        "code": "G4",
        "url": "https://www.rba.gov.au/statistics/tables/xls/g04hist.xlsx",
        "series": {
            "GCPIAGM": "cpi_index_sep_2025_100",
            "GCPIAGYPM": "cpi_yoy_change",
            "GCPIAGMP": "cpi_monthly_change_original",
            "GCPIAGSAMP": "cpi_monthly_change_sa",
        },
    },
    {
        "code": "H5",
        "url": "https://www.rba.gov.au/statistics/tables/xls/h05hist.xlsx",
        "series": {
            "GLFSURSA": "unemployment_rate_sa",
            "GLFSURTR": "unemployment_rate_trend",
        },
    },
]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers.update({"User-Agent": "HeteroSignal/0.1 (official statistics research)"})
    frames = []
    metadata = {
        "country": "AUS",
        "provider": "Reserve Bank of Australia",
        "extracted_at_utc": datetime.now(timezone.utc).isoformat(),
        "tables": [],
        "observations": 0,
    }

    for table in TABLES:
        response = session.get(table["url"], timeout=60)
        response.raise_for_status()
        if not response.content.startswith(b"PK"):
            raise ValueError(f"RBA table {table['code']} did not return an XLSX workbook")

        workbook_path = OUT / f"rba_{table['code'].lower()}_source.xlsx"
        workbook_path.write_bytes(response.content)
        workbook = load_workbook(workbook_path, read_only=True, data_only=True)
        try:
            if "Data" not in workbook.sheetnames:
                raise ValueError(f"RBA workbook {table['code']} has no Data sheet")
            sheet = workbook["Data"]
            # Some RBA XLSX files declare an incorrect A1-only worksheet dimension.
            # Reset it so openpyxl streams the actual XML rows and columns.
            sheet.reset_dimensions()
            normalized = normalize_rba_rows(
                sheet.iter_rows(values_only=True),
                table_code=table["code"],
                source_url=table["url"],
                selected_series=table["series"],
            )
        finally:
            workbook.close()

        frames.append(normalized)
        metadata["tables"].append({
            "table_code": table["code"],
            "source_url": table["url"],
            "series": table["series"],
            "observations": len(normalized),
            "first_date": normalized["date"].min().strftime("%Y-%m-%d"),
            "last_date": normalized["date"].max().strftime("%Y-%m-%d"),
        })

    combined = pd.concat(frames, ignore_index=True).sort_values(["indicator", "date"])
    combined["date"] = combined["date"].dt.strftime("%Y-%m-%d")
    output_csv = OUT / "rba_australia_monthly_integrated.csv"
    combined.to_csv(output_csv, index=False)

    metadata["observations"] = len(combined)
    metadata["indicators"] = sorted(combined["indicator"].unique().tolist())
    metadata["first_date"] = combined["date"].min()
    metadata["last_date"] = combined["date"].max()
    (OUT / "rba_australia_monthly_integrated.metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\\n",
        encoding="utf-8",
    )
    print(json.dumps(metadata, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
