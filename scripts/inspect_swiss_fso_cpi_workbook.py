"""Inspect the Swiss FSO CPI workbook structure without changing observations."""
from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path
from openpyxl import load_workbook

source = Path("data/processed/swiss_fso_cpi_all_bases_source.xlsx")
out = Path("data/processed/swiss_fso_cpi_workbook_inspection.json")
if not source.exists():
    raise SystemExit(f"Missing downloaded workbook: {source}")
wb = load_workbook(source, read_only=True, data_only=True)
sheets = []
for ws in wb.worksheets:
    preview = []
    for row in ws.iter_rows(min_row=1, max_row=min(ws.max_row or 1, 12), values_only=True):
        preview.append([None if v is None else str(v)[:160] for v in row[:16]])
    sheets.append({
        "title": ws.title,
        "max_row": ws.max_row,
        "max_column": ws.max_column,
        "preview": preview,
    })
payload = {
    "country": "CHE",
    "provider": "Swiss Federal Statistical Office",
    "source_file": str(source),
    "source_file_bytes": source.stat().st_size,
    "inspected_at_utc": datetime.now(timezone.utc).isoformat(),
    "sheet_count": len(sheets),
    "sheets": sheets,
    "note": "Structural inspection only; no series values normalized yet."
}
out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"sheet_count": len(sheets), "sheets": [{"title":x["title"],"rows":x["max_row"],"columns":x["max_column"]} for x in sheets]}, ensure_ascii=False, indent=2))
