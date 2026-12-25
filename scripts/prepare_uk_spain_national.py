"""Download and normalize official UK and Spain CPI series."""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen

import pandas as pd

COLUMNS = [
    "country",
    "indicator",
    "date",
    "value",
    "unit",
    "source",
    "frequency",
    "index_base",
    "source_url",
    "aggregation",
]

ONS_URL = (
    "https://www.ons.gov.uk/file?uri=%2Feconomy%2Finflationandpriceindices"
    "%2Fdatasets%2Fconsumerpriceindices%2Fcurrent%2Fmm23.csv"
)
INE_INDEX_URL = (
    "https://servicios.ine.es/wstempus/js/EN/DATOS_SERIE/IPC251852"
    "?date=20000101:20251231&tip=AM"
)
INE_YOY_URL = (
    "https://servicios.ine.es/wstempus/js/EN/DATOS_SERIE/IPC251856"
    "?date=20000101:20251231&tip=AM"
)


def _download(url: str, accept: str) -> bytes:
    request = Request(
        url,
        headers={
            "Accept": accept,
            "User-Agent": "HeteroSignal official statistics integration/1.0",
        },
    )
    with urlopen(request, timeout=90) as response:
        if not 200 <= response.status < 300:
            raise RuntimeError(f"Official source returned HTTP {response.status}: {url}")
        return response.read()


def _validate_monthly(frame: pd.DataFrame, *, label: str, minimum_rows: int) -> None:
    if len(frame) < minimum_rows:
        raise ValueError(f"{label}: expected at least {minimum_rows} observations, got {len(frame)}")
    if frame["date"].duplicated().any():
        raise ValueError(f"{label}: duplicate monthly dates")
    if frame[["date", "value"]].isna().any().any():
        raise ValueError(f"{label}: missing dates or values")
    if not frame["date"].is_monotonic_increasing:
        raise ValueError(f"{label}: dates are not in ascending order")
    first = frame["date"].iloc[0]
    last = frame["date"].iloc[-1]
    expected = (last.year - first.year) * 12 + last.month - first.month + 1
    if len(frame) != expected:
        raise ValueError(
            f"{label}: monthly sequence is incomplete; expected {expected} periods, got {len(frame)}"
        )


def _parse_ons_mm23_csv(body: bytes, *, minimum_rows: int = 400) -> pd.DataFrame:
    reader = csv.reader(io.StringIO(body.decode("utf-8-sig")))
    header = next(reader, [])
    target = "CPI INDEX 00: ALL ITEMS 2015=100"
    matches = [index for index, name in enumerate(header) if name.strip() == target]
    if len(matches) != 1:
        raise ValueError(f"ONS MM23: expected exactly one {target!r} column, found {len(matches)}")
    value_column = matches[0]

    records: list[dict[str, object]] = []
    for row in reader:
        if not row or len(row) <= value_column:
            continue
        label = row[0].strip()
        try:
            period = datetime.strptime(label, "%Y %b")
        except ValueError:
            continue
        raw_value = row[value_column].strip()
        if not raw_value:
            continue
        try:
            value = float(raw_value)
        except ValueError as exc:
            raise ValueError(f"ONS MM23: non-numeric CPI value at {label}: {raw_value!r}") from exc
        if not math.isfinite(value):
            raise ValueError(f"ONS MM23: non-finite CPI value at {label}")
        records.append({"date": period, "value": value})

    frame = pd.DataFrame(records)
    if frame.empty:
        raise ValueError("ONS MM23: no monthly all-items CPI observations found")
    frame = frame.sort_values("date").reset_index(drop=True)
    frame["country"] = "GBR"
    frame["indicator"] = "cpi_all_items_2015_100"
    frame["unit"] = "index_points"
    frame["source"] = "Office for National Statistics (ONS)"
    frame["frequency"] = "monthly"
    frame["index_base"] = "2015=100"
    frame["source_url"] = ONS_URL
    frame["aggregation"] = (
        "published monthly UK all-items Consumer Prices Index level; "
        "CPI INDEX 00; reference year 2015=100; index level, not an inflation rate"
    )
    frame = frame[COLUMNS]
    _validate_monthly(frame, label="GBR ONS CPI", minimum_rows=minimum_rows)
    return frame


def _parse_ine_series_json(
    body: bytes,
    *,
    expected_code: str,
    expected_name: str,
    indicator: str,
    unit: str,
    index_base: str,
    aggregation: str,
    source_url: str,
    minimum_rows: int,
) -> pd.DataFrame:
    payload = json.loads(body.decode("utf-8-sig"))
    if str(payload.get("COD", "")) != expected_code:
        raise ValueError(
            f"INE series code mismatch: expected {expected_code}, got {payload.get('COD')!r}"
        )
    actual_name = str(payload.get("Nombre", "")).strip()
    if actual_name != expected_name:
        raise ValueError(
            f"INE series name mismatch: expected {expected_name!r}, got {actual_name!r}"
        )
    data = payload.get("Data")
    if not isinstance(data, list) or not data:
        raise ValueError(f"INE {expected_code}: no observations returned")

    records = []
    for item in data:
        if item.get("T3_TipoDato") != "Final value":
            raise ValueError(
                f"INE {expected_code}: non-final observation at {item.get('Fecha')!r}"
            )
        date_text = str(item.get("Fecha", ""))[:10]
        period = pd.to_datetime(date_text, format="%Y-%m-%d", errors="raise")
        value = float(item["Valor"])
        if not math.isfinite(value):
            raise ValueError(f"INE {expected_code}: non-finite value at {date_text}")
        records.append({"date": period, "value": value})

    frame = pd.DataFrame(records).sort_values("date").reset_index(drop=True)
    frame["country"] = "ESP"
    frame["indicator"] = indicator
    frame["unit"] = unit
    frame["source"] = "Instituto Nacional de Estadística (INE)"
    frame["frequency"] = "monthly"
    frame["index_base"] = index_base
    frame["source_url"] = source_url
    frame["aggregation"] = aggregation
    frame = frame[COLUMNS]
    _validate_monthly(frame, label=f"ESP INE {expected_code}", minimum_rows=minimum_rows)
    return frame


def prepare_uk_spain_observations() -> tuple[pd.DataFrame, pd.DataFrame]:
    ons_body = _download(ONS_URL, "text/csv")
    ine_index_body = _download(INE_INDEX_URL, "application/json")
    ine_yoy_body = _download(INE_YOY_URL, "application/json")

    uk = _parse_ons_mm23_csv(ons_body)
    spain_index = _parse_ine_series_json(
        ine_index_body,
        expected_code="IPC251852",
        expected_name="National. Overall index. Index.",
        indicator="cpi_all_items_2021_100",
        unit="index_points",
        index_base="2021=100",
        aggregation=(
            "published monthly national all-items CPI index; base 2021=100; "
            "final values; INE series IPC251852"
        ),
        source_url=INE_INDEX_URL,
        minimum_rows=250,
    )
    spain_yoy = _parse_ine_series_json(
        ine_yoy_body,
        expected_code="IPC251856",
        expected_name="National. Overall index. Annual change.",
        indicator="cpi_inflation_yoy_published_2021base",
        unit="percent",
        index_base="",
        aggregation=(
            "published monthly national all-items CPI annual-change rate; "
            "final values; INE series IPC251856; not recalculated from the index"
        ),
        source_url=INE_YOY_URL,
        minimum_rows=300,
    )
    spain = pd.concat([spain_index, spain_yoy], ignore_index=True)
    return uk, spain


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=Path("data/processed"))
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    uk, spain = prepare_uk_spain_observations()
    outputs = {
        "uk_national_observations.csv": uk,
        "spain_national_observations.csv": spain,
    }
    for filename, frame in outputs.items():
        path = args.output_dir / filename
        frame.to_csv(path, index=False, date_format="%Y-%m-%d")
        print(
            f"{filename}: {len(frame)} observations, "
            f"{frame['indicator'].nunique()} series, "
            f"{frame['date'].min().date()} to {frame['date'].max().date()}"
        )


if __name__ == "__main__":
    main()
