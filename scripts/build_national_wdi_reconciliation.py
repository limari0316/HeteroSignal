"""Build an auditable year-by-year comparison of official pilots against WDI.

The output is diagnostic only: it never changes the canonical WDI panel.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

WDI_CODES = {
    "real_gdp_growth": "NY.GDP.MKTP.KD.ZG",
    "cpi_inflation": "FP.CPI.TOTL.ZG",
    "unemployment_rate": "SL.UEM.TOTL.ZS",
}


def compare_series(
    national: pd.DataFrame,
    wdi: pd.DataFrame,
    *,
    country: str,
    concept: str,
    national_indicator: str,
    national_value_col: str,
    wdi_indicator: str,
    note: str,
) -> pd.DataFrame:
    """Join one national annual measure to the matching WDI country-years."""
    n = national.loc[:, ["year", national_value_col]].copy()
    n = n.rename(columns={national_value_col: "national_value"})
    n["year"] = pd.to_numeric(n["year"], errors="raise").astype(int)
    n["national_value"] = pd.to_numeric(n["national_value"], errors="coerce")
    n = n.dropna(subset=["national_value"])
    if n["year"].duplicated().any():
        raise ValueError(f"{country}/{national_indicator}: duplicate national years")
    w = wdi.loc[
        (wdi["country"] == country) & (wdi["indicator"] == wdi_indicator),
        ["year", "value"],
    ].copy()
    w = w.rename(columns={"value": "wdi_value"})
    w["year"] = pd.to_numeric(w["year"], errors="raise").astype(int)
    w["wdi_value"] = pd.to_numeric(w["wdi_value"], errors="coerce")
    w = w.dropna(subset=["wdi_value"])
    if w["year"].duplicated().any():
        raise ValueError(f"{country}/{wdi_indicator}: duplicate WDI years")
    merged = n.merge(w, on="year", how="inner", validate="one_to_one")
    merged["country"] = country
    merged["concept"] = concept
    merged["national_indicator"] = national_indicator
    merged["wdi_indicator"] = wdi_indicator
    merged["difference"] = merged["national_value"] - merged["wdi_value"]
    merged["absolute_difference"] = merged["difference"].abs()
    merged["comparison_note"] = note
    return merged[
        [
            "country", "concept", "national_indicator", "year",
            "national_value", "wdi_indicator", "wdi_value",
            "difference", "absolute_difference", "comparison_note",
        ]
    ]


def build_reconciliation(data_dir: Path) -> pd.DataFrame:
    """Load the four annual tables and build all valid overlap diagnostics."""
    wdi = pd.read_csv(data_dir / "international_indicators.csv")
    wdi["year"] = pd.to_datetime(wdi["date"], errors="raise").dt.year
    fr = pd.read_csv(data_dir / "insee_fr_annual_pilot.csv")
    lu = pd.read_csv(data_dir / "statec_lu_annual_pilot.csv")
    nl = pd.read_csv(data_dir / "cbs_nld_annual_pilot.csv")
    nbb = pd.read_csv(data_dir / "nbb_belgium_gdp_pilot.csv")
    nbb_annual = nbb.loc[
        (nbb["indicator"] == "real_gdp_level_chain_linked")
        & (nbb["frequency"] == "annual"),
        ["date", "value"],
    ].copy()
    nbb_annual["year"] = pd.to_datetime(nbb_annual["date"], errors="raise").dt.year
    nbb_annual = nbb_annual.sort_values("year")
    nbb_annual["real_gdp_growth_derived"] = (
        pd.to_numeric(nbb_annual["value"], errors="raise").pct_change() * 100
    )

    jobs = [
        (fr[fr.indicator == "real_gdp_growth_annual"], "FRA", "real_gdp_growth", "annual_value", WDI_CODES["real_gdp_growth"], "Direct annual GDP growth; compare source vintage."),
        (fr[fr.indicator == "unemployment_rate"], "FRA", "unemployment_rate", "annual_value", WDI_CODES["unemployment_rate"], "Mean of four quarterly seasonally adjusted ILO rates."),
        (fr[fr.indicator == "hicp_inflation_yoy_mean"], "FRA", "hicp_inflation_yoy_mean", "annual_value", WDI_CODES["cpi_inflation"], "HICP rate compared descriptively with WDI CPI inflation; definitions differ."),
        (fr[fr.indicator == "hicp_inflation_from_annual_mean_index"], "FRA", "hicp_inflation_from_annual_mean_index", "annual_value", WDI_CODES["cpi_inflation"], "Annual-mean HICP index change compared descriptively with WDI CPI inflation."),
        (lu, "LUX", "real_gdp_growth", "real_gdp_growth", WDI_CODES["real_gdp_growth"], "Direct annual chain-linked-volume GDP growth."),
        (lu, "LUX", "unemployment_rate_mean", "unemployment_rate_mean", WDI_CODES["unemployment_rate"], "Mean of 12 monthly seasonally adjusted rates."),
        (lu, "LUX", "hicp_inflation_yoy_mean", "hicp_inflation_yoy_mean", WDI_CODES["cpi_inflation"], "Derived HICP rate compared descriptively with WDI CPI inflation; definitions differ."),
        (nl[nl.indicator == "real_gdp_growth_annual"], "NLD", "real_gdp_growth", "annual_value", WDI_CODES["real_gdp_growth"], "Direct annual GDP volume growth from CBS national accounts production approach."),
        (nl[nl.indicator == "unemployment_rate"], "NLD", "unemployment_rate", "annual_value", WDI_CODES["unemployment_rate"], "Mean of 12 monthly seasonally adjusted rates."),
        (nl[nl.indicator == "hicp"], "NLD", "hicp_inflation_from_annual_mean_index", "annual_inflation_pct", WDI_CODES["cpi_inflation"], "HICP rate compared descriptively with WDI CPI inflation; definitions differ."),
        (nl[nl.indicator == "cpi"], "NLD", "cpi_inflation_from_annual_mean_index", "annual_inflation_pct", WDI_CODES["cpi_inflation"], "CBS CPI rate; WDI may share underlying national-source inputs."),
        (nbb_annual.dropna(subset=["real_gdp_growth_derived"]), "BEL", "real_gdp_growth_derived_from_nbb_chain_linked_level", "real_gdp_growth_derived", WDI_CODES["real_gdp_growth"], "Derived year-on-year change in NBB annual chain-linked-volume GDP level; WDI comparison is diagnostic and may differ by source vintage."),
    ]
    outputs = []
    for frame, country, concept, value_col, wdi_code, note in jobs:
        outputs.append(compare_series(
            frame, wdi, country=country, concept=concept,
            national_indicator=concept, national_value_col=value_col,
            wdi_indicator=wdi_code, note=note,
        ))
    result = pd.concat(outputs, ignore_index=True)
    return result.sort_values(["country", "concept", "year"]).reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=Path("data/processed"))
    args = parser.parse_args()
    result = build_reconciliation(args.data_dir)
    output = args.data_dir / "national_wdi_reconciliation.csv"
    result.to_csv(output, index=False)
    summary = result.groupby(["country", "concept"]).agg(
        common_years=("year", "count"),
        mean_absolute_difference=("absolute_difference", "mean"),
    ).reset_index()
    print(summary.to_string(index=False))
    print(f"Wrote {len(result)} comparison rows to {output}")


if __name__ == "__main__":
    main()
