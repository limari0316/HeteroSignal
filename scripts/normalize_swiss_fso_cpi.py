"""Normalize Swiss FSO CPI indexation tables without mixing index bases."""
from __future__ import annotations
import csv, json
from datetime import date, datetime, timezone
from pathlib import Path
from openpyxl import load_workbook

SOURCE=Path("data/processed/swiss_fso_cpi_all_bases_source.xlsx")
OUT=Path("data/processed")
SOURCE_URL="https://dam-api.bfs.admin.ch/hub/api/dam/assets/37071044/master"
FIELDS=["country","provider","source_url","frequency","period","index_base","index_value","unit"]

def as_date(v):
    if isinstance(v, datetime): return v.date()
    if isinstance(v, date): return v
    return None

def extract_sheet(ws, frequency):
    it=ws.iter_rows(values_only=True)
    next(it,None); next(it,None); next(it,None)
    header=next(it,None)
    if not header: raise ValueError(f"{ws.title}: missing header")
    bases=[(i,as_date(v)) for i,v in enumerate(header) if i>0 and as_date(v)]
    if not bases: raise ValueError(f"{ws.title}: no dated index-base columns")
    out=[]
    for row in it:
        if not row or row[0] is None: continue
        if frequency=="monthly":
            d=as_date(row[0])
            if d is None: continue
            period=d.isoformat()
        else:
            if not isinstance(row[0],(int,float)): continue
            period=str(int(row[0]))
        for col,base in bases:
            value=row[col] if col<len(row) else None
            if isinstance(value,(int,float)) and not isinstance(value,bool):
                out.append(dict(country="CHE",provider="Swiss Federal Statistical Office",
                    source_url=SOURCE_URL,frequency=frequency,period=period,
                    index_base=base.isoformat(),index_value=value,unit="index_points"))
    return out

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if not SOURCE.exists(): raise FileNotFoundError(SOURCE)
    wb=load_workbook(SOURCE,read_only=True,data_only=True)
    monthly=extract_sheet(wb["Index_m"],"monthly")
    annual=extract_sheet(wb["Index_y"],"annual")
    wb.close()
    if not monthly or not annual:
        raise ValueError(f"Empty extraction: monthly={len(monthly)}, annual={len(annual)}")
    for name,rows in [("swiss_fso_cpi_monthly_long.csv",monthly),("swiss_fso_cpi_annual_long.csv",annual)]:
        with (OUT/name).open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
    summary={"country":"CHE","provider":"Swiss Federal Statistical Office","source_url":SOURCE_URL,
      "generated_at_utc":datetime.now(timezone.utc).isoformat(),
      "monthly":{"file":"data/processed/swiss_fso_cpi_monthly_long.csv","rows":len(monthly),
        "first_period":min(r["period"] for r in monthly),"last_period":max(r["period"] for r in monthly),
        "index_bases":sorted({r["index_base"] for r in monthly})},
      "annual":{"file":"data/processed/swiss_fso_cpi_annual_long.csv","rows":len(annual),
        "first_period":min(r["period"] for r in annual),"last_period":max(r["period"] for r in annual),
        "index_bases":sorted({r["index_base"] for r in annual})},
      "methodology":"Long-form observations preserve each original index base as a separate dimension. Monthly and annual observations are separate. No inflation rates are inferred. Values from different bases must not be concatenated as one continuous series."}
    (OUT/"swiss_fso_cpi_extraction_summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
