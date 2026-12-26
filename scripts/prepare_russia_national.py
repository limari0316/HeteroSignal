"""Extract Russia monthly inflation and policy-rate series from the Bank of Russia."""
from __future__ import annotations

import argparse
import html
import re
from io import BytesIO
from pathlib import Path
from urllib.parse import urljoin

import pandas as pd
import requests
from openpyxl import load_workbook

from heterosignal.national_observations import OFFICIAL_COLUMNS, combine_official_observations

PAGE_URL = "https://www.cbr.ru/eng/hd_base/infl/?UniDbQuery.From=01.09.2013&UniDbQuery.Posted=True&UniDbQuery.To=30.11.2026"
EXPECTED_HEADERS = ["Date", "Inflation, % YoY", "Key rate, % p.a.", "Inflation target, %"]
INDICATORS = {
    "Inflation, % YoY": ("inflation_yoy_monthly", "published monthly year-on-year CPI inflation rate; inflation source attributed by the Bank of Russia to Rosstat"),
    "Key rate, % p.a.": ("key_rate_month_end", "Bank of Russia key policy rate quoted as at the last day of each month"),
    "Inflation target, %": ("inflation_target", "published Bank of Russia inflation target"),
}


def parse_cbr_workbook(content: bytes, source_url: str) -> pd.DataFrame:
    workbook = load_workbook(BytesIO(content), read_only=True, data_only=True)
    try:
        if "Inflation and key rate" not in workbook.sheetnames:
            raise ValueError(f"Unexpected Bank of Russia workbook sheets: {workbook.sheetnames}")
        sheet = workbook["Inflation and key rate"]
        if hasattr(sheet, "reset_dimensions"):
            sheet.reset_dimensions()
        rows = sheet.iter_rows(values_only=True)
        header = [str(value).strip() if value is not None else "" for value in next(rows, ())]
        if header[:4] != EXPECTED_HEADERS:
            raise ValueError(f"Unexpected Bank of Russia workbook header: {header[:4]}")
        records = []
        for row_number, row in enumerate(rows, start=2):
            if not row or row[0] is None or str(row[0]).strip() == "":
                continue
            period = pd.to_datetime(str(row[0]).strip(), format="%m.%Y", errors="raise")
            for column, (indicator, description) in INDICATORS.items():
                column_index = EXPECTED_HEADERS.index(column)
                raw = row[column_index] if column_index < len(row) else None
                if raw is None or str(raw).strip() == "":
                    continue
                value = pd.to_numeric(raw, errors="raise")
                records.append({
                    "country": "RUS", "indicator": indicator, "date": period,
                    "value": float(value), "unit": "percent",
                    "source": "Bank of Russia (inflation source: Rosstat)",
                    "frequency": "monthly", "index_base": "",
                    "source_url": source_url, "aggregation": description,
                })
        frame = pd.DataFrame.from_records(records, columns=OFFICIAL_COLUMNS)
    finally:
        workbook.close()
    if frame.empty:
        raise ValueError("Bank of Russia workbook contains no monthly observations")
    if frame.duplicated(["country", "indicator", "date"]).any():
        raise ValueError("Bank of Russia workbook contains duplicate monthly observations")
    if frame.groupby("indicator").size().nunique() != 1:
        raise ValueError("Bank of Russia indicators have inconsistent monthly coverage")
    return combine_official_observations([frame])


def fetch_russia_series(session=requests) -> pd.DataFrame:
    response = session.get(PAGE_URL, timeout=60, headers={"User-Agent": "HeteroSignal/0.1"})
    response.raise_for_status()
    match = re.search(
        r"""href=["']([^"']*DownloadExcel[^"']*)["']""",
        response.text,
        flags=re.IGNORECASE,
    )
    if not match:
        raise ValueError("Bank of Russia page did not expose its official XLSX download link")
    workbook_url = urljoin(response.url, html.unescape(match.group(1)))
    workbook_response = session.get(workbook_url, timeout=60, headers={"User-Agent": "HeteroSignal/0.1"})
    workbook_response.raise_for_status()
    if not workbook_response.content.startswith(b"PK"):
        raise ValueError("Bank of Russia download is not an XLSX workbook")
    return parse_cbr_workbook(workbook_response.content, workbook_url)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=Path("data/processed"))
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    frame = fetch_russia_series()
    output = args.output_dir / "russia_national_observations.csv"
    frame.to_csv(output, index=False, date_format="%Y-%m-%d")
    print(frame.groupby("indicator").agg(
        observations=("value", "size"), first_date=("date", "min"), last_date=("date", "max")
    ).to_string())


if __name__ == "__main__":
    main()
