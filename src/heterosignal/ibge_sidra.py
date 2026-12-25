"""IBGE SIDRA adapter for Brazil's historical monthly IPCA index."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd

SOURCE_URL = "https://apisidra.ibge.gov.br/values/t/1737/n1/all/v/2266/p/all"
PROVIDER = "Brazilian Institute of Geography and Statistics (IBGE)"
REQUIRED_FIELDS = {"V", "D1C", "D2C", "D3C"}


def normalize_ibge_ipca(rows: list[dict]) -> pd.DataFrame:
    """Normalize SIDRA table 1737 / variable 2266 to monthly index points.

    SIDRA's first row contains column labels. Remaining rows are observations.
    D3C is YYYYMM and V is the index number (Dec 1993=100).
    """
    if not isinstance(rows, list) or len(rows) < 2:
        raise ValueError("SIDRA response must contain a header and observations")
    header = rows[0]
    if not isinstance(header, dict) or not REQUIRED_FIELDS.issubset(header):
        raise ValueError("Unexpected SIDRA response header")
    observations = rows[1:]
    frame = pd.DataFrame(observations)
    missing = REQUIRED_FIELDS.difference(frame.columns)
    if missing:
        raise ValueError(f"SIDRA observations are missing fields: {sorted(missing)}")
    if frame.empty:
        raise ValueError("SIDRA response contains no observations")

    period = frame["D3C"].astype(str).str.strip()
    if not period.str.fullmatch(r"\\d{6}").all():
        raise ValueError("SIDRA D3C period must use YYYYMM")
    frame["date"] = pd.to_datetime(period, format="%Y%m", errors="raise")
    frame["value"] = pd.to_numeric(frame["V"], errors="raise")
    frame["country"] = "BRA"
    frame["indicator"] = "ipca_index_1993_12"
    frame["unit"] = "index_points"
    frame["source"] = PROVIDER
    frame["frequency"] = "monthly"
    frame["index_base"] = "1993-12-01"
    frame["source_url"] = SOURCE_URL
    result = frame[
        ["country", "indicator", "date", "value", "unit", "source",
         "index_base", "frequency", "source_url"]
    ].sort_values("date").reset_index(drop=True)

    if result[["date", "value"]].isna().any().any():
        raise ValueError("SIDRA IPCA series contains missing dates or values")
    if result["date"].duplicated().any():
        raise ValueError("SIDRA IPCA series contains duplicate monthly periods")
    if (result["value"] <= 0).any():
        raise ValueError("SIDRA IPCA index values must be positive")
    return result


def load_ibge_ipca(path: str | Path) -> pd.DataFrame:
    """Load a previously downloaded SIDRA JSON response."""
    import json

    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    return normalize_ibge_ipca(rows)
