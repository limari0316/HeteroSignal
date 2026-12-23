from __future__ import annotations

import xml.etree.ElementTree as ET

import pandas as pd
import pytest

from heterosignal.statistical_adapters import (
    CANONICAL_COLUMNS,
    extract_cbs_tables,
    extract_sdmx_dataflows,
    normalize_observations,
)


def test_extract_sdmx_dataflows_keeps_provider_identifiers() -> None:
    xml = """<mes:Structure xmlns:mes="urn:message" xmlns:str="urn:structure"
      xmlns:com="urn:common">
      <mes:Structures><str:Dataflows><str:Dataflow id="GDP" agencyID="BE2" version="1.0">
      <com:Name xml:lang="en">Gross domestic product</com:Name>
      </str:Dataflow></str:Dataflows></mes:Structures></mes:Structure>"""
    flows = extract_sdmx_dataflows(ET.fromstring(xml))
    assert flows == [{
        "dataflow_id": "GDP", "agency_id": "BE2",
        "version": "1.0", "name": "Gross domestic product",
    }]


def test_extract_cbs_tables_returns_searchable_catalogue() -> None:
    frame = extract_cbs_tables({"value": [{
        "Identifier": "85864NED", "Title": "GDP",
        "ShortDescription": "Quarterly GDP", "ApiUrl": "https://example.test/gdp",
    }]})
    assert frame.loc[0, "Identifier"] == "85864NED"
    assert frame.loc[0, "ApiUrl"].endswith("/gdp")


def test_normalize_observations_maps_annual_and_quarterly_periods() -> None:
    source = pd.DataFrame({
        "TIME_PERIOD": ["2024", "2025-Q1"],
        "OBS_VALUE": ["2.1", "2.4"],
        "FREQ": ["A", "Q"],
        "REF_AREA": ["FRA", "FRA"],
        "OBS_STATUS": ["A", "P"],
    })
    result = normalize_observations(
        source, country="FRA", indicator="GDP growth",
        unit="%", source="INSEE", source_id="insee_bdm",
        source_url="https://example.test/data",
        dimension_columns=["REF_AREA"],
        retrieved_at_utc="2026-12-23T00:00:00+00:00",
    )
    assert list(result.columns) == CANONICAL_COLUMNS
    assert result.loc[0, "date"].isoformat() == "2024-01-01"
    assert result.loc[1, "date"].isoformat() == "2025-01-01"
    assert result["value"].tolist() == [2.1, 2.4]
    assert result["observation_status"].tolist() == ["A", "P"]


def test_normalize_observations_preserves_missing_values_not_zero() -> None:
    source = pd.DataFrame({"TIME_PERIOD": ["2024", "2025"], "OBS_VALUE": ["", "3.2"]})
    result = normalize_observations(
        source, country="LUX", indicator="CPI", unit="index",
        source="STATEC", source_id="statec_lustat",
        source_url="https://example.test/data",
    )
    assert pd.isna(result.loc[0, "value"])
    assert result.loc[1, "value"] == 3.2


def test_normalize_observations_rejects_non_numeric_values() -> None:
    source = pd.DataFrame({"TIME_PERIOD": ["2024"], "OBS_VALUE": ["not-a-number"]})
    with pytest.raises(ValueError, match="Non-numeric"):
        normalize_observations(
            source, country="NLD", indicator="GDP", unit="%",
            source="CBS", source_id="cbs_statline",
            source_url="https://example.test/data",
        )


def test_normalize_observations_requires_period_and_value_columns() -> None:
    with pytest.raises(ValueError, match="TIME_PERIOD"):
        normalize_observations(
            pd.DataFrame({"value": [1]}), country="FRA", indicator="GDP",
            unit="%", source="INSEE", source_id="insee_bdm",
            source_url="https://example.test/data",
        )
