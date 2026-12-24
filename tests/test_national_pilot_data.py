from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from scripts.build_national_wdi_reconciliation import build_reconciliation

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"


def test_france_pilot_files_match_metadata_and_have_complete_series():
    raw = pd.read_csv(DATA / "insee_fr_monthly_quarterly_raw.csv")
    annual = pd.read_csv(DATA / "insee_fr_annual_pilot.csv")
    metadata = json.loads((DATA / "insee_fr_pilot_metadata.json").read_text())
    assert len(raw) == metadata["sources"][0]["observations"] + metadata["sources"][1]["observations"] + metadata["sources"][2]["observations"] + metadata["sources"][3]["observations"] + metadata["sources"][4]["observations"]
    assert len(annual) == metadata["annual_rows"] == 130
    assert raw["value"].notna().all()
    assert not raw.duplicated(["indicator", "period"]).any()
    assert set(raw["indicator"]) == {
        "unemployment_rate", "real_gdp_growth_quarterly",
        "real_gdp_growth_annual", "hicp_index", "hicp_inflation_yoy",
    }


def test_netherlands_pilot_has_complete_months_and_calendar_year_gates():
    raw = pd.read_csv(DATA / "cbs_nld_monthly_raw.csv")
    annual_raw = pd.read_csv(DATA / "cbs_nld_annual_gdp_raw.csv")
    annual = pd.read_csv(DATA / "cbs_nld_annual_pilot.csv")
    metadata = json.loads((DATA / "cbs_nld_pilot_metadata.json").read_text())
    assert len(raw) == sum(source["monthly_rows"] for source in metadata["sources"]) == 781
    assert len(annual_raw) == 26
    assert len(annual) == metadata["annual_rows"] == 91
    assert metadata["source_observations"] == 807
    assert annual_raw["value"].notna().all()
    assert annual_raw["year"].min() == 2000 and annual_raw["year"].max() == 2025
    status_2025 = annual_raw.loc[annual_raw["year"] == 2025, "Status"].iloc[0]
    assert "voorlopig" in status_2025.lower()
    assert raw["value"].notna().all()
    assert not raw.duplicated(["indicator", "Perioden"]).any()
    assert annual.groupby("indicator")["year"].count().to_dict() == {
        "cpi": 16, "hicp": 26, "real_gdp_growth_annual": 26,
        "unemployment_rate": 23,
    }
    assert annual.loc[annual["indicator"] == "real_gdp_growth_annual", "source_observations"].eq(1).all()
    for indicator in ("hicp", "cpi"):
        first_year = annual.loc[annual["indicator"] == indicator, "year"].min()
        first_rate = annual.loc[
            (annual["indicator"] == indicator) & (annual["year"] == first_year),
            "annual_inflation_pct",
        ].iloc[0]
        assert pd.isna(first_rate)


def test_luxembourg_pilot_has_26_complete_annual_rows():
    raw = pd.read_csv(DATA / "statec_lu_monthly_annual_raw.csv")
    annual = pd.read_csv(DATA / "statec_lu_annual_pilot.csv")
    metadata = json.loads((DATA / "statec_lu_pilot_metadata.json").read_text())
    assert len(raw) == metadata["raw_observations"] == 650
    assert len(annual) == metadata["annual_rows"] == 26
    assert not raw.duplicated(["indicator", "period"]).any()
    assert raw["value"].notna().all()
    assert annual["complete_unemployment_year"].all()
    assert annual["complete_hicp_year"].all()
    assert pd.isna(annual.loc[annual["year"] == 2000, "hicp_inflation_yoy_mean"].iloc[0])


def test_reconciliation_is_diagnostic_and_has_unique_country_concept_years():
    result = build_reconciliation(DATA)
    assert not result.duplicated(["country", "concept", "year"]).any()
    assert set(result["country"]) == {"FRA", "NLD", "LUX", "BEL"}
    assert result["difference"].notna().all()
    assert result["comparison_note"].str.len().gt(0).all()

    belgium = result.loc[
        (result["country"] == "BEL")
        & (result["concept"] == "real_gdp_growth_derived_from_nbb_chain_linked_level")
    ]
    assert len(belgium) == 25
    assert belgium["year"].min() == 2001 and belgium["year"].max() == 2025
    assert belgium["comparison_note"].str.contains("diagnostic").all()
