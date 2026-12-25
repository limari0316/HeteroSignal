from __future__ import annotations

import pandas as pd
import pytest

from heterosignal.india_official import (
    normalize_india_cpi,
    normalize_india_nas,
    normalize_india_plfs,
    normalize_india_plfs_calendar_cws,
    normalize_india_plfs_monthly,
)


def _cpi_row(year: int, month: str, index: float, series: str, inflation=None):
    return {
        "base_year": "2024",
        "series": series,
        "year": str(year),
        "month": month,
        "state": "All India",
        "sector": "Combined",
        "division": "CPI (General)",
        "group": None,
        "class": None,
        "sub_class": None,
        "item": None,
        "code": None,
        "index": str(index),
        "inflation": None if inflation is None else str(inflation),
    }


def test_normalize_india_cpi_back_and_current_series_and_derive_inflation():
    months = [
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December",
    ]
    back_rows = [
        _cpi_row(2024, month, 100 + i, "Back", None)
        for i, month in enumerate(months)
    ]
    back_rows.append(_cpi_row(2025, "January", 102.0, "Back", 2.0))
    current_rows = [_cpi_row(2025, "February", 103.0, "Current", None)]
    back = [{"msg": "Data fetched successfully", "data": back_rows}]
    current = [{"msg": "Data fetched successfully", "data": current_rows}]

    index, inflation, metadata = normalize_india_cpi(back, current)

    assert len(index) == 14
    assert index.iloc[0]["date"] == pd.Timestamp("2024-01-01")
    assert index.iloc[-1]["date"] == pd.Timestamp("2025-02-01")
    assert index.iloc[-1]["series_variant"] == "Current"
    assert len(inflation) == 2
    assert inflation.iloc[0]["value"] == pytest.approx(2.0)
    assert inflation.iloc[1]["value"] == pytest.approx((103 / 101 - 1) * 100)
    assert metadata["back_series_observations"] == 13
    assert metadata["current_series_observations"] == 1


def test_normalize_india_plfs_annual_filters_to_national_total():
    def row(year, value, education="all"):
        return {
            "year_type": "Agriculture Year",
            "year": year,
            "frequency": "Annually",
            "indicator": "UR (Unemployment Rate, in per cent)",
            "state": "All India",
            "gender": "person",
            "sector": "rural + urban",
            "AgeGroup": "15 years and above",
            "weekly_status": "PS+SS",
            "religion": "all",
            "socialGroup": "all",
            "General_Education": education,
            "value": str(value),
            "unit": "%",
        }

    payload = {
        "msg": "Data fetched successfully",
        "data": [row("2017-18", 6.0), row("2018-19", 5.8), row("2018-19", 2.7, "middle")],
    }
    frame, metadata = normalize_india_plfs(payload)
    assert len(frame) == 2
    assert frame["date"].tolist() == [pd.Timestamp("2017-07-01"), pd.Timestamp("2018-07-01")]
    assert frame["value"].tolist() == [6.0, 5.8]
    assert metadata["year_type"] == "Agriculture Year (July-June)"


def test_normalize_india_plfs_monthly_cws_filters_national_15_plus():
    labels = {
        "1": "LFPR (Labour Force Participation Rate, in per cent)",
        "2": "WPR (Worker Population Ratio, in per cent)",
        "3": "UR (Unemployment Rate, in per cent)",
    }
    rows_by_indicator = {}
    for code, label in labels.items():
        rows_by_indicator[code] = [
            {
                "frequency": "Monthly",
                "indicator": label,
                "year": "2025",
                "month": month,
                "state": "All India",
                "AgeGroup": "15 years and above",
                "gender": "person",
                "sector": "rural + urban",
                "value": "5.0",
                "unit": "%",
            }
            for month in ("January", "February")
        ] + [{
            "frequency": "Monthly",
            "indicator": label,
            "year": "2025",
            "month": "January",
            "state": "All India",
            "AgeGroup": "15-29 years",
            "gender": "person",
            "sector": "rural + urban",
            "value": "20.0",
            "unit": "%",
        }]

    frames = normalize_india_plfs_monthly(rows_by_indicator)
    assert set(frames) == {
        "labour_force_participation_rate_plfs_monthly_15plus",
        "worker_population_ratio_plfs_monthly_15plus",
        "unemployment_rate_plfs_monthly_cws_15plus",
    }
    for frame in frames.values():
        assert len(frame) == 2
        assert frame["date"].tolist() == [
            pd.Timestamp("2025-01-01"), pd.Timestamp("2025-02-01")
        ]
        assert set(frame["series_variant"]) == {"CWS"}


def test_normalize_india_plfs_calendar_cws():
    payload = {
        "msg": "Data fetched successfully",
        "data": [
            {
                "year_type": "Calendar Year",
                "year": "PLFS 2024",
                "frequency": "Annually",
                "indicator": "UR (Unemployment Rate, in per cent)",
                "state": "All India",
                "gender": "person",
                "sector": "rural + urban",
                "AgeGroup": "15 years and above",
                "weekly_status": "CWS",
                "value": "4.9",
                "unit": "%",
            },
            {
                "year_type": "Calendar Year",
                "year": "PLFS 2025",
                "frequency": "Annually",
                "indicator": "UR (Unemployment Rate, in per cent)",
                "state": "All India",
                "gender": "person",
                "sector": "rural + urban",
                "AgeGroup": "15 years and above",
                "weekly_status": "CWS",
                "value": "5.3",
                "unit": "%",
            },
        ],
    }
    frame, metadata = normalize_india_plfs_calendar_cws(payload)
    assert frame["date"].tolist() == [pd.Timestamp("2024-01-01"), pd.Timestamp("2025-01-01")]
    assert frame["value"].tolist() == [4.9, 5.3]
    assert metadata["period_definition"] == "calendar_year"


def test_normalize_india_nas_converts_fiscal_quarters_and_keeps_real_nominal():
    payload = {
        "msg": "Data fetched successfully",
        "data": [
            {
                "base_year": "2022-23",
                "series": "Current",
                "year": "2022-23",
                "indicator": "Gross Domestic Product",
                "frequency": "Quarterly",
                "revision": None,
                "quarter": "Q1",
                "current_price": "6000000",
                "constant_price": "5800000",
                "unit": "₹ Crore",
            },
            {
                "base_year": "2022-23",
                "series": "Current",
                "year": "2022-23",
                "indicator": "Gross Domestic Product",
                "frequency": "Quarterly",
                "revision": None,
                "quarter": "Q2",
                "current_price": "6100000",
                "constant_price": "5900000",
                "unit": "₹ Crore",
            },
        ],
    }
    real, nominal, metadata = normalize_india_nas(payload)
    assert real["date"].tolist() == [pd.Timestamp("2022-04-01"), pd.Timestamp("2022-07-01")]
    assert real["value"].tolist() == [5800000.0, 5900000.0]
    assert nominal["value"].tolist() == [6000000.0, 6100000.0]
    assert real.iloc[0]["index_base"] == "2022-23 constant prices"
    assert metadata["seasonal_adjustment"].startswith("not stated")


def test_india_cpi_rejects_duplicate_months():
    duplicate = _cpi_row(2024, "January", 100.0, "Back")
    payload = [{"msg": "Data fetched successfully", "data": [duplicate, duplicate]}]
    current = [{"msg": "Data fetched successfully", "data": [_cpi_row(2024, "February", 101, "Current")]}]
    with pytest.raises(ValueError, match="overlapping months"):
        normalize_india_cpi(payload, current)
