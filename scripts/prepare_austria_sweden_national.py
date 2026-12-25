"""Download and normalize official Austria and Sweden national statistics."""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import time
from datetime import datetime
from http.client import RemoteDisconnected
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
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

AUT_2020_URL = "https://data.statistik.gv.at/data/OGD_vpi20c18_VPI_2020COICOP18_1.csv"
AUT_2025_URL = "https://data.statistik.gv.at/data/OGD_vpi25c18_VPI_2025COICOP18_1.csv"
SCB_BASE = "https://api.scb.se/OV0104/v2beta/api/v2"

SCB_TABLES = {
    "cpi": "TAB6596",
    "lfs": "TAB6387",
    "gdp": "TAB3102",
}

def _download(url: str, accept: str = "application/json") -> bytes:
    request = Request(
        url,
        headers={
            "Accept": accept,
            "User-Agent": "HeteroSignal official statistics integration/1.0",
        },
    )
    for attempt in range(1, 4):
        try:
            with urlopen(request, timeout=120) as response:
                if not 200 <= response.status < 300:
                    raise RuntimeError(f"Official source returned HTTP {response.status}: {url}")
                return response.read()
        except HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")[:500]
            if exc.code in {429, 500, 502, 503, 504} and attempt < 3:
                time.sleep(attempt * 2)
                continue
            raise RuntimeError(
                f"Official source returned HTTP {exc.code} for {url}; response: {body}"
            ) from exc
        except (URLError, RemoteDisconnected, TimeoutError, ConnectionError) as exc:
            if attempt < 3:
                time.sleep(attempt * 2)
                continue
            raise RuntimeError(
                f"Official source connection failed after {attempt} attempts for {url}: {exc}"
            ) from exc
    raise RuntimeError(f"Official source request exhausted retries: {url}")


def _parse_number(raw: str, *, label: str) -> float:
    try:
        value = float(raw.strip().replace(",", "."))
    except ValueError as exc:
        raise ValueError(f"{label}: non-numeric value {raw!r}") from exc
    if not math.isfinite(value):
        raise ValueError(f"{label}: non-finite value {raw!r}")
    return value


def _validate_periods(
    frame: pd.DataFrame,
    *,
    label: str,
    frequency: str,
    minimum_rows: int,
    allow_gaps: bool = False,
) -> None:
    if len(frame) < minimum_rows:
        raise ValueError(f"{label}: expected at least {minimum_rows} observations, got {len(frame)}")
    if frame["date"].duplicated().any():
        raise ValueError(f"{label}: duplicate periods")
    if frame[["date", "value"]].isna().any().any():
        raise ValueError(f"{label}: missing dates or values")
    if not frame["date"].is_monotonic_increasing:
        raise ValueError(f"{label}: dates are not ascending")

    first, last = frame["date"].iloc[0], frame["date"].iloc[-1]
    if frequency == "monthly":
        expected = (last.year - first.year) * 12 + last.month - first.month + 1
    elif frequency == "quarterly":
        first_q = (first.month - 1) // 3 + 1
        last_q = (last.month - 1) // 3 + 1
        expected = (last.year - first.year) * 4 + last_q - first_q + 1
    else:
        raise ValueError(f"Unsupported frequency: {frequency}")
    if not allow_gaps and len(frame) != expected:
        raise ValueError(
            f"{label}: incomplete {frequency} sequence; expected {expected} periods, got {len(frame)}"
        )


def _parse_austria_csv(
    body: bytes, *, base: str, source_url: str, minimum_rows: int | None = None
) -> pd.DataFrame:
    reader = csv.DictReader(io.StringIO(body.decode("utf-8-sig")), delimiter=";")
    required = {
        "C-VPIZR-0",
        "C-VPICOICOP18_5-0",
        "F-VPIMZBM",
        "F-VPIPZVM",
        "F-VPIPZVJM",
    }
    missing = sorted(required - set(reader.fieldnames or []))
    if missing:
        raise ValueError(f"Statistics Austria VPI CSV missing columns: {missing}")

    records: list[dict[str, object]] = []
    for row in reader:
        if row["C-VPICOICOP18_5-0"].strip() != "VPICOICOP18-0":
            continue
        period_code = row["C-VPIZR-0"].strip()
        if not period_code.startswith("VPIZR-"):
            raise ValueError(f"Unexpected Statistics Austria period code: {period_code!r}")
        month_code = period_code.removeprefix("VPIZR-")
        if len(month_code) != 6 or not month_code.isdigit():
            continue
        period = datetime.strptime(month_code, "%Y%m")
        records.append({
            "date": period,
            "index": _parse_number(row["F-VPIMZBM"], label=period_code),
            "mom": _parse_number(row["F-VPIPZVM"], label=period_code),
            "yoy": _parse_number(row["F-VPIPZVJM"], label=period_code),
        })

    if not records:
        raise ValueError("Statistics Austria VPI CSV contains no monthly all-items observations")
    source = "Statistics Austria"
    definitions = [
        (
            "index", f"cpi_all_items_{base}_100", "index_points", f"{base}=100",
            f"published monthly all-items CPI index level; COICOP 2018; base {base}=100",
        ),
        (
            "mom", f"cpi_inflation_mom_published_{base}base", "percent", "",
            f"published monthly CPI percentage change; COICOP 2018 all-items; {base}=100 series",
        ),
        (
            "yoy", f"cpi_inflation_yoy_published_{base}base", "percent", "",
            f"published year-on-year CPI percentage change; COICOP 2018 all-items; {base}=100 series",
        ),
    ]

    outputs = []
    for field, indicator, unit, index_base, aggregation in definitions:
        frame = pd.DataFrame({
            "country": "AUT",
            "indicator": indicator,
            "date": [record["date"] for record in records],
            "value": [record[field] for record in records],
            "unit": unit,
            "source": source,
            "frequency": "monthly",
            "index_base": index_base,
            "source_url": source_url,
            "aggregation": aggregation,
        })
        frame = frame.sort_values("date").reset_index(drop=True)
        _validate_periods(
            frame, label=f"AUT {indicator}", frequency="monthly",
            minimum_rows=minimum_rows if minimum_rows is not None else (60 if base == "2020" else 10),
        )
        outputs.append(frame[COLUMNS])
    return pd.concat(outputs, ignore_index=True)


def _scb_json(url: str) -> dict[str, object]:
    payload = json.loads(_download(url, "application/json").decode("utf-8-sig"))
    if not isinstance(payload, dict):
        raise ValueError(f"SCB endpoint did not return a JSON object: {url}")
    return payload


def _scb_metadata(table_id: str) -> dict[str, object]:
    return _scb_json(
        f"{SCB_BASE}/tables/{table_id}/metadata?lang=en"
    )


def _scb_time_codes(metadata: dict[str, object]) -> list[str]:
    dimensions = metadata.get("dimension", {})
    time_dimension = dimensions.get("Tid", {})
    index = time_dimension.get("category", {}).get("index", {})
    if not index:
        raise ValueError("SCB metadata does not contain time-period codes")
    return [
        code for code, _ in sorted(index.items(), key=lambda item: item[1])
    ]


def _scb_data_url(
    table_id: str,
    *,
    selections: dict[str, str],
    time_codes: list[str],
) -> str:
    params = ["lang=en", "outputFormat=json-stat2"]
    for dimension, value in selections.items():
        params.append(f"valueCodes[{dimension}]={quote(value, safe='')}")
    params.append(f"valueCodes[Tid]={quote(','.join(time_codes), safe=',')}")
    return f"{SCB_BASE}/tables/{table_id}/data?{'&'.join(params)}"


def _scb_extract_values(
    payload: dict[str, object],
    *,
    table_id: str,
    frequency: str,
    expected_time_codes: list[str] | None = None,
) -> pd.DataFrame:
    ids = payload.get("id")
    sizes = payload.get("size")
    dimensions = payload.get("dimension")
    values = payload.get("value")
    if not isinstance(ids, list) or not isinstance(sizes, list):
        raise ValueError(f"SCB {table_id}: missing JSON-stat2 dimension metadata")
    if not isinstance(dimensions, dict) or not isinstance(values, list):
        raise ValueError(f"SCB {table_id}: missing JSON-stat2 values")
    if "Tid" not in ids:
        raise ValueError(f"SCB {table_id}: no Tid dimension")
    time_pos = ids.index("Tid")
    if any(size != 1 for pos, size in enumerate(sizes) if pos != time_pos):
        raise ValueError(f"SCB {table_id}: query did not isolate one series")

    time_index = dimensions["Tid"]["category"]["index"]
    ordered_codes = [
        code for code, _ in sorted(time_index.items(), key=lambda item: item[1])
    ]
    if expected_time_codes is not None and set(ordered_codes) != set(expected_time_codes):
        raise ValueError(
            f"SCB {table_id}: response period selection mismatch; "
            f"requested {len(expected_time_codes)} periods "
            f"{expected_time_codes[:2]}...{expected_time_codes[-2:]}, "
            f"returned {len(ordered_codes)} periods "
            f"{ordered_codes[:2]}...{ordered_codes[-2:]}"
        )
    if len(values) != len(ordered_codes):
        raise ValueError(
            f"SCB {table_id}: {len(values)} values for {len(ordered_codes)} periods"
        )

    records = []
    for code, raw_value in zip(ordered_codes, values):
        if raw_value is None or raw_value == ".." or raw_value == "":
            continue
        value = float(raw_value)
        if not math.isfinite(value):
            raise ValueError(f"SCB {table_id}: non-finite value for {code}")
        if frequency == "monthly":
            period = datetime.strptime(code, "%YM%m")
        elif frequency == "quarterly":
            year, quarter = code.split("K")
            period = datetime(int(year), (int(quarter) - 1) * 3 + 1, 1)
        else:
            raise ValueError(f"Unsupported SCB frequency: {frequency}")
        records.append({"date": period, "value": value})

    if not records:
        return pd.DataFrame(columns=["date", "value"])
    return pd.DataFrame(records).sort_values("date").reset_index(drop=True)


def _scb_frame(
    *,
    table_id: str,
    selections: dict[str, str],
    indicator: str,
    unit: str,
    frequency: str,
    index_base: str,
    aggregation: str,
    minimum_rows: int,
) -> pd.DataFrame:
    metadata = _scb_metadata(table_id)
    time_codes = _scb_time_codes(metadata)
    chunks = []
    chunk_size = 100
    for start in range(0, len(time_codes), chunk_size):
        chunk_codes = time_codes[start : start + chunk_size]
        data_url = _scb_data_url(
            table_id, selections=selections, time_codes=chunk_codes
        )
        payload = _scb_json(data_url)
        chunks.append(
            _scb_extract_values(
            payload, table_id=table_id, frequency=frequency,
            expected_time_codes=chunk_codes,
        )
        )
    observations = (
        pd.concat(chunks, ignore_index=True)
        .sort_values("date")
        .reset_index(drop=True)
    )
    if observations["date"].duplicated().any():
        raise ValueError(f"SCB {table_id}: overlapping or duplicate periods across data chunks")
    if observations.empty:
        raise ValueError(f"SCB {table_id} {indicator}: no non-missing observations")

    frame = pd.DataFrame({
        "country": "SWE",
        "indicator": indicator,
        "date": observations["date"],
        "value": observations["value"],
        "unit": unit,
        "source": "Statistics Sweden (SCB)",
        "frequency": frequency,
        "index_base": index_base,
        "source_url": f"{SCB_BASE}/tables/{table_id}/data?lang=en&outputFormat=json-stat2",
        "aggregation": aggregation,
    })
    _validate_periods(
        frame, label=f"SWE {indicator}", frequency=frequency,
        minimum_rows=minimum_rows,
        allow_gaps=(indicator == "unemployment_rate_lfs_sa_15_74"),
    )
    return frame[COLUMNS]


def prepare_austria_sweden_observations() -> tuple[pd.DataFrame, pd.DataFrame]:
    aut_2020 = _parse_austria_csv(
        _download(AUT_2020_URL, "text/csv"), base="2020", source_url=AUT_2020_URL
    )
    aut_2025 = _parse_austria_csv(
        _download(AUT_2025_URL, "text/csv"), base="2025", source_url=AUT_2025_URL
    )
    austria = pd.concat([aut_2020, aut_2025], ignore_index=True)

    sweden_frames = [
        _scb_frame(
            table_id="TAB6596",
            selections={"ContentsCode": "00000807"},
            indicator="cpi_all_items_shadow_2020_100",
            unit="index_points",
            frequency="monthly",
            index_base="2020=100",
            aggregation=(
                "published monthly all-items CPI shadow index numbers; 2020=100; "
                "not seasonally adjusted; continuous historical series. Shadow values "
                "may differ from fixed index numbers in some months."
            ),
            minimum_rows=550,
        ),
        _scb_frame(
            table_id="TAB6596",
            selections={"ContentsCode": "00000808"},
            indicator="cpi_all_items_fixed_2020_100",
            unit="index_points",
            frequency="monthly",
            index_base="2020=100",
            aggregation=(
                "published monthly fixed all-items CPI index numbers; 2020=100; "
                "not seasonally adjusted; available from 2026-01 in this reference-year table; "
                "normally used for legal and contractual index-linking."
            ),
            minimum_rows=10,
        ),
        _scb_frame(
            table_id="TAB6596",
            selections={"ContentsCode": "00000804"},
            indicator="cpi_inflation_yoy_published",
            unit="percent",
            frequency="monthly",
            index_base="",
            aggregation=(
                "published annual CPI change in percent, calculated on the shadow index; "
                "not seasonally adjusted. SCB's table metadata labels the generic unit as index, "
                "but its CPI news release reports this measure as the annual inflation rate."
            ),
            minimum_rows=540,
        ),
        _scb_frame(
            table_id="TAB6596",
            selections={"ContentsCode": "00000806"},
            indicator="cpi_inflation_mom_published",
            unit="percent",
            frequency="monthly",
            index_base="",
            aggregation=(
                "published monthly CPI change in percent, calculated on the shadow index; "
                "not seasonally adjusted. SCB's CPI news release reports this measure as the "
                "monthly percentage change."
            ),
            minimum_rows=550,
        ),
        _scb_frame(
            table_id="TAB6387",
            selections={
                "Arbetskraftstillh": "ALÖSP",
                "TypData": "SR_DATA",
                "Kon": "1+2",
                "Alder": "tot15-74",
                "ContentsCode": "000007L9",
            },
            indicator="unemployment_rate_lfs_sa_15_74",
            unit="percent",
            frequency="monthly",
            index_base="",
            aggregation=(
                "published monthly Labour Force Survey unemployment rate; total sex; ages 15–74; "
                "seasonally adjusted, not smoothed. The linked 2001–2020 segment has no margins "
                "of error; SCB marks unavailable estimates as missing."
            ),
            minimum_rows=300,
        ),
        _scb_frame(
            table_id="TAB3102",
            selections={"Anvandningstyp": "BNPM", "ContentsCode": "NR0103BW"},
            indicator="real_gdp_constant_2025_prices",
            unit="SEK_million",
            frequency="quarterly",
            index_base="2025 reference-year prices",
            aggregation=(
                "published quarterly GDP at market prices; constant prices, reference year 2025; "
                "SEK million; not seasonally adjusted"
            ),
            minimum_rows=180,
        ),
        _scb_frame(
            table_id="TAB3102",
            selections={"Anvandningstyp": "BNPM", "ContentsCode": "NR0103BX"},
            indicator="real_gdp_growth_yoy_published",
            unit="percent",
            frequency="quarterly",
            index_base="",
            aggregation=(
                "published quarterly change in real GDP volume compared with corresponding "
                "period previous year; percent; not seasonally adjusted. The earliest period "
                "without a comparable prior-year quarter is not included."
            ),
            minimum_rows=170,
        ),
    ]
    sweden = pd.concat(sweden_frames, ignore_index=True)
    return austria, sweden


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=Path("data/processed"))
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    austria, sweden = prepare_austria_sweden_observations()
    outputs = {
        "austria_national_observations.csv": austria,
        "sweden_national_observations.csv": sweden,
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
