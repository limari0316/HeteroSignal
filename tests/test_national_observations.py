from __future__ import annotations

import pandas as pd
import pytest

from heterosignal.national_observations import combine_official_observations


COLUMNS = [
    "country", "indicator", "date", "value", "unit", "source",
    "frequency", "index_base", "source_url", "aggregation",
]


def _write(path, rows):
    pd.DataFrame(rows, columns=COLUMNS).to_csv(path, index=False)


def test_combine_preserves_frequency_and_index_metadata(tmp_path):
    cpi = tmp_path / "cpi.csv"
    gdp = tmp_path / "gdp.csv"
    _write(cpi, [["JPN", "cpi_index", "2025-01-01", 100.0, "index_points",
                  "Statistics Bureau", "monthly", "2025=100", "https://example.test/cpi", "published monthly CPI index"]])
    _write(gdp, [["JPN", "real_gdp", "2025-01-01", 600.0, "billion_jpy",
                  "Cabinet Office", "quarterly", "2020 chained prices", "https://example.test/gdp", "published quarterly real GDP"]])

    result = combine_official_observations([cpi, gdp])
    assert len(result) == 2
    assert result["frequency"].tolist() == ["monthly", "quarterly"]
    assert result.loc[result["indicator"] == "cpi_index", "index_base"].iloc[0] == "2025=100"


def test_combine_rejects_duplicate_observation_keys(tmp_path):
    path = tmp_path / "duplicate.csv"
    row = ["JPN", "cpi_index", "2025-01-01", 100.0, "index_points",
           "Statistics Bureau", "monthly", "2025=100", "https://example.test/cpi", "published monthly CPI index"]
    _write(path, [row, row])
    with pytest.raises(ValueError, match="Duplicate country/indicator/date"):
        combine_official_observations([path])


def test_combine_rejects_mixed_frequency_for_same_indicator(tmp_path):
    monthly = tmp_path / "monthly.csv"
    quarterly = tmp_path / "quarterly.csv"
    _write(monthly, [["JPN", "unemployment", "2025-01-01", 2.5, "percent",
                      "Statistics Bureau", "monthly", "", "https://example.test/monthly", "monthly unemployment"]])
    _write(quarterly, [["JPN", "unemployment", "2025-04-01", 2.6, "percent",
                        "Statistics Bureau", "quarterly", "", "https://example.test/quarterly", "quarterly unemployment"]])
    with pytest.raises(ValueError, match="cannot mix observation frequencies"):
        combine_official_observations([monthly, quarterly])



def test_period_coverage_details_identifies_monthly_gaps() -> None:
    from heterosignal.national_observations import period_coverage_details

    frame = pd.DataFrame({
        "date": pd.to_datetime(["2025-01-01", "2025-03-01"]),
        "frequency": ["monthly", "monthly"],
    })

    assert period_coverage_details(frame) == (3, 1, ["2025-02"])


def test_period_coverage_details_formats_quarterly_gaps() -> None:
    from heterosignal.national_observations import period_coverage_details

    frame = pd.DataFrame({
        "date": pd.to_datetime(["2025-01-01", "2025-07-01"]),
        "frequency": ["quarterly", "quarterly"],
    })

    assert period_coverage_details(frame) == (3, 1, ["2025-Q2"])


def test_period_coverage_details_does_not_invent_gaps_for_irregular_series() -> None:
    from heterosignal.national_observations import period_coverage_details

    frame = pd.DataFrame({
        "date": pd.to_datetime(["2025-01-01", "2027-01-01"]),
        "frequency": ["irregular", "irregular"],
    })

    assert period_coverage_details(frame) == (2, 0, [])


def test_assess_series_recency_uses_frequency_aware_screening_thresholds() -> None:
    from heterosignal.national_observations import assess_series_recency

    inventory = pd.DataFrame({
        "frequency": ["monthly", "quarterly", "annual", "irregular"],
        "last_date": ["2026-09-01", "2026-07-01", "2023-07-01", "2020-01-01"],
    })
    result = assess_series_recency(inventory, as_of="2026-12-27")

    assert result["recency_status"].tolist() == [
        "Review update status",
        "Within screening window",
        "Review update status",
        "Not assessed",
    ]
    assert result["review_threshold_days"].tolist()[:3] == [100, 200, 800]


def test_assess_series_recency_flags_future_dates() -> None:
    from heterosignal.national_observations import assess_series_recency

    result = assess_series_recency(
        pd.DataFrame({"frequency": ["monthly"], "last_date": ["2027-01-01"]}),
        as_of="2026-12-27",
    )
    assert result.loc[0, "recency_status"] == "Future-dated"


def test_detect_robust_change_candidates_flags_large_within_series_changes() -> None:
    from heterosignal.national_observations import detect_robust_change_candidates

    increments = [1, 2, 3, 2, 1, 2, 20, 2, 3, 1, 2]
    values = [10]
    for increment in increments:
        values.append(values[-1] + increment)
    frame = pd.DataFrame({
        "country": "TST",
        "indicator": "synthetic_rate",
        "date": pd.date_range("2020-01-01", periods=len(values), freq="MS"),
        "value": values,
        "frequency": "monthly",
        "unit": "index_points",
        "source": "synthetic test",
    })

    result = detect_robust_change_candidates(frame, threshold=8)

    assert len(result) == 1
    assert result["screening_reason"].eq("robust_mad_threshold").all()
    assert result["robust_z"].min() >= 8


def test_detect_robust_change_candidates_handles_zero_mad_without_division() -> None:
    from heterosignal.national_observations import detect_robust_change_candidates

    increments = [1, 1, 1, 1, 1, 1, 20, 1, 1, 1, 1]
    values = [10]
    for increment in increments:
        values.append(values[-1] + increment)
    frame = pd.DataFrame({
        "country": "TST",
        "indicator": "synthetic_rate",
        "date": pd.date_range("2020-01-01", periods=len(values), freq="MS"),
        "value": values,
        "frequency": "monthly",
        "unit": "index_points",
        "source": "synthetic test",
    })

    result = detect_robust_change_candidates(frame)

    assert len(result) == 1
    assert result["screening_reason"].eq("non_median_change_with_zero_mad").all()
    assert result["robust_z"].isna().all()


def test_detect_robust_change_candidates_skips_changes_across_missing_periods() -> None:
    from heterosignal.national_observations import detect_robust_change_candidates

    increments = [1, 1, 1, 1, 1, 100]
    values = [10]
    for increment in increments:
        values.append(values[-1] + increment)
    frame = pd.DataFrame({
        "country": "TST",
        "indicator": "synthetic_rate",
        "date": pd.to_datetime([
            "2020-01-01", "2020-02-01", "2020-03-01",
            "2020-04-01", "2020-05-01", "2020-06-01",
            "2020-12-01",
        ]),
        "value": values,
        "frequency": "monthly",
        "unit": "index_points",
        "source": "synthetic test",
    })

    result = detect_robust_change_candidates(frame)

    assert result.empty
