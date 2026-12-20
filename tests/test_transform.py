"""Tests for economic observation standardisation."""

import pandas as pd
import pytest

from heterosignal.transform import standardise_observations


def sample_data() -> pd.DataFrame:
    return pd.DataFrame(
        {
            " Country ": [" Alandia "],
            "INDICATOR": [" inflation_rate "],
            "Date": ["2024-01-01"],
            "Value": ["3.2"],
            "Unit": [" percent "],
            "Source": [" synthetic_demo "],
        }
    )


def test_standardise_observations_normalises_fields() -> None:
    result = standardise_observations(sample_data())

    assert result.loc[0, "country"] == "Alandia"
    assert result.loc[0, "indicator"] == "inflation_rate"
    assert result.loc[0, "date"] == pd.Timestamp("2024-01-01").date()
    assert result.loc[0, "value"] == 3.2
    assert result.loc[0, "unit"] == "percent"


def test_standardise_observations_does_not_modify_input() -> None:
    original = sample_data()
    before = original.copy(deep=True)

    standardise_observations(original)

    pd.testing.assert_frame_equal(original, before)


def test_standardise_observations_rejects_missing_columns() -> None:
    with pytest.raises(ValueError, match="Missing required columns"):
        standardise_observations(pd.DataFrame({"country": ["Alandia"]}))


def test_standardise_observations_rejects_invalid_numeric_value() -> None:
    data = sample_data()
    data.loc[0, "Value"] = "not-a-number"

    with pytest.raises((ValueError, TypeError)):
        standardise_observations(data)
