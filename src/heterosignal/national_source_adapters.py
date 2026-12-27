"""Adapters for previously validated national statistical pilot files.

The adapters preserve each source's native frequency and keep derived annual
aggregates explicitly labelled. They do not replace the canonical WDI panel.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from heterosignal.national_observations import OFFICIAL_COLUMNS


def _value(value: object) -> float | None:
    parsed = pd.to_numeric(pd.Series([value]), errors="coerce").iloc[0]
    return None if pd.isna(parsed) else float(parsed)


def _append(
    records: list[dict],
    *,
    country: str,
    indicator: str,
    date: object,
    value: object,
    unit: str,
    source: str,
    frequency: str,
    index_base: str = "",
    source_url: str,
    aggregation: str,
) -> None:
    numeric = _value(value)
    if numeric is None:
        return
    records.append({
        "country": country,
        "indicator": indicator,
        "date": pd.Timestamp(date),
        "value": numeric,
        "unit": unit,
        "source": source,
        "frequency": frequency,
        "index_base": index_base,
        "source_url": source_url,
        "aggregation": aggregation,
    })


def _annual_date(year: object) -> pd.Timestamp:
    return pd.Timestamp(year=int(year), month=1, day=1)


def _monthly_date(year: object, month: object) -> pd.Timestamp:
    return pd.Timestamp(year=int(year), month=int(month), day=1)


def _source_url_by_indicator(frame: pd.DataFrame) -> dict[str, str]:
    return (
        frame.dropna(subset=["indicator", "source_url"])
        .groupby("indicator")["source_url"]
        .first()
        .astype(str)
        .to_dict()
    )


def normalize_france_sources(
    annual_path: str | Path,
    raw_path: str | Path,
) -> pd.DataFrame:
    """Normalize INSEE's validated monthly, quarterly and annual pilot series."""
    annual = pd.read_csv(annual_path)
    raw = pd.read_csv(raw_path)
    urls = _source_url_by_indicator(raw)
    records: list[dict] = []

    raw_codes = {
        "unemployment_rate": "unemployment_rate_quarterly_sa",
        "real_gdp_growth_quarterly": "real_gdp_growth_quarterly",
        "hicp_index": "hicp_index_monthly_2025_100",
        "hicp_inflation_yoy": "hicp_inflation_yoy_monthly",
    }
    for row in raw.to_dict("records"):
        indicator = str(row["indicator"])
        if indicator not in raw_codes:
            continue
        frequency = str(row["frequency"])
        period = str(row["period"])
        if frequency == "monthly":
            date = pd.Period(period, freq="M").start_time
        elif frequency == "quarterly":
            date = pd.Period(period, freq="Q").start_time
        else:
            continue
        is_index = indicator == "hicp_index"
        _append(
            records,
            country="FRA",
            indicator=raw_codes[indicator],
            date=date,
            value=row["value"],
            unit="index_points" if is_index else "percent",
            source="INSEE",
            frequency=frequency,
            index_base="2025=100" if is_index else "",
            source_url=str(row["source_url"]),
            aggregation={
                "unemployment_rate": "published quarterly ILO unemployment rate; seasonally adjusted",
                "real_gdp_growth_quarterly": "published quarterly real GDP growth rate",
                "hicp_index": "published monthly all-items HICP index",
                "hicp_inflation_yoy": "published monthly all-items HICP year-on-year inflation rate",
            }[indicator],
        )

    annual_codes = {
        "hicp_index_mean": ("hicp_index_annual_mean_2025_100", "index_points", "hicp_index", "2025=100"),
        "hicp_inflation_from_annual_mean_index": (
            "hicp_inflation_from_annual_mean_index", "percent", "hicp_index", ""
        ),
        "hicp_inflation_yoy_mean": (
            "hicp_inflation_yoy_annual_mean", "percent", "hicp_inflation_yoy", ""
        ),
        "real_gdp_growth_annual": (
            "real_gdp_growth_annual", "percent", "real_gdp_growth_annual", ""
        ),
        "unemployment_rate": (
            "unemployment_rate_annual_mean_quarterly_sa", "percent", "unemployment_rate", ""
        ),
    }
    for row in annual.to_dict("records"):
        source_indicator = str(row["indicator"])
        if source_indicator not in annual_codes:
            continue
        output_code, unit, source_key, index_base = annual_codes[source_indicator]
        _append(
            records,
            country="FRA",
            indicator=output_code,
            date=_annual_date(row["year"]),
            value=row["annual_value"],
            unit=unit,
            source="INSEE",
            frequency="annual",
            index_base=index_base,
            source_url=urls.get(source_key, ""),
            aggregation=str(row["aggregation"]),
        )

    return pd.DataFrame.from_records(records, columns=OFFICIAL_COLUMNS)


def normalize_netherlands_sources(
    annual_path: str | Path,
    monthly_path: str | Path,
    gdp_path: str | Path,
) -> pd.DataFrame:
    """Normalize CBS monthly CPI/HICP/labour and annual GDP/comparison series."""
    annual = pd.read_csv(annual_path)
    monthly = pd.read_csv(monthly_path)
    gdp = pd.read_csv(gdp_path)
    gdp_rows = gdp.loc[gdp["indicator"] == "real_gdp_growth_annual"] if not gdp.empty else gdp
    gdp_table = str(gdp_rows["source_table"].iloc[0]) if not gdp_rows.empty else "85865ENG"
    table_urls = {
        "80590ned": "https://opendata.cbs.nl/statline/#/CBS/nl/dataset/80590ned/table",
        "86144NED": "https://opendata.cbs.nl/statline/#/CBS/nl/dataset/86144NED/table",
        "86141NED": "https://opendata.cbs.nl/statline/#/CBS/nl/dataset/86141NED/table",
        gdp_table: f"https://opendata.cbs.nl/statline/#/CBS/en/dataset/{gdp_table}/table",
    }
    records: list[dict] = []

    monthly_map = {
        "unemployment_rate": ("unemployment_rate_monthly_sa", "percent", "", "80590ned"),
        "hicp": ("hicp_index_monthly_2025_100", "index_points", "2025=100", "86144NED"),
        "cpi": ("cpi_index_monthly_2025_100", "index_points", "2025=100", "86141NED"),
    }
    for row in monthly.to_dict("records"):
        original = str(row["indicator"])
        if original not in monthly_map:
            continue
        code, unit, base, table = monthly_map[original]
        date = _monthly_date(row["year"], row["month"])
        is_rate = original == "unemployment_rate"
        _append(
            records,
            country="NLD",
            indicator=code,
            date=date,
            value=row["value"],
            unit=unit,
            source="Statistics Netherlands (CBS)",
            frequency="monthly",
            index_base=base,
            source_url=table_urls[table],
            aggregation=(
                "published seasonally adjusted monthly unemployment rate"
                if is_rate else "published monthly national all-items index; 2025=100"
            ),
        )
        if original == "hicp":
            _append(
                records, country="NLD", indicator="hicp_inflation_yoy_monthly",
                date=date, value=row["JaarmutatieHICP_5"], unit="percent",
                source="Statistics Netherlands (CBS)", frequency="monthly",
                source_url=table_urls[table],
                aggregation="published monthly HICP year-on-year inflation rate",
            )
        elif original == "cpi":
            _append(
                records, country="NLD", indicator="cpi_inflation_yoy_monthly",
                date=date, value=row["JaarmutatieCPI_5"], unit="percent",
                source="Statistics Netherlands (CBS)", frequency="monthly",
                source_url=table_urls[table],
                aggregation="published monthly CPI year-on-year inflation rate",
            )

    annual_codes = {
        "unemployment_rate": (
            "unemployment_rate_annual_mean_monthly_sa", "annual_value", "percent", "", "80590ned", "aggregation"
        ),
        "hicp": (
            "hicp_index_annual_mean_2025_100", "annual_value", "index_points", "2025=100", "86144NED", "aggregation"
        ),
        "cpi": (
            "cpi_index_annual_mean_2025_100", "annual_value", "index_points", "2025=100", "86141NED", "aggregation"
        ),
        "real_gdp_growth_annual": (
            "real_gdp_growth_annual", "annual_value", "percent", "", gdp_table, "aggregation"
        ),
    }
    for row in annual.to_dict("records"):
        original = str(row["indicator"])
        if original not in annual_codes:
            continue
        code, value_col, unit, base, table, aggregation_col = annual_codes[original]
        _append(
            records,
            country="NLD",
            indicator=code,
            date=_annual_date(row["year"]),
            value=row[value_col],
            unit=unit,
            source="Statistics Netherlands (CBS)",
            frequency="annual",
            index_base=base,
            source_url=table_urls[table],
            aggregation=str(row[aggregation_col]),
        )
        if original in {"hicp", "cpi"}:
            rate_code = (
                "hicp_inflation_from_annual_mean_index"
                if original == "hicp" else "cpi_inflation_from_annual_mean_index"
            )
            _append(
                records,
                country="NLD",
                indicator=rate_code,
                date=_annual_date(row["year"]),
                value=row["annual_inflation_pct"],
                unit="percent",
                source="Statistics Netherlands (CBS)",
                frequency="annual",
                source_url=table_urls[table],
                aggregation=str(row["inflation_method"]),
            )

    return pd.DataFrame.from_records(records, columns=OFFICIAL_COLUMNS)


def normalize_luxembourg_sources(
    annual_path: str | Path,
    monthly_path: str | Path,
) -> pd.DataFrame:
    """Normalize STATEC monthly series and annual pilot aggregates."""
    annual = pd.read_csv(annual_path)
    monthly = pd.read_csv(monthly_path)
    source_url = "https://lustat.statec.lu/"
    records: list[dict] = []

    monthly_map = {
        "hicp_index": ("hicp_index_monthly_2015_100", "index_points", "2015=100"),
        "unemployment_rate": ("unemployment_rate_monthly_sa", "percent", ""),
    }
    for row in monthly.to_dict("records"):
        original = str(row["indicator"])
        if original not in monthly_map:
            continue
        code, unit, base = monthly_map[original]
        date = pd.Period(str(row["period"]), freq="M").start_time
        _append(
            records,
            country="LUX",
            indicator=code,
            date=date,
            value=row["value"],
            unit=unit,
            source="STATEC",
            frequency="monthly",
            index_base=base,
            source_url=source_url,
            aggregation=(
                "published monthly HICP all-items index; ECOICOP v1; 2015=100"
                if original == "hicp_index"
                else "published monthly seasonally adjusted unemployment rate"
            ),
        )

    annual_map = [
        ("hicp_index_mean_2015_100", "hicp_index_annual_mean_2015_100", "hicp_index_mean_2015_100",
         "index_points", "2015=100", "mean of 12 monthly HICP index observations"),
        ("unemployment_rate_mean", "unemployment_rate_annual_mean_monthly_sa", "unemployment_rate_mean",
         "percent", "", "mean of 12 monthly seasonally adjusted unemployment rates"),
        ("hicp_inflation_yoy_mean", "hicp_inflation_yoy_annual_mean", "hicp_inflation_yoy_mean",
         "percent", "", "mean of monthly HICP year-on-year rates derived from index"),
        ("real_gdp_growth", "real_gdp_growth_annual", "real_gdp_growth",
         "percent", "", "direct annual percentage change in chain-linked GDP volumes"),
    ]
    for row in annual.to_dict("records"):
        for source_column, code, value_column, unit, base, aggregation in annual_map:
            if source_column not in row:
                continue
            _append(
                records,
                country="LUX",
                indicator=code,
                date=_annual_date(row["year"]),
                value=row[value_column],
                unit=unit,
                source="STATEC",
                frequency="annual",
                index_base=base,
                source_url=source_url,
                aggregation=aggregation,
            )

    return pd.DataFrame.from_records(records, columns=OFFICIAL_COLUMNS)


def normalize_belgium_sources(
    cpi_path: str | Path,
    gdp_path: str | Path,
) -> pd.DataFrame:
    """Normalize Statbel CPI on the current 2025 base and NBB quarterly GDP."""
    cpi = pd.read_csv(cpi_path)
    gdp = pd.read_csv(gdp_path)
    records: list[dict] = []

    current_base = cpi.loc[cpi["base_year"].astype(str) == "2025"].copy()
    if current_base.empty:
        raise ValueError("Statbel CPI file does not contain the 2025 index base")
    for row in current_base.to_dict("records"):
        date = pd.to_datetime(row["date"], errors="raise")
        _append(
            records,
            country="BEL",
            indicator="cpi_all_items_2025_100",
            date=date,
            value=row["cpi_index"],
            unit="index_points",
            source="Statbel",
            frequency="monthly",
            index_base="2025=100",
            source_url=str(row["source_url"]),
            aggregation="published monthly national all-items CPI index; 2025=100",
        )
        _append(
            records,
            country="BEL",
            indicator="cpi_inflation_yoy_monthly",
            date=date,
            value=row["cpi_inflation"],
            unit="percent",
            source="Statbel",
            frequency="monthly",
            source_url=str(row["source_url"]),
            aggregation="published monthly CPI year-on-year inflation rate",
        )

    quarterly = gdp.loc[gdp["frequency"] == "quarterly"].copy()
    for row in quarterly.to_dict("records"):
        original = str(row["indicator"])
        if original == "real_gdp_level_chain_linked":
            code = "real_gdp_level_chain_linked_quarterly_sa_ca"
            base = f"chain-linked volume; reference year {int(float(row['reference_year']))}"
            aggregation = "published quarterly chain-linked real GDP level; seasonally and calendar adjusted"
        elif original == "nominal_gdp_current_prices":
            code = "nominal_gdp_current_prices_quarterly_sa_ca"
            base = "current prices"
            aggregation = "published quarterly nominal GDP level; seasonally and calendar adjusted"
        else:
            continue
        _append(
            records,
            country="BEL",
            indicator=code,
            date=row["date"],
            value=row["value"],
            unit="million_EUR",
            source="National Bank of Belgium (NBB.Stat)",
            frequency="quarterly",
            index_base=base,
            source_url=str(row["source_url"]),
            aggregation=aggregation,
        )

    return pd.DataFrame.from_records(records, columns=OFFICIAL_COLUMNS)


def normalize_flat_national_source(
    path: str | Path,
    *,
    expected_country: str,
) -> pd.DataFrame:
    """Load a pre-normalized, validated national source batch file."""
    frame = pd.read_csv(path, keep_default_na=False)
    missing = sorted(set(OFFICIAL_COLUMNS) - set(frame.columns))
    if missing:
        raise ValueError(f"{path} is missing required columns: {missing}")
    frame = frame[OFFICIAL_COLUMNS].copy()
    for column in ("country", "indicator", "unit", "source", "frequency", "source_url", "aggregation"):
        frame[column] = frame[column].astype("string").str.strip()
    frame["index_base"] = frame["index_base"].fillna("").astype("string").str.strip()
    frame["frequency"] = frame["frequency"].str.lower()
    frame["date"] = pd.to_datetime(frame["date"], errors="raise")
    frame["value"] = pd.to_numeric(frame["value"], errors="raise")
    if frame["country"].ne(expected_country).any():
        raise ValueError(f"{path} contains a country other than {expected_country}")
    if frame[["date", "value"]].isna().any().any():
        raise ValueError(f"{path} contains missing dates or numeric values")
    if frame.duplicated(["country", "indicator", "date"]).any():
        raise ValueError(f"{path} contains duplicate observation keys")
    if frame.groupby("indicator")["frequency"].nunique().gt(1).any():
        raise ValueError(f"{path} mixes frequencies within an indicator")
    return frame




def normalize_us_bls_monthly(path: str | Path) -> pd.DataFrame:
    """Normalize the existing BLS monthly panel into the national observations schema."""
    frame = pd.read_csv(path, keep_default_na=False)
    required = {
        "country", "indicator", "date", "value", "unit", "source",
        "source_series_id", "series_name", "frequency", "status", "footnotes",
    }
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValueError(f"{path} is missing required BLS columns: {missing}")
    if frame["country"].astype(str).str.upper().ne("USA").any():
        raise ValueError(f"{path} contains a country other than USA")

    mappings = {
        "cpi_u_sa": (
            "cpi_u_sa", "index_points", "1982-84=100",
            "CPI-U all-items index; seasonally adjusted; series CUSR0000SA0",
        ),
        "unemployment_rate_sa": (
            "unemployment_rate_sa", "percent", "",
            "U-3 unemployment rate; seasonally adjusted; series LNS14000000",
        ),
        "nonfarm_employment_sa": (
            "nonfarm_employment_sa", "thousand_jobs", "",
            "All employees, total nonfarm; seasonally adjusted; series CES0000000001",
        ),
    }
    records: list[dict] = []
    for row in frame.to_dict("records"):
        indicator = str(row["indicator"])
        if indicator not in mappings:
            raise ValueError(f"Unexpected BLS indicator: {indicator}")
        output_indicator, unit, index_base, description = mappings[indicator]
        date = pd.to_datetime(row["date"], errors="raise")
        if date.day != 1:
            raise ValueError(f"BLS monthly date must be first of month: {row['date']}")
        status = str(row["status"]).strip().lower()
        aggregation = description
        if status and status != "observed":
            aggregation += f"; observation status={status}"
        footnotes = str(row["footnotes"]).strip()
        if footnotes:
            aggregation += f"; footnotes={footnotes}"
        _append(
            records,
            country="USA",
            indicator=output_indicator,
            date=date,
            value=row["value"],
            unit=unit,
            source="U.S. Bureau of Labor Statistics (BLS)",
            frequency="monthly",
            index_base=index_base,
            source_url="https://api.bls.gov/publicAPI/v1/timeseries/data/",
            aggregation=aggregation,
        )

    result = pd.DataFrame.from_records(records, columns=OFFICIAL_COLUMNS)
    if result.duplicated(["country", "indicator", "date"]).any():
        raise ValueError(f"{path} contains duplicate BLS observation keys")
    return result


def load_validated_national_sources(data_dir: str | Path) -> list[pd.DataFrame]:
    """Load every committed, previously validated national pilot available in this repo."""
    root = Path(data_dir)
    frames = [
        normalize_us_bls_monthly(root / "us_monthly_indicators.csv"),
        normalize_flat_national_source(
            root / "russia_national_observations.csv", expected_country="RUS"
        ),
        normalize_flat_national_source(
            root / "korea_national_observations.csv", expected_country="KOR"
        ),
        normalize_france_sources(
            root / "insee_fr_annual_pilot.csv",
            root / "insee_fr_monthly_quarterly_raw.csv",
        ),
        normalize_netherlands_sources(
            root / "cbs_nld_annual_pilot.csv",
            root / "cbs_nld_monthly_raw.csv",
            root / "cbs_nld_annual_gdp_raw.csv",
        ),
        normalize_luxembourg_sources(
            root / "statec_lu_annual_pilot.csv",
            root / "statec_lu_monthly_annual_raw.csv",
        ),
        normalize_belgium_sources(
            root / "statbel_belgium_cpi.csv",
            root / "nbb_belgium_gdp_pilot.csv",
        ),
        normalize_flat_national_source(
            root / "switzerland_national_observations.csv", expected_country="CHE"
        ),
        normalize_flat_national_source(
            root / "australia_national_observations.csv", expected_country="AUS"
        ),
        normalize_flat_national_source(
            root / "canada_national_observations.csv", expected_country="CAN"
        ),
        normalize_flat_national_source(
            root / "brazil_national_observations.csv", expected_country="BRA"
        ),
        normalize_flat_national_source(
            root / "india_national_observations.csv", expected_country="IND"
        ),
        normalize_flat_national_source(
            root / "singapore_national_observations.csv", expected_country="SGP"
        ),
        normalize_flat_national_source(
            root / "uk_national_observations.csv", expected_country="GBR"
        ),
        normalize_flat_national_source(
            root / "spain_national_observations.csv", expected_country="ESP"
        ),
        normalize_flat_national_source(
            root / "austria_national_observations.csv", expected_country="AUT"
        ),
        normalize_flat_national_source(
            root / "sweden_national_observations.csv", expected_country="SWE"
        ),
        normalize_flat_national_source(
            root / "germany_national_observations.csv", expected_country="DEU"
        ),
        normalize_flat_national_source(
            root / "italy_national_observations.csv", expected_country="ITA"
        ),
    ]
    return frames
