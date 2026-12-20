"""Tests for HeteroSignal input validation."""

import pandas as pd
import pytest

from heterosignal.validation import validate_non_empty, validate_required_columns


def test_validate_required_columns_accepts_complete_table() -> None:
    data = pd.DataFrame({"date": ["2025-01-01"], "indicator": [2.4]})

    validate_required_columns(data, ["date", "indicator"])


def test_validate_required_columns_reports_missing_column() -> None:
    data = pd.DataFrame({"date": ["2025-01-01"]})

    with pytest.raises(ValueError, match="indicator"):
        validate_required_columns(data, ["date", "indicator"])


def test_validate_non_empty_accepts_data() -> None:
    data = pd.DataFrame({"value": [1]})

    validate_non_empty(data)


def test_validate_non_empty_rejects_empty_data() -> None:
    with pytest.raises(ValueError, match="at least one row"):
        validate_non_empty(pd.DataFrame())
