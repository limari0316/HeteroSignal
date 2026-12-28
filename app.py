"""Interactive Streamlit dashboard for HeteroSignal."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from heterosignal.evidence import format_directional_phrases

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "processed"
SOURCE_REGISTRY = ROOT / "data" / "source_registry"

INDICATORS = {
    "NY.GDP.MKTP.KD.ZG": "GDP growth",
    "FP.CPI.TOTL.ZG": "Inflation",
    "SL.UEM.TOTL.ZS": "Unemployment",
    "SP.POP.TOTL": "Population",
    "NE.TRD.GNFS.ZS": "Trade (% of GDP)",
    "BX.KLT.DINV.WD.GD.ZS": "FDI net inflows (% of GDP)",
}
SIGNALS = {
    "inflation_pressure": "Inflation pressure",
    "labour_weakness": "Labour weakness",
    "economic_slowdown": "Economic slowdown",
}

def format_period_label(value: object, frequency: object) -> str:
    """Format observation dates using the source series' native frequency."""
    date = pd.to_datetime(value, errors="coerce")
    if pd.isna(date):
        return str(value)
    normalized_frequency = str(frequency).strip().lower()
    if normalized_frequency in {"annual", "annually", "year", "yearly"}:
        return date.strftime("%Y")
    if normalized_frequency in {"quarterly", "quarter"}:
        return f"{date.year} Q{date.quarter}"
    if normalized_frequency in {"monthly", "month"}:
        return date.strftime("%Y-%m")
    if normalized_frequency in {"weekly", "week"}:
        return f"{date.isocalendar().year}-W{date.isocalendar().week:02d}"
    return date.strftime("%Y-%m-%d")


@st.cache_data
def read_csv(name: str) -> pd.DataFrame:
    path = DATA / name
    return pd.read_csv(path) if path.exists() else pd.DataFrame()


@st.cache_data
def read_json(name: str) -> dict:
    path = DATA / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


@st.cache_data
def read_source_registry_csv(name: str) -> pd.DataFrame:
    path = SOURCE_REGISTRY / name
    return pd.read_csv(path) if path.exists() else pd.DataFrame()


@st.cache_data
def read_source_registry_json(name: str) -> dict:
    path = SOURCE_REGISTRY / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


st.set_page_config(
    page_title="HeteroSignal | Economic Intelligence",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .block-container {padding-top: 2rem; padding-bottom: 3rem; max-width: 1440px;}
    [data-testid="stMetric"] {background: rgba(120,130,150,.08); padding: 14px 16px; border-radius: 12px;}
    .hero {padding: 1.4rem 1.6rem; border: 1px solid rgba(128,140,160,.25);
           border-radius: 18px; background: linear-gradient(120deg, rgba(28,78,100,.18), rgba(90,70,120,.12));}
    .muted {color: #8993a4; font-size: .9rem;}
    </style>
    """,
    unsafe_allow_html=True,
)

observations = read_csv("international_indicators.csv")
official_national = read_csv("national_official_observations.csv")
documents = read_csv("official_economic_text_signals.csv")
coverage = read_csv("coverage_report.csv")
ml_metrics = read_csv("ml_gdp_growth_metrics.csv")
ml_predictions = read_csv("ml_gdp_growth_predictions.csv")
ml_metadata = read_json("ml_gdp_growth_metadata.json")
ml_diagnostics = read_csv("ml_gdp_growth_diagnostics.csv")
ml_temporal = read_csv("ml_gdp_growth_temporal_validation.csv")
ml_importance = read_csv("ml_gdp_growth_feature_importance.csv")
forecast_metrics = read_csv("forecast_baseline_metrics.csv")
forecast_predictions = read_csv("forecast_baseline_predictions.csv")
bls = read_csv("us_monthly_indicators.csv")
bls_metadata = read_json("us_monthly_indicators.metadata.json")
monthly = read_csv("us_monthly_integrated_features.csv")
monthly_metadata = read_json("us_monthly_integrated_features.metadata.json")
graph = read_json("heterosignal_provenance_graph.metadata.json")
monthly_graph = read_json("heterosignal_us_monthly_provenance_graph.metadata.json")
france_national = read_csv("insee_fr_annual_pilot.csv")
netherlands_national = read_csv("cbs_nld_annual_pilot.csv")
luxembourg_national = read_csv("statec_lu_annual_pilot.csv")
belgium_national = read_csv("nbb_belgium_gdp_pilot.csv")
france_pilot_metadata = read_json("insee_fr_pilot_metadata.json")
netherlands_pilot_metadata = read_json("cbs_nld_pilot_metadata.json")
luxembourg_pilot_metadata = read_json("statec_lu_pilot_metadata.json")
belgium_pilot_metadata = read_json("nbb_belgium_gdp_pilot_metadata.json")
istat_dataflow_discovery = read_json("istat_sdmx_dataflow_discovery.json")
istat_codelists = read_json("istat_sdmx_codelists.json")
istat_gdp_constraints = read_json("istat_gdp_available_constraints.json")
istat_gdp_observation_test = read_json("istat_gdp_observation_test.json")
istat_rss_catalogue = read_json("istat_rss_catalogue.json")
bcb_sgs_discovery = read_json("bcb_sgs_odata_discovery.json")
statbel_cpi = read_csv("statbel_belgium_cpi.csv")
statbel_cpi_metadata = read_json("statbel_belgium_cpi_metadata.json")
statbel_unemployment = read_csv("statbel_belgium_unemployment.csv")
statbel_unemployment_metadata = read_json("statbel_belgium_unemployment_metadata.json")
national_reconciliation = read_csv("national_wdi_reconciliation.csv")
text_metadata = read_json("official_economic_text_signals.metadata.json")
national_metadata = read_json("national_official_observations.metadata.json")
national_comparability_assessment = read_json("national_comparability_assessment.json")
wdi_metadata = read_json("international_indicators.metadata.json")
integrity_manifest = read_json("integrity_manifest.json")
source_registry = read_source_registry_csv("national_organization_registry.csv")
documented_endpoints = read_source_registry_csv("documented_endpoints.csv")
source_registry_metadata = read_source_registry_json("registry_metadata.json")
api_catalogue = read_json("official_api_catalogues.json")

if observations.empty:
    st.error("The official WDI dataset could not be loaded. Check the repository data files.")
    st.stop()

observations["date"] = pd.to_datetime(observations["date"], errors="coerce")
if not documents.empty:
    documents["published_at"] = pd.to_datetime(documents["published_at"], errors="coerce", utc=True)
if not bls.empty:
    bls["date"] = pd.to_datetime(bls["date"], errors="coerce")
if not official_national.empty:
    official_national["date"] = pd.to_datetime(official_national["date"], errors="coerce")
if not statbel_cpi.empty:
    statbel_cpi["date"] = pd.to_datetime(statbel_cpi["date"], errors="coerce")
    statbel_cpi["base_year"] = pd.to_numeric(statbel_cpi["base_year"], errors="coerce")
if not statbel_unemployment.empty:
    statbel_unemployment["date"] = pd.to_datetime(statbel_unemployment["date"], errors="coerce")
    statbel_unemployment["value"] = pd.to_numeric(statbel_unemployment["value"], errors="coerce")

st.sidebar.title("HeteroSignal")
st.sidebar.caption("Heterogeneous economic data integration")
page = st.sidebar.radio(
    "Explore",
    ["Overview", "Country Explorer", "Official National Data", "Forecasting & Model Evaluation", "News & Signals", "Data & Knowledge Graph", "National Data Comparison", "Data Catalogue & Coverage"],
)
st.sidebar.divider()
st.sidebar.caption("Dataset mode")
st.sidebar.info("Official observations are shown by default. Synthetic examples are not mixed into these results.")
st.sidebar.caption("Sources: World Bank WDI · national statistical offices · U.S. BLS · central banks")

st.markdown(
    '<div class="hero"><h1>HeteroSignal</h1>'
    '<p>Connecting heterogeneous economic data to explore early-warning signals.</p>'
    '<span class="muted">Research prototype · Official data and transparent experimental methods</span></div>',
    unsafe_allow_html=True,
)

countries = sorted(observations["country"].dropna().astype(str).unique())
years = sorted(observations["date"].dropna().dt.year.unique().tolist())
latest_year = int(max(years))
total_obs = len(observations)
doc_count = len(documents)
nonzero_docs = 0
if not documents.empty and all(c in documents for c in SIGNALS):
    nonzero_docs = int(documents[list(SIGNALS)].fillna(0).abs().sum(axis=1).gt(0).sum())

if page == "Overview":
    st.markdown("## Global research overview")
    st.write(
        "HeteroSignal integrates annual macroeconomic indicators and official economic publications "
        "to explore how economic conditions and text-based signals can be studied together."
    )
    st.caption(
        "Research prototype · Historical observations are not live data · Experimental signals are not validated risk alerts"
    )

    country_count = observations["country"].nunique()
    indicator_count = observations["indicator"].nunique()
    first_year, last_year = int(min(years)), int(max(years))
    expected_cells = country_count * indicator_count * (last_year - first_year + 1)
    observed_cells = observations[["country", "indicator", "date"]].drop_duplicates().shape[0]
    completeness = 100 * observed_cells / expected_cells if expected_cells else 0
    signal_matches = int(text_metadata.get("documents_with_signal", nonzero_docs))
    signal_rate = float(text_metadata.get("document_signal_rate", 0)) * 100

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Countries", f"{country_count}")
    k2.metric("Annual indicators", f"{indicator_count}")
    k3.metric("WDI observations", f"{total_obs:,}")
    k4.metric("Panel completeness", f"{completeness:.1f}%")
    st.caption(
        f"World Bank WDI panel · {first_year}–{last_year} · "
        f"{observed_cells:,} observed country–indicator–year cells out of {expected_cells:,} expected."
    )

    # The native-frequency national layer is deliberately reported separately
    # from the annual WDI panel: its monthly, quarterly and annual series are
    # not resampled or silently combined with WDI observations.
    native_country_count = (
        int(official_national["country"].nunique())
        if not official_national.empty else 0
    )
    native_series_count = (
        int(official_national[["country", "indicator"]].drop_duplicates().shape[0])
        if not official_national.empty else 0
    )
    native_frequency_count = (
        int(official_national["frequency"].nunique())
        if not official_national.empty and "frequency" in official_national
        else 0
    )
    native_observation_count = len(official_national)

    st.markdown("### Official national statistics · native frequency")
    n1, n2, n3, n4 = st.columns(4)
    n1.metric("Countries with national data", f"{native_country_count}")
    n2.metric("National observations", f"{native_observation_count:,}")
    n3.metric("National country-series", f"{native_series_count}")
    n4.metric("Published frequencies", f"{native_frequency_count}")
    if not official_national.empty and "frequency" in official_national:
        frequency_summary = (
            official_national.groupby("frequency", dropna=False)
            .agg(observations=("value", "size"), countries=("country", "nunique"),
                 series=("indicator", "nunique"))
            .reset_index()
            .rename(columns={"frequency": "Published frequency",
                             "observations": "Observations",
                             "countries": "Countries",
                             "series": "Distinct indicator codes"})
        )
        st.dataframe(frequency_summary, use_container_width=True, hide_index=True)
    st.caption(
        "This is a separate national-source layer. Monthly, quarterly and annual "
        "observations retain their published frequency and definitions; they are "
        "not added to the annual WDI panel or interpolated to fill gaps."
    )

    st.markdown("### Global economic picture")
    st.write(
        "Choose an indicator to inspect its latest available value in each country. "
        "The observation year is shown in the table because the latest year can differ across countries."
    )
    overview_indicator = st.selectbox(
        "Explore an indicator", list(INDICATORS),
        format_func=lambda x: INDICATORS[x], key="overview_indicator"
    )
    latest = observations.loc[observations["indicator"] == overview_indicator].copy()
    latest = latest.sort_values("date").groupby("country", as_index=False).tail(1)
    left, right = st.columns([1.35, 1])
    with left:
        fig = px.choropleth(
            latest, locations="country", color="value", hover_name="country",
            hover_data={"date": True, "value": ":.2f", "unit": True, "country": False},
            color_continuous_scale="Tealgrn", projection="natural earth",
            title=f"{INDICATORS[overview_indicator]} · latest available observation",
        )
        fig.update_layout(
            margin=dict(l=0, r=0, t=48, b=0), height=430,
            coloraxis_colorbar_title=latest.unit.iloc[0] if not latest.empty else "Value",
        )
        st.plotly_chart(fig, use_container_width=True)
    with right:
        st.markdown("#### Country values")
        st.dataframe(
            latest[["country", "date", "value", "unit"]].sort_values("value", ascending=False),
            use_container_width=True, hide_index=True, height=390,
            column_config={
                "country": st.column_config.TextColumn("ISO-3"),
                "date": st.column_config.DateColumn("Observation date", format="YYYY"),
                "value": st.column_config.NumberColumn("Value", format="%.2f"),
            },
        )
    st.caption(
        "This is an indicator map, not a composite country-risk score. "
        "Missing observations are not treated as zero; country dates may differ."
    )

    st.markdown("### What is inside the research system?")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("**Structured macro data**")
        st.write(f"{country_count} countries · {indicator_count} indicators · {first_year}–{last_year}")
        st.caption("GDP growth, inflation, unemployment, population, trade and FDI.")
    with c2:
        st.markdown("**Official text publications**")
        st.write(f"{doc_count:,} documents in the current snapshot")
        st.caption("Official central-bank and statistical-source feeds. Coverage is currently uneven.")
    with c3:
        st.markdown("**Provenance graph**")
        st.write(f"{graph.get('node_count', '—'):,} nodes · {graph.get('edge_count', '—'):,} edges" if graph else "Metadata unavailable")
        st.caption("Links observations, indicators, documents and source records; edges describe provenance, not causality.")

    st.markdown("### Current evidence and limitations")
    if "has_macro_topic" in documents.columns:
        topic_docs = int(pd.to_numeric(documents["has_macro_topic"], errors="coerce").fillna(0).gt(0).sum())
        st.metric("Documents mentioning macroeconomic topics", f"{topic_docs:,} / {doc_count:,}")
        st.caption("Broad topic coverage is separate from directional risk/resilience phrase matches.")
    else:
        st.caption("Broad macro-topic coverage will appear after the next successful RSS extraction run.")
    text_left, text_right = st.columns(2)
    with text_left:
        st.metric("Documents with rule matches", f"{signal_matches} / {doc_count}" if doc_count else "0")
        st.caption(f"{signal_rate:.1f}% of documents in this snapshot contain a matched phrase.")
        st.warning(
            "The text-signal component is an early rule-based prototype. "
            "A low match rate does not mean that a country has no economic risks."
        )
    with text_right:
        st.metric("Successful configured text feeds", f"{len(text_metadata.get('successful_sources', []))} / {len(text_metadata.get('configured_sources', []))}" if text_metadata else "—")
        st.caption("Feed availability can change between collection runs. Some configured sources may time out.")
        st.info(
            "Forecasting results are experimental and must be judged against chronological baselines. "
            "The project does not currently provide a validated universal risk score or live early-warning alerts."
        )

    risk_columns = [f"{signal}_risk_matches" for signal in SIGNALS if f"{signal}_risk_matches" in documents.columns]
    resilience_columns = [f"{signal}_resilience_matches" for signal in SIGNALS if f"{signal}_resilience_matches" in documents.columns]
    if risk_columns and resilience_columns:
        risk_evidence = documents[risk_columns].apply(pd.to_numeric, errors="coerce").fillna(0).gt(0).any(axis=1)
        resilience_evidence = documents[resilience_columns].apply(pd.to_numeric, errors="coerce").fillna(0).gt(0).any(axis=1)
        mixed_evidence = risk_evidence & resilience_evidence
        st.markdown("#### Direction of matched evidence")
        direction_left, direction_middle, direction_right = st.columns(3)
        direction_left.metric("Documents with risk evidence", f"{int(risk_evidence.sum()):,}")
        direction_middle.metric("Documents with resilience evidence", f"{int(resilience_evidence.sum()):,}")
        direction_right.metric("Documents with mixed evidence", f"{int(mixed_evidence.sum()):,}")
        st.caption(
            "Risk and resilience evidence can coexist in one document. "
            "These counts overlap and are not additive; phrase matches indicate text direction, "
            "not verified macroeconomic conditions."
        )

    article_attempted = int(text_metadata.get("article_pages_attempted", 0)) if text_metadata else 0
    article_enriched = int(text_metadata.get("article_pages_enriched", 0)) if text_metadata else 0
    article_unavailable = int(text_metadata.get("article_pages_unavailable", 0)) if text_metadata else 0
    if article_attempted:
        st.markdown("### Linked article text enrichment")
        a1, a2, a3 = st.columns(3)
        a1.metric("Article pages attempted", f"{article_attempted:,}")
        a2.metric("Successfully enriched", f"{article_enriched:,}")
        a3.metric("Unavailable / fallback", f"{article_unavailable:,}")
        st.caption(
            "Article text is fetched transiently for signal extraction. "
            "Only derived matches and source provenance are retained; unavailable pages fall back to RSS text."
        )

    st.markdown("### Explore the platform")
    modules = [
        ("Country Explorer", "Inspect country-level histories, compare indicators and review coverage."),
        ("Forecasting & Model Evaluation", "Compare forecasting experiments, baselines and temporal validation."),
        ("News & Signals", "Inspect official publications and the phrases matched by prototype rules."),
        ("Data & Knowledge Graph", "Explore source provenance and the structure of the integration graph."),
    ]
    module_cols = st.columns(4)
    for column, (name, description) in zip(module_cols, modules):
        with column:
            st.markdown(f"**{name}**")
            st.caption(description)

elif page == "Country Explorer":
    st.subheader("Country Explorer")
    st.write(
        "Build a country profile from annual indicators. Latest values, observation years, "
        "historical trends and source coverage are shown together."
    )
    country_names = {
        "GBR": "United Kingdom", "ITA": "Italy", "ESP": "Spain", "BEL": "Belgium",
        "AUT": "Austria", "FRA": "France", "USA": "United States", "AUS": "Australia",
        "RUS": "Russia", "LUX": "Luxembourg", "DEU": "Germany", "NLD": "Netherlands",
        "SWE": "Sweden", "CHE": "Switzerland", "CAN": "Canada", "JPN": "Japan",
        "KOR": "South Korea", "IND": "India", "BRA": "Brazil", "SGP": "Singapore",
    }
    selector_col, period_col = st.columns([1, 2])
    country = selector_col.selectbox(
        "Select a country", countries,
        index=countries.index("USA") if "USA" in countries else 0,
        format_func=lambda code: f"{country_names.get(code, code)} ({code})",
    )
    min_year, max_year = int(min(years)), int(max(years))
    year_range = period_col.slider(
        "Analysis period", min_year, max_year, (min_year, max_year)
    )
    country_data = observations[
        (observations.country == country)
        & observations.date.dt.year.between(year_range[0], year_range[1])
    ].copy()
    st.markdown(f"### {country_names.get(country, country)} · {country}")
    if country_data.empty:
        st.warning("No observations are available for this country and period.")
    else:
        st.caption(
            f"{country_data.date.dt.year.nunique()} observation years · "
            f"{country_data.indicator.nunique()} of {len(INDICATORS)} indicators represented."
        )
        st.markdown("#### Latest available indicator values")
        for row_start in range(0, len(INDICATORS), 3):
            cols = st.columns(3)
            for col, code in zip(cols, list(INDICATORS)[row_start:row_start + 3]):
                series = country_data[country_data.indicator == code].sort_values("date")
                with col:
                    if series.empty:
                        st.metric(INDICATORS[code], "No data")
                        st.caption("No observation in selected period.")
                    else:
                        latest_row = series.iloc[-1]
                        previous_row = series.iloc[-2] if len(series) > 1 else None
                        delta = float(latest_row.value - previous_row.value) if previous_row is not None else None
                        st.metric(
                            INDICATORS[code], f"{latest_row.value:,.2f}",
                            delta=f"{delta:+,.2f}" if delta is not None else None,
                            help=f"Latest observation: {latest_row.date.year}; unit: {latest_row.unit}.",
                        )
                        st.caption(f"{latest_row.date.year} · {latest_row.unit}")

        st.markdown("#### Indicator history")
        trend_indicator = st.selectbox(
            "Choose an indicator", list(INDICATORS),
            format_func=lambda code: INDICATORS[code], key="country_trend_indicator",
        )
        trend = country_data[country_data.indicator == trend_indicator].sort_values("date")
        if not trend.empty:
            fig = px.line(
                trend, x="date", y="value", markers=True,
                title=f"{INDICATORS[trend_indicator]} · {country_names.get(country, country)}",
                hover_data={"unit": True, "source": True},
            )
            fig.update_layout(
                height=410, xaxis_title="Year", yaxis_title=trend.unit.iloc[0],
                margin=dict(l=10, r=10, t=55, b=10),
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No observations for this indicator in the selected period.")

        st.markdown("#### Compare with other countries")
        peer_default = [country]
        for candidate in ["GBR", "FRA", "DEU", "USA"]:
            if candidate in countries and candidate not in peer_default and len(peer_default) < 4:
                peer_default.append(candidate)
        peers = st.multiselect(
            "Countries to compare", countries, default=peer_default,
            format_func=lambda code: f"{country_names.get(code, code)} ({code})",
            key="country_peer_selection",
        )
        comparison_years = sorted(
            observations.loc[
                (observations.indicator == trend_indicator)
                & observations.country.isin(peers), "date"
            ].dt.year.unique().tolist()
        )
        if comparison_years:
            selected_compare_year = st.select_slider(
                "Comparison year", options=comparison_years,
                value=max(comparison_years), key="country_compare_year",
            )
            compare = observations[
                (observations.indicator == trend_indicator)
                & observations.country.isin(peers)
                & (observations.date.dt.year == selected_compare_year)
            ].copy()
            compare["country_label"] = compare.country.map(
                lambda code: f"{country_names.get(code, code)} ({code})"
            )
            compare["selected_country"] = compare.country.eq(country)
            compare = compare.sort_values("value", ascending=False)
            if not compare.empty:
                fig = px.bar(
                    compare, x="country_label", y="value", color="selected_country",
                    color_discrete_map={True: "#247a78", False: "#9aa6b2"},
                    hover_data={"country": True, "unit": True, "selected_country": False},
                    title=f"{INDICATORS[trend_indicator]} · {selected_compare_year}",
                )
                fig.update_layout(
                    height=360, xaxis_title="", yaxis_title=compare.unit.iloc[0],
                    showlegend=False, margin=dict(l=10, r=10, t=55, b=10),
                )
                st.plotly_chart(fig, use_container_width=True)
                if country not in compare.country.values:
                    st.caption("The selected country has no observation for this indicator in the comparison year.")
        else:
            st.info("Choose at least one country with observations for this indicator.")

        st.markdown("#### Data coverage for this country")
        if not coverage.empty:
            country_coverage = coverage[coverage.country == country].copy()
            if not country_coverage.empty:
                country_coverage["indicator_name"] = country_coverage.indicator.map(INDICATORS)
                country_coverage = country_coverage.sort_values("completeness_pct")
                fig = px.bar(
                    country_coverage, x="completeness_pct", y="indicator_name",
                    orientation="h", text="completeness_pct",
                    title="Available observations against expected years",
                )
                fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
                fig.update_layout(
                    height=330, xaxis_title="Completeness (%)", yaxis_title="",
                    xaxis_range=[0, 110], margin=dict(l=10, r=35, t=55, b=10),
                )
                st.plotly_chart(fig, use_container_width=True)
                st.dataframe(
                    country_coverage[[
                        "indicator_name", "expected_years", "observed_years",
                        "missing_years", "completeness_pct",
                    ]].rename(columns={
                        "indicator_name": "Indicator", "expected_years": "Expected years",
                        "observed_years": "Observed years", "missing_years": "Missing years",
                        "completeness_pct": "Completeness (%)",
                    }),
                    use_container_width=True, hide_index=True,
                )
        st.markdown("#### Source observations")
        evidence_indicator = st.selectbox(
            "Filter the observation table", list(INDICATORS),
            format_func=lambda code: INDICATORS[code], key="country_evidence_indicator",
        )
        evidence = country_data[country_data.indicator == evidence_indicator].sort_values("date", ascending=False)
        if not evidence.empty:
            st.dataframe(
                evidence[["date", "value", "unit", "source"]].rename(columns={
                    "date": "Year", "value": "Value", "unit": "Unit", "source": "Source"
                }),
                use_container_width=True, hide_index=True,
            )
        else:
            st.info("No source observations for this indicator in the selected period.")
    st.markdown("### Supplementary national statistics")
    st.write(
        "The national layer below is loaded from the same canonical processed dataset used by "
        "the repository catalogue. It retains each source series at its published frequency."
    )
    if official_national.empty:
        st.info("No supplementary national series are available for this country.")
    else:
        native_country = official_national[official_national["country"] == country].copy()
        if native_country.empty:
            st.info("No national-frequency series are currently integrated for this country.")
        else:
            native_indicators = sorted(native_country["indicator"].dropna().astype(str).unique())
            def native_label(code: str) -> str:
                item = native_country[native_country["indicator"] == code].iloc[0]
                details = [str(item.get("frequency", "frequency unavailable")),
                           str(item.get("unit", "unit unavailable"))]
                base = item.get("index_base")
                if pd.notna(base) and str(base).strip():
                    details.append(f"base {base}")
                return f"{code} · " + " · ".join(details)

            native_indicator = st.selectbox(
                "Choose a national series",
                native_indicators,
                format_func=native_label,
                key="country_native_indicator",
            )
            native_series = native_country[
                native_country["indicator"] == native_indicator
            ].sort_values("date").copy()
            if not native_series.empty:
                first = native_series.iloc[0]
                st.caption(
                    f"Source: {first.get('source', 'Not recorded')} · "
                    f"Frequency: {first.get('frequency', 'Not recorded')} · "
                    f"Unit: {first.get('unit', 'Not recorded')} · "
                    f"Index base: {first.get('index_base') if pd.notna(first.get('index_base')) else 'Not applicable'}"
                )
                fig = px.line(
                    native_series, x="date", y="value", markers=True,
                    title=f"{native_indicator} · {country_names.get(country, country)}",
                    hover_data={
                        "unit": True, "source": True, "frequency": True,
                        "index_base": True, "aggregation": True,
                    },
                )
                fig.update_layout(
                    height=390, xaxis_title="Observation date",
                    yaxis_title=str(first.get("unit", "Value")),
                    margin=dict(l=10, r=10, t=55, b=10),
                )
                st.plotly_chart(fig, use_container_width=True)
                native_columns = [
                    c for c in ["date", "value", "unit", "frequency", "index_base",
                                "source", "aggregation", "source_url"]
                    if c in native_series.columns
                ]
                st.dataframe(
                    native_series[native_columns].rename(columns={
                        "date": "Observation date", "value": "Value", "unit": "Unit",
                        "frequency": "Frequency", "index_base": "Index base",
                        "source": "Publisher", "aggregation": "Series definition",
                        "source_url": "Official source",
                    }),
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "Observation date": st.column_config.DateColumn(format="YYYY-MM-DD"),
                        "Value": st.column_config.NumberColumn(format="%.4f"),
                        "Official source": st.column_config.LinkColumn(display_text="Open source"),
                    },
                )
                st.download_button(
                    "Download selected national series",
                    data=native_series.to_csv(index=False).encode("utf-8"),
                    file_name=f"{country}_{native_indicator}.csv",
                    mime="text/csv",
                    key="download_country_native_series",
                )
            st.caption(
                "National series are not blended into the annual WDI charts. Different frequencies, "
                "index bases, seasonal-adjustment conventions and indicator definitions remain separate."
            )
    st.caption(
        "Historical WDI observations are from the committed World Bank extract. Missing values are not zero; "
        "year-to-year differences are descriptive, not causal."
    )

elif page == "Forecasting & Model Evaluation":
    st.subheader("Forecasting & Model Evaluation")
    st.write(
        "This section evaluates whether historical macroeconomic information helps estimate "
        "annual GDP growth. It compares simple reference methods with tree-based machine-learning "
        "models and tests performance on later time periods."
    )
    st.info(
        "**Target:** annual GDP growth (percentage points). "
        "**Main evaluation:** chronological holdout covering 2020–2025; "
        "training data end in 2019. The holdout contains 120 country-year observations. "
        "A separate expanding-window exercise checks performance across earlier periods."
    )
    st.caption(
        "These are retrospective experiments on historical WDI data. They do not reconstruct "
        "what information was available to forecasters in real time, and they are not crisis alerts."
    )
    if ml_metadata:
        with st.expander("Inspect model design and data limitations"):
            st.write(f"**Experiment:** {ml_metadata.get('experiment', 'Not recorded')}")
            st.write(f"**Source:** {ml_metadata.get('source_file', 'Not recorded')}")
            st.write(f"**Feature lags:** {ml_metadata.get('feature_lag_design', {})}")
            st.write(
                f"**Rows:** {ml_metadata.get('rows_used', '—')} used; "
                f"{ml_metadata.get('rows_excluded_for_incomplete_lags', '—')} excluded for incomplete lags. "
                f"**Countries:** {ml_metadata.get('n_countries', '—')}."
            )
            st.write(f"**Caveat:** {ml_metadata.get('caveat', 'No caveat recorded')}")

    st.markdown("### 1. Chronological holdout benchmark")
    if not ml_metrics.empty:
        display = ml_metrics.copy()
        display["model"] = display["model"].str.replace("_", " ").str.title()
        display = display.sort_values("mae", ascending=True)
        best = display.iloc[0]
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Lowest holdout MAE", f"{best.mae:.3f}", help=f"Method: {best.model}")
        m2.metric("Corresponding RMSE", f"{best.rmse:.3f}")
        m3.metric("Corresponding R²", f"{best.r2:.3f}")
        m4.metric("Test observations", f"{int(display.n_test.max()):,}")
        st.caption(
            f"Best by holdout MAE in this snapshot: **{best.model}**. "
            f"Training observations per method: {int(display.n_train.max()):,}; "
            f"test period: {display.test_start_date.min()[:4]}–{display.test_end_date.max()[:4]}."
        )
        metric_plot = display.melt(
            id_vars=["model"], value_vars=["mae", "rmse"],
            var_name="metric", value_name="error",
        )
        metric_plot["metric"] = metric_plot["metric"].map({"mae": "MAE", "rmse": "RMSE"})
        fig = px.bar(
            metric_plot, x="model", y="error", color="metric", barmode="group",
            category_orders={"model": display["model"].tolist()},
            title="Holdout error by method · lower is better",
        )
        fig.update_layout(height=390, xaxis_title="", yaxis_title="Error (GDP-growth percentage points)")
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(
            display[["model", "n_train", "n_test", "train_end_date", "test_start_date",
                     "test_end_date", "mae", "rmse", "r2"]].rename(columns={
                "model": "Method", "n_train": "Training rows", "n_test": "Test rows",
                "train_end_date": "Training ends", "test_start_date": "Test starts",
                "test_end_date": "Test ends", "mae": "MAE", "rmse": "RMSE", "r2": "R²",
            }),
            use_container_width=True, hide_index=True,
            column_config={
                "MAE": st.column_config.NumberColumn(format="%.3f"),
                "RMSE": st.column_config.NumberColumn(format="%.3f"),
                "R²": st.column_config.NumberColumn(format="%.3f"),
            },
        )
        st.caption(
            "**How to read this table:** MAE is the average absolute error; RMSE penalizes larger errors more; "
            "R² compares the model with a test-set mean reference (negative values indicate worse performance "
            "than that reference). MAE and RMSE are measured in GDP-growth percentage points."
        )
        st.warning(
            "The best holdout R² is modest. A positive R² does not by itself establish reliable forecasting, "
            "and these results are not a validated early-warning system."
        )

        if not ml_predictions.empty:
            st.markdown("### Holdout predictions · actual versus estimated GDP growth")
            prediction_countries = sorted(ml_predictions["country"].dropna().unique())
            prediction_models = sorted(ml_predictions["model"].dropna().unique())
            p1, p2 = st.columns(2)
            with p1:
                prediction_country = st.selectbox("Prediction country", prediction_countries)
            with p2:
                prediction_model = st.selectbox("Prediction method", prediction_models)
            prediction_view = ml_predictions[
                (ml_predictions["country"] == prediction_country)
                & (ml_predictions["model"] == prediction_model)
            ].copy().sort_values("date")
            if not prediction_view.empty:
                prediction_long = prediction_view.melt(
                    id_vars=["date"],
                    value_vars=["actual_gdp_growth", "predicted_gdp_growth"],
                    var_name="series", value_name="GDP growth",
                )
                prediction_long["series"] = prediction_long["series"].map({
                    "actual_gdp_growth": "Actual",
                    "predicted_gdp_growth": "Predicted",
                })
                fig = px.line(
                    prediction_long, x="date", y="GDP growth", color="series", markers=True,
                    title=f"Actual and predicted GDP growth · {prediction_country} · {prediction_model.replace('_', ' ').title()}",
                )
                fig.update_layout(height=360, xaxis_title="Holdout year", yaxis_title="GDP growth (%)")
                st.plotly_chart(fig, use_container_width=True)
                st.dataframe(prediction_view, use_container_width=True, hide_index=True)

        if not ml_temporal.empty:
            st.markdown("### 2. Expanding-window temporal validation")
            st.write(
                "Each fold trains on earlier years and evaluates the following three-year block. "
                "This checks whether the ranking of methods persists across different historical periods."
            )
            temporal_summary = ml_temporal.groupby("model", as_index=False).agg(
                mean_fold_mae=("mae", "mean"), mean_fold_rmse=("rmse", "mean"),
                folds=("fold", "nunique"), test_observations=("n_test", "sum"),
            ).sort_values("mean_fold_mae")
            temporal_summary["model"] = temporal_summary["model"].str.replace("_", " ").str.title()
            st.dataframe(
                temporal_summary.rename(columns={
                    "model": "Method", "mean_fold_mae": "Mean fold MAE",
                    "mean_fold_rmse": "Mean fold RMSE", "folds": "Folds",
                    "test_observations": "Test observations",
                }),
                use_container_width=True, hide_index=True,
                column_config={
                    "Mean fold MAE": st.column_config.NumberColumn(format="%.3f"),
                    "Mean fold RMSE": st.column_config.NumberColumn(format="%.3f"),
                },
            )
            temporal_plot = ml_temporal.copy()
            temporal_plot["model"] = temporal_plot["model"].str.replace("_", " ").str.title()
            temporal_plot["test_period"] = (
                temporal_plot["test_start_year"].astype(int).astype(str)
                + "–" + temporal_plot["test_end_year"].astype(int).astype(str)
            )
            fig = px.line(
                temporal_plot, x="test_period", y="mae", color="model", markers=True,
                title="MAE across expanding-window test periods",
            )
            fig.update_layout(height=390, xaxis_title="Three-year test period",
                              yaxis_title="MAE (GDP-growth percentage points)")
            st.plotly_chart(fig, use_container_width=True)
            st.caption(
                "The best method can change between folds. Fold averages are a separate evaluation "
                "from the final 2020–2025 holdout and should not be mixed into one score."
            )

        if not ml_diagnostics.empty:
            st.markdown("### 3. Where do holdout errors occur?")
            year_diag = ml_diagnostics[ml_diagnostics.group_level == "year"].copy()
            if not year_diag.empty:
                year_diag["model"] = year_diag["model"].str.replace("_", " ").str.title()
                fig = px.line(year_diag, x="group", y="mae", color="model", markers=True,
                              title="MAE by holdout year")
                fig.update_layout(height=350, xaxis_title="Test year",
                                  yaxis_title="MAE (GDP-growth percentage points)")
                st.plotly_chart(fig, use_container_width=True)
            country_diag = ml_diagnostics[
                (ml_diagnostics.group_level == "country")
                & (ml_diagnostics.model == "extra_trees")
            ].sort_values("mae", ascending=False)
            if country_diag.empty:
                country_diag = ml_diagnostics[
                    (ml_diagnostics.group_level == "country")
                    & (ml_diagnostics.model == "random_forest")
                ].sort_values("mae", ascending=False)
            if not country_diag.empty:
                fig = px.bar(
                    country_diag, x="group", y="mae",
                    title=f"{country_diag.model.iloc[0].replace('_', ' ').title()} MAE by country",
                )
                fig.update_layout(height=400, xaxis_title="Country",
                                  yaxis_title="MAE (GDP-growth percentage points)")
                st.plotly_chart(fig, use_container_width=True)
            st.caption(
                "These charts break down the same holdout predictions shown above; they are diagnostics, "
                "not additional independent test sets."
            )

        if not ml_importance.empty:
            st.markdown("### 4. Which inputs matter to the Random Forest?")
            top_features = ml_importance.head(12).sort_values("importance_mean")
            fig = px.bar(top_features, x="importance_mean", y="feature", orientation="h",
                         error_x="importance_std",
                         title="Permutation importance on the chronological holdout")
            fig.update_layout(height=440, xaxis_title="Increase in MAE when shuffled", yaxis_title="")
            st.plotly_chart(fig, use_container_width=True)
            st.caption(
                "Permutation importance measures how much holdout error changes when one input is shuffled. "
                "Correlated inputs can share or distort importance; this is not a causal explanation."
            )
    else:
        st.warning("The saved GDP-growth model benchmark is unavailable in this data snapshot.")

    st.markdown("### 5. Rolling-origin baselines for other indicators")
    st.write(
        "A separate experiment evaluates simple forecasting rules across country–indicator series. "
        "Use it to inspect naive and moving-average methods; these results are not the same experiment "
        "as the GDP-growth machine-learning benchmark above."
    )
    if not forecast_metrics.empty:
        f1, f2, f3 = st.columns(3)
        f1.metric("Country–indicator pairs", forecast_metrics.groupby(["country", "indicator"]).ngroups)
        f2.metric("Forecasts evaluated", int(forecast_metrics.n_forecasts.sum()))
        f3.metric("Baseline methods", forecast_metrics.model.nunique())
        fc_country = st.selectbox("Forecast country", sorted(forecast_metrics.country.unique()))
        fc_indicator = st.selectbox(
            "Forecast indicator", sorted(forecast_metrics.indicator.unique()),
            format_func=lambda x: INDICATORS.get(x, x),
        )
        fc = forecast_metrics[
            (forecast_metrics.country == fc_country)
            & (forecast_metrics.indicator == fc_indicator)
        ].copy()
        if not fc.empty:
            fig = px.bar(
                fc, x="model", y=["mae", "rmse"], barmode="group",
                title=f"Rolling-origin errors · {fc_country} · {INDICATORS.get(fc_indicator, fc_indicator)}",
            )
            fig.update_layout(height=360, xaxis_title="", yaxis_title="Forecast error (indicator units)")
            st.plotly_chart(fig, use_container_width=True)
            st.dataframe(fc, use_container_width=True, hide_index=True)
            if not forecast_predictions.empty:
                prediction_rows = forecast_predictions[
                    (forecast_predictions["country"] == fc_country)
                    & (forecast_predictions["indicator"] == fc_indicator)
                ].copy()
                if not prediction_rows.empty:
                    prediction_rows["target_date"] = pd.to_datetime(
                        prediction_rows["target_date"], errors="coerce"
                    )
                    prediction_rows = prediction_rows.sort_values("target_date")
                    baseline_long = prediction_rows.melt(
                        id_vars=["target_date", "model"],
                        value_vars=["actual", "prediction"],
                        var_name="series", value_name="value",
                    )
                    baseline_long["series"] = baseline_long["series"].map({
                        "actual": "Actual", "prediction": "Predicted"
                    })
                    fig = px.line(
                        baseline_long, x="target_date", y="value", color="series",
                        line_dash="model", markers=True,
                        title=f"Rolling-origin predictions · {fc_country} · {INDICATORS.get(fc_indicator, fc_indicator)}",
                    )
                    fig.update_layout(height=390, xaxis_title="Forecast target year", yaxis_title="Indicator value")
                    st.plotly_chart(fig, use_container_width=True)
                    st.dataframe(prediction_rows, use_container_width=True, hide_index=True)
    else:
        st.info("Rolling-origin baseline metrics are not available in this data snapshot.")
    st.caption("All displayed forecasts are historical back-tests. No future value is presented as an observed fact.")

elif page == "News & Signals":
    st.subheader("Official Publications & Signals")
    st.write(
        "Explore titles and publication metadata collected from official central-bank and "
        "statistical-institution feeds. A transparent keyword system marks a small number of "
        "documents for further review; it does not classify the full economic situation of a country."
    )
    if documents.empty:
        st.warning("No official text records are available in this data snapshot.")
    else:
        docs = documents.copy()
        docs["published_at"] = pd.to_datetime(docs["published_at"], errors="coerce", utc=True)
        signal_cols = list(SIGNALS)
        for col in signal_cols:
            if col not in docs:
                docs[col] = 0
        for col in signal_cols:
            for direction in ("risk", "resilience"):
                name = f"{col}_{direction}_matches"
                if name not in docs:
                    docs[name] = 0
                docs[name] = pd.to_numeric(docs[name], errors="coerce").fillna(0)
        if "signal_count" in docs:
            docs["signal_total"] = pd.to_numeric(docs["signal_count"], errors="coerce").fillna(0)
        else:
            docs["signal_total"] = docs[signal_cols].apply(pd.to_numeric, errors="coerce").fillna(0).abs().sum(axis=1)
        risk_cols = [f"{c}_risk_matches" for c in signal_cols]
        resilience_cols = [f"{c}_resilience_matches" for c in signal_cols]
        docs["has_risk_match"] = docs[risk_cols].gt(0).any(axis=1)
        docs["has_resilience_match"] = docs[resilience_cols].gt(0).any(axis=1)
        docs["has_any_match"] = docs["has_risk_match"] | docs["has_resilience_match"]
        docs["publication_year"] = docs["published_at"].dt.year
        risk_phrase_column = "risk_terms_by_category" if "risk_terms_by_category" in docs else "positive_terms_by_category"
        resilience_phrase_column = "resilience_terms_by_category" if "resilience_terms_by_category" in docs else "negative_terms_by_category"
        if risk_phrase_column in docs:
            docs["risk_matched_phrases"] = docs[risk_phrase_column].apply(
                lambda value: format_directional_phrases(value, SIGNALS)
            )
        else:
            docs["risk_matched_phrases"] = ""
        if resilience_phrase_column in docs:
            docs["resilience_matched_phrases"] = docs[resilience_phrase_column].apply(
                lambda value: format_directional_phrases(value, SIGNALS)
            )
        else:
            docs["resilience_matched_phrases"] = ""

        if "context_review_required" not in docs:
            docs["context_review_required"] = False
        else:
            docs["context_review_required"] = docs["context_review_required"].fillna(False).astype(bool)
        context_review_n = int(docs["context_review_required"].sum())
        if "context_flags_by_category" in docs:
            docs["context_review_flags"] = docs["context_flags_by_category"].apply(
                lambda value: format_directional_phrases(value, SIGNALS)
            )
        else:
            docs["context_review_flags"] = ""

        if "document_context_flags" in docs:
            def format_document_flags(value: object) -> str:
                if isinstance(value, list):
                    return ", ".join(str(flag) for flag in value)
                if isinstance(value, str) and value.strip():
                    try:
                        parsed = json.loads(value)
                    except (TypeError, ValueError):
                        return value
                    if isinstance(parsed, list):
                        return ", ".join(str(flag) for flag in parsed)
                return ""

            document_flags = docs["document_context_flags"].apply(format_document_flags)
            docs["context_review_flags"] = [
                "; ".join(part for part in (phrase_flags, document_flags_value) if part)
                for phrase_flags, document_flags_value
                in zip(docs["context_review_flags"], document_flags)
            ]

        configured = len(text_metadata.get("configured_sources", []))
        successful = len(text_metadata.get("successful_sources", []))
        retrieved = text_metadata.get("retrieved_at_utc")
        total = len(docs)
        matched = int(docs["has_any_match"].sum())
        risk_n = int(docs["has_risk_match"].sum())
        resilience_n = int(docs["has_resilience_match"].sum())
        st.markdown("### Collection snapshot")
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Documents collected", f"{total:,}")
        k2.metric("With phrase matches", f"{matched:,}", f"{matched / total:.1%}" if total else "0%")
        k3.metric("Risk-direction matches", f"{risk_n:,}")
        k4.metric("Resilience-direction matches", f"{resilience_n:,}")
        st.metric("Documents flagged for context review", f"{context_review_n:,}")
        st.caption(
            "Context flags identify possible negation, forecasts, historical periods, "
            "limited populations/sectors or methodological discussion. They do not remove "
            "matches or change scores; they prioritize human review."
        )
        language_labels = {
            "de": "German", "en": "English", "es": "Spanish",
            "fr": "French", "it": "Italian", "sv": "Swedish",
        }
        snapshot_languages = sorted({
            language_labels.get(str(code).lower(), str(code).upper())
            for code in docs["language"].dropna().astype(str).unique()
        }) if "language" in docs else []
        language_summary = ", ".join(snapshot_languages) if snapshot_languages else "not recorded"
        st.caption(
            f"Feed run: {retrieved[:10] if retrieved else 'date not recorded'} · "
            f"{successful} of {configured} configured feeds succeeded · "
            f"Languages represented: {language_summary}."
        )
        if "has_macro_topic" in docs.columns:
            topic_flag = pd.to_numeric(docs["has_macro_topic"], errors="coerce").fillna(0).gt(0)
            topic_n = int(topic_flag.sum())
            topic_cols = [col for col in docs.columns if col.startswith("topic_")]
            topic_labels = {
                "topic_inflation_prices": "Inflation & prices",
                "topic_labour_employment": "Labour & employment",
                "topic_output_activity": "Output & activity",
                "topic_trade_external": "Trade & external sector",
                "topic_investment_business": "Investment & business",
                "topic_household_demand": "Households & demand",
            }
            st.markdown("### Macro-topic coverage (non-directional)")
            st.metric("Documents mentioning at least one macro topic", f"{topic_n:,} / {total:,}",
                      f"{topic_n / total:.1%}" if total else "0%")
            topic_rows = [{
                "Macro topic": topic_labels.get(col, col),
                "Documents": int(pd.to_numeric(docs[col], errors="coerce").fillna(0).gt(0).sum()),
            } for col in topic_cols]
            if topic_rows:
                st.dataframe(pd.DataFrame(topic_rows), hide_index=True, use_container_width=True)
        else:
            st.warning("Macro-topic coverage is not yet present in this RSS snapshot. Run the collection workflow to regenerate it.")
        st.info(
            "Interpretation boundary: macro-topic coverage only indicates that a topic is mentioned. "
            "Directional phrase matches are separate screening flags for human review, not risk probabilities, "
            "sentiment scores, verified events, or predictions. A document can contain both directions. "
            "No match does not mean that no economic risk exists."
        )

        st.markdown("### Filter the publication register")
        f1, f2, f3 = st.columns(3)
        country_values = sorted(docs["country"].dropna().astype(str).unique()) if "country" in docs else []
        source_values = sorted(docs["source"].dropna().astype(str).unique()) if "source" in docs else []
        language_values = sorted(docs["language"].dropna().astype(str).unique()) if "language" in docs else []
        with f1:
            selected_countries = st.multiselect("Geography / country", country_values, default=[])
        with f2:
            selected_sources = st.multiselect("Publisher", source_values, default=[])
        with f3:
            selected_languages = st.multiselect("Language", language_values, default=[])
        f4, f5 = st.columns(2)
        with f4:
            direction_filter = st.selectbox(
                "Evidence direction",
                ["All documents", "Risk-direction match", "Resilience-direction match", "Any phrase match", "No phrase match"],
            )
        with f5:
            category_filter = st.selectbox(
                "Signal category",
                ["All categories"] + signal_cols,
                format_func=lambda x: "All categories" if x == "All categories" else SIGNALS[x],
            )
        search_text = st.text_input("Search publication titles", placeholder="Enter a word or phrase")
        filtered = docs.copy()
        if selected_countries:
            filtered = filtered[filtered["country"].astype(str).isin(selected_countries)]
        if selected_sources:
            filtered = filtered[filtered["source"].astype(str).isin(selected_sources)]
        if selected_languages:
            filtered = filtered[filtered["language"].astype(str).isin(selected_languages)]
        if direction_filter == "Risk-direction match":
            filtered = filtered[filtered["has_risk_match"]]
        elif direction_filter == "Resilience-direction match":
            filtered = filtered[filtered["has_resilience_match"]]
        elif direction_filter == "Any phrase match":
            filtered = filtered[filtered["has_any_match"]]
        elif direction_filter == "No phrase match":
            filtered = filtered[~filtered["has_any_match"]]
        if category_filter != "All categories":
            category_risk = f"{category_filter}_risk_matches"
            category_resilience = f"{category_filter}_resilience_matches"
            filtered = filtered[(filtered[category_risk] > 0) | (filtered[category_resilience] > 0)]
        if search_text.strip():
            filtered = filtered[filtered["title"].fillna("").str.contains(search_text.strip(), case=False, regex=False)]
        filtered = filtered.sort_values("published_at", ascending=False, na_position="last")
        st.caption(f"Showing {len(filtered):,} of {total:,} collected publications.")
        export_left, export_right = st.columns(2)
        with export_left:
            st.download_button(
                "Download filtered publications",
                data=filtered.to_csv(index=False).encode("utf-8-sig"),
                file_name="heterosignal_filtered_publications.csv",
                mime="text/csv",
                key="news_filtered_csv_download",
            )
        with export_right:
            st.download_button(
                "Download complete publication snapshot",
                data=docs.to_csv(index=False).encode("utf-8-sig"),
                file_name="heterosignal_all_publications.csv",
                mime="text/csv",
                key="news_all_csv_download",
            )
        display_columns = [
            c for c in ["published_at", "country", "geography_level", "source", "title", "language",
                        "has_risk_match", "has_resilience_match", "source_url"] if c in filtered.columns
        ]
        st.dataframe(
            filtered[display_columns].rename(columns={
                "published_at": "Published", "country": "Geography", "geography_level": "Geography level",
                "source": "Publisher", "title": "Publication title", "language": "Language",
                "has_risk_match": "Risk phrase match", "has_resilience_match": "Resilience phrase match",
                "source_url": "Official source",
            }),
            use_container_width=True, hide_index=True,
            column_config={
                "Published": st.column_config.DatetimeColumn(format="YYYY-MM-DD"),
                "Official source": st.column_config.LinkColumn(display_text="Open publication"),
            },
        )

        st.markdown("### Directional evidence — human review queues")
        st.caption(
            "The queues show phrases assigned to each direction separately. "
            "They are screening evidence for review, not verified economic events."
        )

        risk_evidence = docs.loc[docs["has_risk_match"]].copy()
        if not risk_evidence.empty:
            risk_evidence["Risk categories"] = risk_evidence.apply(
                lambda row: ", ".join(
                    SIGNALS[col] for col in signal_cols
                    if row[f"{col}_risk_matches"] > 0
                ),
                axis=1,
            )
            evidence_columns = [
                c for c in [
                    "published_at", "country", "source", "title",
                    "Risk categories", "risk_matched_phrases", "context_review_flags", "source_url",
                ] if c in risk_evidence.columns
            ]
            st.markdown("#### Risk-direction evidence")
            st.caption(
                f"{len(risk_evidence)} documents contain at least one risk-direction phrase. "
                "A document may also contain resilience evidence."
            )
            st.dataframe(
                risk_evidence[evidence_columns].rename(columns={
                    "published_at": "Published",
                    "country": "Geography",
                    "source": "Publisher",
                    "title": "Publication title",
                    "risk_matched_phrases": "Risk-direction phrases",
                    "context_review_flags": "Context review flags",
                    "source_url": "Official source",
                }),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Published": st.column_config.DatetimeColumn(format="YYYY-MM-DD"),
                    "Official source": st.column_config.LinkColumn(display_text="Open publication"),
                },
            )
        else:
            st.info("No risk-direction phrase matches are present in this data snapshot.")

        resilience_evidence = docs.loc[docs["has_resilience_match"]].copy()
        if not resilience_evidence.empty:
            resilience_evidence["Resilience categories"] = resilience_evidence.apply(
                lambda row: ", ".join(
                    SIGNALS[col] for col in signal_cols
                    if row[f"{col}_resilience_matches"] > 0
                ),
                axis=1,
            )
            resilience_columns = [
                c for c in [
                    "published_at", "country", "source", "title",
                    "Resilience categories", "resilience_matched_phrases", "context_review_flags", "source_url",
                ] if c in resilience_evidence.columns
            ]
            st.markdown("#### Resilience-direction evidence")
            st.caption(
                f"{len(resilience_evidence)} documents contain at least one resilience-direction phrase. "
                "Positive developments are kept separate from risk-direction evidence."
            )
            st.dataframe(
                resilience_evidence[resilience_columns].rename(columns={
                    "published_at": "Published",
                    "country": "Geography",
                    "source": "Publisher",
                    "title": "Publication title",
                    "resilience_matched_phrases": "Resilience-direction phrases",
                    "context_review_flags": "Context review flags",
                    "source_url": "Official source",
                }),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Published": st.column_config.DatetimeColumn(format="YYYY-MM-DD"),
                    "Official source": st.column_config.LinkColumn(display_text="Open publication"),
                },
            )
        else:
            st.info("No resilience-direction phrase matches are present in this data snapshot.")

        st.markdown("### What kinds of phrases were matched?")
        category_rows = []
        for col in signal_cols:
            category_rows.append({
                "Signal category": SIGNALS[col],
                "Risk-direction documents": int(docs[f"{col}_risk_matches"].gt(0).sum()),
                "Resilience-direction documents": int(docs[f"{col}_resilience_matches"].gt(0).sum()),
            })
        category_summary = pd.DataFrame(category_rows)
        fig = px.bar(
            category_summary, x="Signal category",
            y=["Risk-direction documents", "Resilience-direction documents"],
            barmode="group", title="Documents with matched phrases by category",
        )
        fig.update_layout(height=350, xaxis_title="", yaxis_title="Documents")
        st.plotly_chart(fig, use_container_width=True)

        dated = docs[docs["published_at"].notna()].copy()
        if not dated.empty:
            dated["week"] = dated["published_at"].dt.to_period("W").dt.start_time
            timeline = dated.groupby("week", as_index=False).agg(
                documents=("document_id", "count"),
                risk_matches=("has_risk_match", "sum"),
                resilience_matches=("has_resilience_match", "sum"),
            )
            st.markdown("### Publication activity over time")
            fig = px.line(
                timeline, x="week", y=["documents", "risk_matches", "resilience_matches"],
                markers=True, title="Collected publications and phrase-match counts by week",
            )
            fig.update_layout(height=370, xaxis_title="", yaxis_title="Documents")
            st.plotly_chart(fig, use_container_width=True)

        st.markdown("### Geographic coverage")
        country_documents = docs[docs.get("geography_level", pd.Series(index=docs.index, dtype="object")) == "country"].copy()
        regional_documents = docs[docs.get("geography_level", pd.Series(index=docs.index, dtype="object")) == "region"].copy()
        covered_countries = sorted(country_documents["country"].dropna().astype(str).unique())
        panel_countries = sorted(observations["country"].dropna().astype(str).unique())
        missing_countries = sorted(set(panel_countries) - set(covered_countries))
        geo1, geo2, geo3 = st.columns(3)
        geo1.metric("Countries with publications", f"{len(covered_countries)} / {len(panel_countries)}")
        geo2.metric("National publication records", f"{len(country_documents):,}")
        geo3.metric("Regional records (EMU etc.)", f"{len(regional_documents):,}")
        if covered_countries:
            country_coverage = (
                country_documents.groupby("country", as_index=False)
                .agg(
                    documents=("document_id", "count"),
                    publishers=("source", "nunique"),
                    risk_documents=("has_risk_match", "sum"),
                    resilience_documents=("has_resilience_match", "sum"),
                )
                .sort_values("documents", ascending=False)
            )
            st.dataframe(
                country_coverage.rename(columns={
                    "country": "Country (ISO-3)", "documents": "Documents",
                    "publishers": "Publishers", "risk_documents": "Risk phrase documents",
                    "resilience_documents": "Resilience phrase documents",
                }),
                use_container_width=True, hide_index=True,
            )
        if missing_countries:
            with st.expander(f"Countries without national publication records ({len(missing_countries)})"):
                st.write(", ".join(missing_countries))
        if not regional_documents.empty:
            regional_summary = (
                regional_documents.groupby("country", as_index=False)
                .agg(documents=("document_id", "count"), publishers=("source", "nunique"))
            )
            st.caption("Regional publications are kept separate from country coverage.")
            st.dataframe(
                regional_summary.rename(columns={
                    "country": "Region", "documents": "Documents", "publishers": "Publishers",
                }),
                use_container_width=True, hide_index=True,
            )

        st.markdown("### Coverage and collection health")
        source_coverage = pd.DataFrame(text_metadata.get("source_coverage", []))
        if not source_coverage.empty:
            st.write("Publisher coverage")
            source_coverage = source_coverage.copy()
            source_coverage["Matched documents (%)"] = source_coverage["signal_rate"] * 100
            st.dataframe(
                source_coverage[["source", "documents", "documents_with_signal", "Matched documents (%)"]].rename(columns={
                    "source": "Publisher", "documents": "Documents", "documents_with_signal": "With phrase matches",
                }),
                use_container_width=True, hide_index=True,
                column_config={"Matched documents (%)": st.column_config.NumberColumn(format="%.1f%%")},
            )
        language_coverage = pd.DataFrame(text_metadata.get("language_coverage", []))
        if not language_coverage.empty:
            st.write("Language coverage")
            language_coverage = language_coverage.copy()
            language_coverage["Matched documents (%)"] = language_coverage["signal_rate"] * 100
            st.dataframe(
                language_coverage[["language", "documents", "documents_with_signal", "Matched documents (%)"]].rename(columns={
                    "language": "Language", "documents": "Documents", "documents_with_signal": "With phrase matches",
                }),
                use_container_width=True, hide_index=True,
                column_config={"Matched documents (%)": st.column_config.NumberColumn(format="%.1f%%")},
            )
        errors = text_metadata.get("source_errors", [])
        if errors:
            with st.expander(f"Feed errors ({len(errors)})"):
                st.dataframe(pd.DataFrame(errors), use_container_width=True, hide_index=True)
        st.caption(
            f"The current snapshot contains {language_summary} publications. "
            "Language coverage is uneven and depends on the configured feeds that returned records. "
            "The collector stores publication metadata and matched-term evidence, not full article text."
        )

elif page == "Data & Knowledge Graph":
    st.subheader("Data & Knowledge Graph")
    st.write(
        "Trace how an economic observation or an official publication is connected "
        "to its geography, indicator and original source. The graph describes data lineage, not causality."
    )

    if graph:
        retrieved = graph.get("retrieved_at_utc", "Not recorded")
        node_count = int(graph.get("node_count", 0))
        edge_count = int(graph.get("edge_count", 0))
        node_counts = graph.get("node_type_counts", {})
        edge_counts = graph.get("edge_type_counts", {})

        st.markdown("### International provenance graph")
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Nodes", f"{node_count:,}")
        k2.metric("Relationships", f"{edge_count:,}")
        k3.metric("Numeric observations", f"{node_counts.get('observation', 0):,}")
        k4.metric("Official documents", f"{node_counts.get('document', 0):,}")
        st.caption(f"Snapshot generated: {retrieved}. Raw article text stored in the graph: {'yes' if graph.get('raw_text_stored', False) else 'no'}.")

        st.markdown("### What is inside the graph?")
        left, right = st.columns(2)
        node_frame = pd.DataFrame(
            [{"Node type": key.replace("_", " ").title(), "Count": value}
             for key, value in node_counts.items()]
        ).sort_values("Count", ascending=True)
        edge_frame = pd.DataFrame(
            [{"Relationship": key.replace("_", " ").title(), "Count": value}
             for key, value in edge_counts.items()]
        ).sort_values("Count", ascending=True)

        with left:
            st.markdown("**Node composition**")
            fig = px.bar(node_frame, x="Count", y="Node type", orientation="h")
            fig.update_layout(height=330, xaxis_title="Nodes", yaxis_title="")
            st.plotly_chart(fig, use_container_width=True)
        with right:
            st.markdown("**Relationship composition**")
            fig = px.bar(edge_frame, x="Count", y="Relationship", orientation="h")
            fig.update_layout(height=330, xaxis_title="Relationships", yaxis_title="")
            st.plotly_chart(fig, use_container_width=True)

        st.markdown("### How provenance is connected")
        st.markdown(
            """
            1. **Geography → observation / document** — identifies the country or region associated with a record.
            2. **Observation → indicator** — records what the numeric value measures.
            3. **Observation → source** — records which dataset supplied the value.
            4. **Document → source** — records the publisher of an official publication.
            5. **Document → signal category** — appears only when a rule-based phrase match was recorded.
            """
        )
        st.info(
            "These edges document origin and classification. They do not mean that one country, "
            "indicator, publication or signal caused another."
        )

        with st.expander("Inspect node and relationship counts"):
            st.dataframe(node_frame.sort_values("Count", ascending=False), use_container_width=True, hide_index=True)
            st.dataframe(edge_frame.sort_values("Count", ascending=False), use_container_width=True, hide_index=True)

        st.link_button(
            "Open international GraphML in Gephi Lite",
            "https://lite.gephi.org/?file=https%3A%2F%2Fraw.githubusercontent.com%2Flimari0316%2FHeteroSignal%2Fmain%2Fdata%2Fprocessed%2Fheterosignal_provenance.graphml",
        )
        graph_path = DATA / "heterosignal_provenance.graphml"
        if graph_path.exists():
            st.download_button(
                "Download international provenance GraphML",
                data=graph_path.read_bytes(),
                file_name="heterosignal_provenance.graphml",
                mime="application/graphml+xml",
            )
        st.download_button(
            "Download international graph metadata",
            data=json.dumps(graph, indent=2),
            file_name="heterosignal_provenance_graph.metadata.json",
            mime="application/json",
        )
        st.caption("GraphML can be opened in Gephi or another GraphML-compatible tool; the JSON file documents graph counts and provenance inputs.")
    else:
        st.warning("International graph metadata is unavailable.")

    st.markdown("### Separate U.S. monthly integration graph")
    if monthly_graph:
        monthly_nodes = monthly_graph.get("node_type_counts", {})
        monthly_edges = monthly_graph.get("edge_type_counts", {})
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Nodes", f"{monthly_graph.get('node_count', 0):,}")
        m2.metric("Relationships", f"{monthly_graph.get('edge_count', 0):,}")
        m3.metric("Monthly observations", f"{monthly_nodes.get('observation', 0):,}")
        m4.metric("Documents", f"{monthly_nodes.get('document', 0):,}")
        st.caption(
            f"Snapshot generated: {monthly_graph.get('retrieved_at_utc', 'Not recorded')}. "
            "This is a separate U.S. BLS monthly experiment; it does not replace or merge into the international graph."
        )
        st.link_button(
            "Open U.S. monthly GraphML in Gephi Lite",
            "https://lite.gephi.org/?file=https%3A%2F%2Fraw.githubusercontent.com%2Flimari0316%2FHeteroSignal%2Fmain%2Fdata%2Fprocessed%2Fheterosignal_us_monthly_provenance.graphml",
        )
        monthly_graph_path = DATA / "heterosignal_us_monthly_provenance.graphml"
        if monthly_graph_path.exists():
            st.download_button(
                "Download U.S. monthly provenance GraphML",
                data=monthly_graph_path.read_bytes(),
                file_name="heterosignal_us_monthly_provenance.graphml",
                mime="application/graphml+xml",
            )
        st.download_button(
            "Download U.S. monthly graph metadata",
            data=json.dumps(monthly_graph, indent=2),
            file_name="heterosignal_us_monthly_provenance_graph.metadata.json",
            mime="application/json",
        )
        with st.expander("U.S. graph composition"):
            st.write("**Nodes**")
            st.dataframe(
                pd.DataFrame([{"Node type": k.replace("_", " ").title(), "Count": v} for k, v in monthly_nodes.items()]).sort_values("Count", ascending=False),
                use_container_width=True, hide_index=True,
            )
            st.write("**Relationships**")
            st.dataframe(
                pd.DataFrame([{"Relationship": k.replace("_", " ").title(), "Count": v} for k, v in monthly_edges.items()]).sort_values("Count", ascending=False),
                use_container_width=True, hide_index=True,
            )
    else:
        st.info("The separate U.S. monthly provenance graph is not available in this snapshot.")

    st.markdown("### Scope and limitations")
    st.markdown(
        """
        - The international graph links the committed World Bank annual panel and the current official-publication snapshot.
        - The U.S. monthly graph is a separate integration experiment using BLS observations.
        - The graph stores metadata and derived signal matches, not full article text.
        - A document-to-signal edge records a phrase-rule match; it is not a verified event, risk probability or forecast.
        - The graph currently represents explicit provenance links only; it is not a causal model or a fully connected economic network.
        """
    )



elif page == "Official National Data":
    st.subheader("Official National Data")
    st.write(
        "Explore supplementary national statistics at their original monthly, quarterly or annual frequency. "
        "These observations retain their source, unit, index base and seasonal-adjustment context."
    )
    snapshot_timestamp = national_metadata.get("generated_at_utc", "not recorded")
    st.info(
        f"Historical source vintages and revision deltas are not preserved. "
        f"Current snapshot assembled at {snapshot_timestamp}; this is not a publisher release "
        "timestamp or a source-specific retrieval timestamp. Analyses use the currently saved "
        "historical values, not a real-time data vintage."
    )
    if official_national.empty:
        st.warning("No supplementary official national observations are available in this repository snapshot.")
    else:
        country_labels = {
            "AUS": "Australia", "AUT": "Austria", "BEL": "Belgium",
            "BRA": "Brazil", "CAN": "Canada", "CHE": "Switzerland",
            "DEU": "Germany", "ESP": "Spain", "FRA": "France",
            "GBR": "United Kingdom", "IND": "India", "ITA": "Italy",
            "JPN": "Japan", "KOR": "South Korea", "LUX": "Luxembourg",
            "NLD": "Netherlands", "RUS": "Russia", "SGP": "Singapore",
            "SWE": "Sweden", "USA": "United States",
        }
        available_countries = sorted(official_national["country"].dropna().unique().tolist())

        # Make the complete canonical national layer auditable from the dashboard.
        series_inventory = pd.DataFrame(national_metadata.get("series", []))
        observed_series_count = int(
            official_national[["country", "indicator"]].drop_duplicates().shape[0]
        )
        missing_periods_total = (
            int(pd.to_numeric(series_inventory.get("missing_periods_within_range", pd.Series(dtype=float)), errors="coerce").fillna(0).sum())
            if not series_inventory.empty else 0
        )
        incomplete_series_count = (
            int(pd.to_numeric(series_inventory.get("missing_periods_within_range", pd.Series(dtype=float)), errors="coerce").fillna(0).gt(0).sum())
            if not series_inventory.empty else 0
        )
        coverage_metrics = st.columns(4)
        coverage_metrics[0].metric("National countries", f"{len(available_countries)}")
        coverage_metrics[1].metric("National series", f"{observed_series_count}")
        coverage_metrics[2].metric("National observations", f"{len(official_national):,}")
        coverage_metrics[3].metric("Series with missing periods", f"{incomplete_series_count}")
        if not series_inventory.empty:
            expected_series_count = int(national_metadata.get("series_count", len(series_inventory)))
            if len(series_inventory) != expected_series_count or observed_series_count != expected_series_count:
                st.warning(
                    "The national-series inventory metadata and the canonical observations table do not agree. "
                    "Review the data build before interpreting coverage figures."
                )
            with st.expander("Full national-series inventory and coverage", expanded=False):
                country_inventory = (
                    official_national.groupby("country", as_index=False)
                    .agg(
                        series=("indicator", "nunique"),
                        observations=("value", "size"),
                        frequencies=("frequency", lambda values: ", ".join(sorted(values.dropna().astype(str).unique()))),
                        latest_observation=("date", "max"),
                    )
                    .sort_values("country")
                )
                country_inventory["country_name"] = country_inventory["country"].map(country_labels).fillna(country_inventory["country"])
                st.markdown("**Country-level coverage**")
                st.dataframe(
                    country_inventory[["country_name", "country", "series", "observations", "frequencies", "latest_observation"]].rename(columns={
                        "country_name": "Country", "country": "ISO-3", "series": "Series",
                        "observations": "Observations", "frequencies": "Published frequencies",
                        "latest_observation": "Latest observation",
                    }),
                    use_container_width=True, hide_index=True,
                )
                inventory_view = series_inventory.copy()
                inventory_view["country_name"] = inventory_view["country"].map(country_labels).fillna(inventory_view["country"])
                expected_periods = pd.to_numeric(
                    inventory_view["expected_periods_within_range"], errors="coerce"
                )
                inventory_view["coverage_pct"] = (
                    100 * pd.to_numeric(inventory_view["observations"], errors="coerce")
                    / expected_periods.where(expected_periods.gt(0))
                )
                inventory_columns = [
                    "country_name", "country", "indicator", "frequency", "observations",
                    "expected_periods_within_range", "missing_periods_within_range",
                    "coverage_pct", "first_date", "last_date", "unit", "index_base", "source",
                ]
                inventory_columns = [column for column in inventory_columns if column in inventory_view]
                st.markdown("**All canonical national series**")
                st.dataframe(
                    inventory_view[inventory_columns].rename(columns={
                        "country_name": "Country", "country": "ISO-3", "indicator": "Series code",
                        "frequency": "Frequency", "observations": "Observations",
                        "expected_periods_within_range": "Expected periods",
                        "missing_periods_within_range": "Missing periods", "coverage_pct": "Coverage (%)",
                        "first_date": "First date", "last_date": "Latest date", "unit": "Unit",
                        "index_base": "Index / price base", "source": "Publisher",
                    }),
                    use_container_width=True, hide_index=True,
                    column_config={"Coverage (%)": st.column_config.NumberColumn(format="%.2f%%")},
                )
                st.caption(
                    f"{missing_periods_total:,} missing periods across {incomplete_series_count} series "
                    "within their observed date ranges. Missing periods are disclosed, not imputed."
                )
                gap_details = inventory_view.loc[
                    pd.to_numeric(inventory_view["missing_periods_within_range"], errors="coerce").fillna(0).gt(0)
                ].copy()
                if not gap_details.empty:
                    with st.expander("Explicit missing-period audit", expanded=False):
                        gap_details["missing_period_labels"] = gap_details.get(
                            "missing_period_labels", pd.Series(index=gap_details.index, dtype="object")
                        ).apply(lambda values: ", ".join(values) if isinstance(values, list) else "")
                        st.dataframe(
                            gap_details[[
                                "country", "indicator", "frequency",
                                "missing_periods_within_range", "missing_period_labels",
                                "first_date", "last_date", "source",
                            ]].rename(columns={
                                "country": "ISO-3", "indicator": "Series code",
                                "frequency": "Frequency",
                                "missing_periods_within_range": "Missing count",
                                "missing_period_labels": "Missing periods",
                                "first_date": "First date", "last_date": "Latest date",
                                "source": "Publisher",
                            }),
                            use_container_width=True, hide_index=True,
                        )
                        st.caption(
                            "The audit lists gaps inside each series' observed date range. "
                            "Periods before the first or after the latest observation are not counted. "
                            "No values are interpolated or imputed."
                        )
                from heterosignal.national_observations import assess_series_recency
                recency_view = assess_series_recency(
                    series_inventory,
                    as_of=pd.Timestamp.now(tz="UTC"),
                )
                review_rows = recency_view.loc[
                    recency_view["recency_status"].eq("Review update status")
                    | recency_view["recency_status"].eq("Future-dated")
                ].copy()
                with st.expander("Series recency and update review", expanded=False):
                    recency_counts = recency_view["recency_status"].value_counts()
                    r1, r2, r3 = st.columns(3)
                    r1.metric("Within screening window", int(recency_counts.get("Within screening window", 0)))
                    r2.metric("Review update status", int(recency_counts.get("Review update status", 0)))
                    r3.metric("Not assessed", int(recency_counts.get("Not assessed", 0)))
                    if not review_rows.empty:
                        st.dataframe(
                            review_rows[[
                                "country", "indicator", "frequency", "last_date",
                                "age_days", "review_threshold_days", "source",
                            ]].rename(columns={
                                "country": "ISO-3", "indicator": "Series code",
                                "frequency": "Frequency", "last_date": "Latest observation",
                                "age_days": "Age (days)", "review_threshold_days": "Screening threshold (days)",
                                "source": "Publisher",
                            }).sort_values("Age (days)", ascending=False),
                            use_container_width=True, hide_index=True,
                        )
                    st.caption(
                        "Screening thresholds are monthly: 100 days; quarterly: 200 days; annual: 800 days. "
                        "A flag means the snapshot should be checked against the publisher's release calendar; "
                        "it does not prove that the source is late. Daily and irregular series are not assessed."
                    )
                from heterosignal.national_observations import detect_robust_change_candidates
                change_candidates = detect_robust_change_candidates(official_national)
                with st.expander("Large period-to-period change screening", expanded=False):
                    st.metric("Changes flagged for review", f"{len(change_candidates):,}")
                    if not change_candidates.empty:
                        show_all_change_countries = st.checkbox(
                            "Show all countries",
                            value=True,
                            key="national_change_review_all_countries",
                        )
                        change_view = change_candidates.copy()
                        if not show_all_change_countries:
                            selected_change_country = st.selectbox(
                                "Country for change review",
                                available_countries,
                                key="national_change_review_country",
                            )
                            change_view = change_view.loc[
                                change_view["country"].eq(selected_change_country)
                            ]
                        if change_view.empty:
                            st.caption("No large changes were flagged for this country under the current screening rules.")
                        else:
                            st.dataframe(
                                change_view[[
                                    "country", "indicator", "date", "previous_value",
                                    "value", "absolute_change", "percent_change",
                                    "robust_z", "unit", "source",
                                ]].rename(columns={
                                    "country": "ISO-3", "indicator": "Series code",
                                    "date": "Period", "previous_value": "Previous value",
                                    "value": "Current value", "absolute_change": "Change",
                                    "percent_change": "Change (%)", "robust_z": "Robust z-score",
                                    "unit": "Unit", "source": "Publisher",
                                }),
                                use_container_width=True, hide_index=True,
                            )
                            st.download_button(
                                "Download change-review candidates",
                                data=change_view.to_csv(index=False).encode("utf-8-sig"),
                                file_name="heterosignal_national_change_review.csv",
                                mime="text/csv",
                                key="download_national_change_review",
                            )
                    st.caption(
                        "Screening compares first differences within each country-indicator series using a "
                        "median absolute deviation (MAD) score. Large changes are review candidates, not "
                        "confirmed errors: economic shocks, methodological breaks, rebasing and source revisions "
                        "can all produce legitimate movements. No values are removed or altered."
                    )
                st.download_button(
                    "Download complete national-series inventory",
                    data=inventory_view.to_csv(index=False).encode("utf-8-sig"),
                    file_name="heterosignal_national_series_inventory.csv",
                    mime="text/csv",
                    key="download_national_series_inventory",
                )
        selected_code = st.selectbox(
            "Country", available_countries,
            format_func=lambda code: f"{country_labels.get(code, code)} ({code})",
        )
        country_frame = official_national[official_national["country"] == selected_code].copy()
        indicator_labels = {
            "cpi_all_items_2025_100": "Consumer price index · All items (2025=100)",
            "unemployment_rate_sa": "Unemployment rate · seasonally adjusted",
            "real_gdp_chained_2020_sa_annual_rate": "Japan real GDP · chained 2020 prices, seasonally adjusted",
            "hicp_index_monthly_2025_100": "HICP index · monthly (2025=100)",
            "hicp_index_annual_mean_2025_100": "HICP index · annual mean (2025=100)",
            "hicp_index_monthly_2015_100": "HICP index · monthly (2015=100)",
            "hicp_index_annual_mean_2015_100": "HICP index · annual mean (2015=100)",
            "hicp_inflation_yoy_monthly": "HICP inflation · monthly year-on-year",
            "hicp_inflation_yoy_annual_mean": "HICP inflation · annual mean of monthly rates",
            "hicp_inflation_from_annual_mean_index": "HICP inflation · change in annual mean index",
            "cpi_index_monthly_2025_100": "CPI index · monthly (2025=100)",
            "cpi_index_annual_mean_2025_100": "CPI index · annual mean (2025=100)",
            "cpi_inflation_yoy_monthly": "CPI inflation · monthly year-on-year",
            "cpi_inflation_from_annual_mean_index": "CPI inflation · change in annual mean index",
            "unemployment_rate_monthly_sa": "Unemployment rate · monthly, seasonally adjusted",
            "unemployment_rate_quarterly_sa": "Unemployment rate · quarterly, seasonally adjusted",
            "unemployment_rate_annual_mean_monthly_sa": "Unemployment rate · annual mean of monthly rates",
            "unemployment_rate_annual_mean_quarterly_sa": "Unemployment rate · annual mean of quarterly rates",
            "real_gdp_growth_annual": "Real GDP growth · annual",
            "real_gdp_growth_quarterly": "Real GDP growth · quarterly",
            "real_gdp_level_chain_linked_quarterly_sa_ca": "Real GDP level · quarterly, chain-linked",
            "nominal_gdp_current_prices_quarterly_sa_ca": "Nominal GDP level · quarterly, current prices",
            "real_gdp_quarterly_clv2020": "Real GDP level · quarterly, chain-linked 2020 prices",
            "cpi_all_items_oecd_index": "CPI index · all items (OECD)",
            "cpi_inflation_yoy_oecd": "CPI inflation · year-on-year (OECD)",
            "unemployment_rate_monthly_sa_15plus_oecd": "Unemployment rate · monthly, seasonally adjusted, age 15+",
            "inflation_target": "Inflation target · Bank of Russia",
            "inflation_yoy_monthly": "Inflation · year-on-year",
            "key_rate_month_end": "Key rate · month-end",
            "cpi_u_sa": "CPI-U · seasonally adjusted",
            "nonfarm_employment_sa": "Nonfarm employment · seasonally adjusted",
        }
        available_series = sorted(country_frame["indicator"].unique().tolist())
        selected_indicator = st.selectbox(
            "Official series", available_series,
            format_func=lambda code: indicator_labels.get(code, code.replace("_", " ").title()),
        )
        series = country_frame[country_frame["indicator"] == selected_indicator].sort_values("date")
        latest = series.iloc[-1]
        first = series.iloc[0]
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Observations", f"{len(series):,}")
        m2.metric("First period", format_period_label(first["date"], first["frequency"]))
        m3.metric("Latest period", format_period_label(latest["date"], latest["frequency"]))
        m4.metric("Latest value", f"{float(latest['value']):,.2f}")
        st.caption(
            f"Frequency: {latest['frequency']} · Unit: {latest['unit']} · "
            f"Index / price base: {latest['index_base'] if pd.notna(latest['index_base']) and str(latest['index_base']).strip() else 'Not applicable'}"
        )
        fig = px.line(
            series, x="date", y="value", markers=True,
            title=indicator_labels.get(selected_indicator, selected_indicator),
            hover_data={"unit": True, "source": True, "frequency": True},
        )
        fig.update_layout(
            height=430, xaxis_title="Observation date", yaxis_title=str(latest["unit"]),
            margin=dict(l=10, r=10, t=55, b=10),
        )
        st.plotly_chart(fig, use_container_width=True)
        display_columns = [
            "date", "value", "unit", "frequency", "index_base",
            "aggregation", "source", "source_url",
        ]
        # Some source extracts do not publish every descriptive metadata field.
        # Reindex preserves all observations while representing absent metadata
        # as empty columns instead of raising a KeyError on the whole page.
        display = series.reindex(columns=display_columns).copy()
        display = display.sort_values("date", ascending=False).rename(columns={
            "date": "Period", "value": "Value", "unit": "Unit",
            "frequency": "Frequency", "index_base": "Index / price base",
            "aggregation": "Aggregation / definition",
            "source": "Official source", "source_url": "Source URL",
        })
        st.dataframe(display, use_container_width=True, hide_index=True)
        if "index" in selected_indicator or selected_indicator.endswith("_2025_100") or selected_indicator.endswith("_2015_100"):
            st.warning(
                "This is a price-index level, not an inflation rate. Keep its index base visible "
                "and do not splice it with a different base without explicit rebasing."
            )
        elif selected_indicator == "real_gdp_chained_2020_sa_annual_rate":
            st.warning(
                "This is real GDP in chained 2020 prices, seasonally adjusted and presented at an annual rate. "
                "It is not nominal GDP; quarter-start dates label quarterly observations."
            )
        elif "gdp_level" in selected_indicator:
            st.warning(
                "This is a GDP level. Price basis and seasonal/calendar adjustment are part of its definition; "
                "do not compare it directly with a growth rate or nominal series."
            )
        elif "inflation" in selected_indicator:
            st.info(
                "This is a percentage inflation rate. HICP and CPI are distinct price concepts; "
                "do not treat them as interchangeable."
            )
        elif "unemployment" in selected_indicator:
            st.info(
                "This is a national unemployment-rate series. Its frequency and adjustment method "
                "are shown in the aggregation metadata; population definitions can differ by source."
            )
        else:
            st.info("Interpret the series using its official source and aggregation metadata below.")
        st.caption(
            "This supplementary national-source layer does not replace the six-indicator annual World Bank WDI panel."
        )


    st.divider()
    st.markdown("### U.S. monthly BLS observations")
    if not bls.empty:
        bls_view = bls.copy().sort_values(["indicator", "date"])
        bls_indicators = sorted(bls_view["indicator"].dropna().unique())
        bls_labels = {
            "cpi_u_sa": "CPI-U · seasonally adjusted",
            "unemployment_rate_sa": "Unemployment rate · seasonally adjusted",
            "nonfarm_employment_sa": "Nonfarm payroll employment · seasonally adjusted",
        }
        selected_bls_indicator = st.selectbox(
            "BLS indicator",
            bls_indicators,
            format_func=lambda code: bls_labels.get(code, code.replace("_", " ").title()),
            key="bls_indicator_explorer",
        )
        selected_bls = bls_view[bls_view["indicator"] == selected_bls_indicator].copy()
        b1, b2, b3 = st.columns(3)
        b1.metric("BLS monthly observations", f"{len(bls_view):,}")
        b2.metric("First month", selected_bls["date"].min().strftime("%Y-%m"))
        b3.metric("Latest month", selected_bls["date"].max().strftime("%Y-%m"))
        fig = px.line(
            selected_bls,
            x="date",
            y="value",
            markers=True,
            title=bls_labels.get(selected_bls_indicator, selected_bls_indicator),
            hover_data=["source_series_id", "status", "footnotes"],
        )
        fig.update_layout(
            height=390,
            xaxis_title="Observation month",
            yaxis_title=str(selected_bls["unit"].iloc[0]),
        )
        st.plotly_chart(fig, use_container_width=True)
        bls_columns = [
            column for column in [
                "date", "value", "unit", "status", "footnotes",
                "source", "source_series_id",
            ] if column in selected_bls.columns
        ]
        st.dataframe(
            selected_bls[bls_columns].sort_values("date", ascending=False),
            use_container_width=True,
            hide_index=True,
        )
        preliminary_count = int(
            selected_bls["status"].astype(str).str.lower().eq("preliminary").sum()
        ) if "status" in selected_bls else 0
        st.caption(
            f"Official source: {bls_metadata.get('source', 'U.S. Bureau of Labor Statistics')}. "
            f"Preliminary observations in the selected series: {preliminary_count}. "
            "The chart preserves the published index, rate or employment unit; these measures are not combined."
        )
        st.download_button(
            "Download selected BLS series",
            data=selected_bls.to_csv(index=False).encode("utf-8"),
            file_name=f"us_bls_{selected_bls_indicator}.csv",
            mime="text/csv",
            key="download_selected_bls_series",
        )
    else:
        st.info("The separate U.S. BLS monthly observation file is unavailable.")

    st.divider()
    st.markdown("### Belgium · Statbel monthly CPI and quarterly unemployment")
    st.write(
        "These provider-specific Statbel extracts remain separate from the canonical national table. "
        "CPI index levels are filtered by their published base year; quarterly unemployment retains "
        "its sex and age-group breakdown."
    )

    if not statbel_cpi.empty:
        cpi_view = statbel_cpi.copy()
        cpi_view["base_year"] = pd.to_numeric(cpi_view["base_year"], errors="coerce")
        cpi_base_years = sorted(cpi_view["base_year"].dropna().astype(int).unique().tolist())
        if cpi_base_years:
            default_base_index = cpi_base_years.index(2025) if 2025 in cpi_base_years else len(cpi_base_years) - 1
            selected_cpi_base = st.selectbox(
                "Statbel CPI base year",
                cpi_base_years,
                index=default_base_index,
                key="statbel_cpi_base_year",
            )
            cpi_base_view = cpi_view[cpi_view["base_year"] == selected_cpi_base].copy()
            cpi_measure_labels = {
                "cpi_index": "CPI index",
                "cpi_inflation": "CPI inflation",
                "health_index": "Health index",
                "health_index_moving_average": "Health index · moving average",
                "index_without_energy": "Index excluding energy",
                "index_without_petroleum": "Index excluding petroleum",
            }
            cpi_measure_options = [
                column for column in cpi_measure_labels
                if column in cpi_base_view.columns
                and pd.to_numeric(cpi_base_view[column], errors="coerce").notna().any()
            ]
            if cpi_measure_options:
                selected_cpi_measure = st.selectbox(
                    "Statbel CPI measure",
                    cpi_measure_options,
                    format_func=lambda code: cpi_measure_labels.get(code, code),
                    key="statbel_cpi_measure",
                )
                cpi_base_view[selected_cpi_measure] = pd.to_numeric(
                    cpi_base_view[selected_cpi_measure], errors="coerce"
                )
                selected_cpi = cpi_base_view.dropna(
                    subset=["date", selected_cpi_measure]
                ).sort_values("date").copy()
                cpi_label = cpi_measure_labels.get(selected_cpi_measure, selected_cpi_measure)
                c1, c2, c3 = st.columns(3)
                c1.metric("Statbel CPI observations", f"{len(selected_cpi):,}")
                c2.metric("First month", selected_cpi["date"].min().strftime("%Y-%m"))
                c3.metric("Latest month", selected_cpi["date"].max().strftime("%Y-%m"))
                cpi_figure = px.line(
                    selected_cpi, x="date", y=selected_cpi_measure, markers=True,
                    title=f"Belgium · {cpi_label} · base {selected_cpi_base}",
                )
                cpi_figure.update_layout(
                    height=380, xaxis_title="Month",
                    yaxis_title=("Percent" if "inflation" in selected_cpi_measure else "Index points"),
                )
                st.plotly_chart(cpi_figure, use_container_width=True)
                cpi_columns = [
                    column for column in [
                        "date", "year", "month", "base_year", selected_cpi_measure,
                        "cpi_weight", "health_weight", "source", "source_url",
                    ] if column in selected_cpi.columns
                ]
                st.dataframe(
                    selected_cpi[cpi_columns].sort_values("date", ascending=False),
                    use_container_width=True, hide_index=True,
                )
                st.download_button(
                    "Download selected Statbel CPI series",
                    data=selected_cpi.to_csv(index=False).encode("utf-8"),
                    file_name=f"bel_statbel_{selected_cpi_measure}_base_{selected_cpi_base}.csv",
                    mime="text/csv", key="download_statbel_cpi",
                )
                st.caption(
                    f"Official source: Statbel · {statbel_cpi_metadata.get('first_date', '—')} to "
                    f"{statbel_cpi_metadata.get('last_date', '—')} in the full extract. "
                    "Index values from different base years are not joined or compared."
                )
        else:
            st.warning("Statbel CPI data contain no usable base-year values.")
    else:
        st.info("The Statbel monthly CPI extract is unavailable.")

    if not statbel_unemployment.empty:
        unemployment_view = statbel_unemployment.dropna(subset=["date", "value"]).copy()
        sex_options = ["All"] + sorted(unemployment_view["sex"].dropna().astype(str).unique())
        age_options = ["All"] + sorted(unemployment_view["age_group"].dropna().astype(str).unique())
        u1, u2 = st.columns(2)
        with u1:
            selected_unemployment_sex = st.selectbox(
                "Statbel unemployment sex", sex_options, key="statbel_unemployment_sex"
            )
        with u2:
            selected_unemployment_age = st.selectbox(
                "Statbel unemployment age group", age_options, key="statbel_unemployment_age"
            )
        if selected_unemployment_sex != "All":
            unemployment_view = unemployment_view[
                unemployment_view["sex"].astype(str) == selected_unemployment_sex
            ]
        if selected_unemployment_age != "All":
            unemployment_view = unemployment_view[
                unemployment_view["age_group"].astype(str) == selected_unemployment_age
            ]
        unemployment_view = unemployment_view.sort_values("date")
        if not unemployment_view.empty:
            u1, u2, u3 = st.columns(3)
            u1.metric("Quarterly observations", f"{len(unemployment_view):,}")
            u2.metric("First quarter", str(unemployment_view["period"].min()))
            u3.metric("Last quarter", str(unemployment_view["period"].max()))
            unemployment_figure = px.line(
                unemployment_view, x="date", y="value",
                color="age_group" if selected_unemployment_age == "All" else None,
                line_dash="sex" if selected_unemployment_sex == "All" else None,
                markers=True, title="Belgium · Statbel quarterly unemployment rate",
                hover_data=["period", "sex", "age_group"],
            )
            unemployment_figure.update_layout(
                height=380, xaxis_title="Quarter", yaxis_title="Percent",
            )
            st.plotly_chart(unemployment_figure, use_container_width=True)
            st.dataframe(
                unemployment_view[[
                    "period", "sex", "age_group", "value", "unit", "population", "methodology"
                ]],
                use_container_width=True, hide_index=True,
            )
            st.download_button(
                "Download selected Statbel unemployment series",
                data=unemployment_view.to_csv(index=False).encode("utf-8"),
                file_name="bel_statbel_unemployment_quarterly.csv",
                mime="text/csv", key="download_statbel_unemployment",
            )
        else:
            st.info("No Statbel unemployment observations match the selected breakdown.")
        st.caption(
            f"Official source: Statbel · {statbel_unemployment_metadata.get('first_period', '—')} to "
            f"{statbel_unemployment_metadata.get('last_period', '—')}. "
            "This is a sex/age breakdown cube, not a single all-population unemployment series."
        )
    else:
        st.info("The Statbel quarterly unemployment extract is unavailable.")

    st.divider()
    st.markdown("### Japan · official monthly CPI, monthly unemployment and quarterly real GDP")
    japan_series = official_national[
        official_national["country"].astype(str).eq("JPN")
        & official_national["indicator"].astype(str).isin([
            "cpi_all_items_2025_100",
            "unemployment_rate_sa",
            "real_gdp_chained_2020_sa_annual_rate",
        ])
    ].copy() if not official_national.empty else pd.DataFrame()
    japan_labels = {
        "cpi_all_items_2025_100": "All-items CPI · 2025=100",
        "unemployment_rate_sa": "Unemployment rate · seasonally adjusted",
        "real_gdp_chained_2020_sa_annual_rate": "Real GDP · chained 2020 prices · annual-rate presentation",
    }
    if not japan_series.empty:
        japan_codes = [code for code in japan_labels if code in set(japan_series["indicator"].astype(str))]
        selected_japan_indicator = st.selectbox(
            "Japan official series", japan_codes,
            format_func=lambda code: japan_labels.get(code, code),
            key="japan_official_indicator",
        )
        japan_selected = japan_series[japan_series["indicator"].astype(str) == selected_japan_indicator].copy()
        japan_selected["date"] = pd.to_datetime(japan_selected["date"], errors="coerce")
        japan_selected["value"] = pd.to_numeric(japan_selected["value"], errors="coerce")
        japan_selected = japan_selected.dropna(subset=["date", "value"]).sort_values("date")
        japan_unit = str(japan_selected["unit"].iloc[0])
        japan_frequency = str(japan_selected["frequency"].iloc[0])
        j1, j2, j3 = st.columns(3)
        j1.metric("Observations", f"{len(japan_selected):,}")
        j2.metric(
            "First period",
            format_period_label(japan_selected["date"].min(), japan_frequency),
        )
        j3.metric(
            "Latest period",
            format_period_label(japan_selected["date"].max(), japan_frequency),
        )
        japan_figure = px.line(
            japan_selected, x="date", y="value", markers=True,
            title=f"Japan · {japan_labels.get(selected_japan_indicator, selected_japan_indicator)}",
            hover_data=[column for column in ["source", "frequency", "index_base", "aggregation"] if column in japan_selected.columns],
        )
        japan_figure.update_layout(height=390, xaxis_title="Observation period", yaxis_title=japan_unit)
        st.plotly_chart(japan_figure, use_container_width=True)
        japan_columns = [column for column in ["date", "value", "unit", "frequency", "index_base", "source", "source_url", "aggregation"] if column in japan_selected.columns]
        st.dataframe(japan_selected[japan_columns].sort_values("date", ascending=False), use_container_width=True, hide_index=True)
        st.download_button(
            "Download selected Japan series",
            data=japan_selected.to_csv(index=False).encode("utf-8"),
            file_name=f"japan_{selected_japan_indicator}.csv",
            mime="text/csv", key="download_japan_official_series",
        )
        st.caption(
            f"Official source: {japan_selected['source'].iloc[0]} · {japan_frequency} frequency · {japan_unit}. "
            "CPI is an index, not an inflation rate; real GDP is seasonally adjusted and presented at an annual rate. "
            "These series retain their native frequency and are not resampled into the annual WDI panel."
        )
    else:
        st.info("The validated Japan official series are not available in the canonical national observations file.")

    st.divider()
    st.markdown("### Italy · Istat national-source validation")
    st.write(
        "Italy's current numeric national series in this dashboard are sourced from Eurostat. "
        "The following Istat checks document national-source discovery and validation status; "
        "metadata availability is not treated as numeric observations."
    )
    dataflow_catalogue = istat_dataflow_discovery.get("dataflow_catalogue", {})
    dataflow_count = int(dataflow_catalogue.get("dataflow_count", 0) or 0)
    relevant_dataflows = dataflow_catalogue.get("relevant_dataflows", [])
    codelist_result = istat_codelists.get("result", {})
    codelist_count = int(codelist_result.get("codelist_count", 0) or 0)
    constraint_values = istat_gdp_constraints.get("values_preview", [])
    observation_results = istat_gdp_observation_test.get("results", [])
    successful_observation_tests = sum(
        1 for item in observation_results
        if item.get("status") in {"success", "retrieved", "non_empty"}
        and int(item.get("row_count", 0) or 0) > 0
    )
    rss_feeds = istat_rss_catalogue.get("feeds", [])
    rss_successes = sum(1 for item in rss_feeds if item.get("status") in {"success", "retrieved"})
    i1, i2, i3, i4 = st.columns(4)
    i1.metric("Istat dataflows discovered", f"{dataflow_count:,}")
    i2.metric("Topic-matched dataflows", f"{len(relevant_dataflows):,}")
    i3.metric("Codelists retrieved", f"{codelist_count:,}")
    i4.metric("GDP tests with numeric rows", f"{successful_observation_tests}/{len(observation_results)}")
    st.caption(
        f"Metadata snapshot: {istat_dataflow_discovery.get('generated_at_utc', 'timestamp not recorded')} · "
        f"SDMX catalogue status: {dataflow_catalogue.get('status', 'not recorded')}."
    )
    if istat_gdp_constraints.get("status") == "retrieved":
        st.info(
            f"Istat GDP availability constraints were retrieved successfully "
            f"({len(constraint_values)} previewed dimension values). These describe valid query combinations, "
            "not observed GDP values."
        )
    else:
        st.warning("Istat GDP availability-constraint metadata could not be retrieved.")
    with st.expander("Istat GDP observation test details", expanded=False):
        for result in observation_results:
            st.markdown(
                f"**{result.get('name', 'Unnamed test')}** · "
                f"{result.get('status', 'status unavailable')} · "
                f"HTTP {result.get('http_status', '—')} · "
                f"{int(result.get('row_count', 0) or 0)} numeric rows"
            )
            if result.get("error"):
                st.caption(str(result["error"]))
        st.caption(
            "The stored tests currently do not establish a validated Istat GDP observation series. "
            "No values are added to the canonical national panel from these probes."
        )
    with st.expander("Istat SDMX discovery and codelist coverage", expanded=False):
        st.write(
            f"Dataflow catalogue: {dataflow_count:,} entries; "
            f"{len(relevant_dataflows):,} entries matched broad topic filters. "
            "Topic matches require manual review before series selection."
        )
        st.write(
            f"{codelist_count:,} codelists retrieved. "
            "Codelists describe dimensions and category codes, not measured economic values."
        )
        topic_rows = []
        for item in relevant_dataflows[:30]:
            english_names = [
                name.get("text") for name in item.get("names", [])
                if name.get("language") == "en" and name.get("text")
            ]
            topic_rows.append({
                "Dataflow": item.get("id", ""),
                "Name": english_names[0] if english_names else item.get("id", ""),
                "Matched topics": ", ".join(item.get("matched_topics", [])),
            })
        if topic_rows:
            st.dataframe(pd.DataFrame(topic_rows), use_container_width=True, hide_index=True)
    with st.expander("Istat press-release feed discovery", expanded=False):
        st.write(
            f"Validated feeds: {rss_successes}/{len(rss_feeds)}. "
            "Feed discovery is separate from the project's ingested official-publication dataset."
        )
        for feed in rss_feeds:
            st.markdown(
                f"- **{feed.get('label', 'Unnamed feed')}** · {feed.get('status', 'unknown status')}"
            )
            if feed.get("error"):
                st.caption(str(feed["error"]))
        for error in istat_rss_catalogue.get("catalogue_errors", []):
            st.caption(
                f"Catalogue request failed: {error.get('url', 'URL unavailable')} · "
                f"{error.get('error_type', 'error')}"
            )

    st.divider()
    st.markdown("### Brazil · BCB SGS OData access validation")
    st.write(
        "The BCB SGS OData catalogue is checked separately from Brazil's existing "
        "IBGE SIDRA IPCA index. This probe records access status only; it does not "
        "create or infer macroeconomic observations."
    )
    bcb_catalogue_count = int(bcb_sgs_discovery.get("catalogue_count", 0) or 0)
    bcb_samples = bcb_sgs_discovery.get("samples", [])
    bcb_errors = bcb_sgs_discovery.get("errors", [])
    b1, b2, b3 = st.columns(3)
    b1.metric("BCB series discovered", f"{bcb_catalogue_count:,}")
    b2.metric("Series observation samples", f"{len(bcb_samples):,}")
    b3.metric("Catalogue request errors", f"{len(bcb_errors):,}")
    st.caption(
        f"Probe date: {bcb_sgs_discovery.get('checked_at', 'not recorded')} · "
        f"API: {bcb_sgs_discovery.get('api', 'not recorded')}."
    )
    if bcb_errors:
        st.warning(
            "The GitHub Actions runner received HTTP 403 Forbidden for the five "
            "BCB catalogue searches. This is an access restriction observed from "
            "that runner, not evidence that the API is unavailable to all clients. "
            "No BCB series have been admitted to the canonical national dataset."
        )
    with st.expander("BCB SGS OData request details", expanded=False):
        for error in bcb_errors:
            st.markdown(
                f"**{error.get('search_term', 'Unknown search')}** · "
                f"{error.get('error', 'No error detail recorded')}"
            )
        st.caption(
            "Series discovery and observation retrieval are separate validation gates. "
            "The existing IBGE IPCA index is retained and is not duplicated."
        )

    st.markdown("### Monthly numeric and publication integration")
    if not monthly.empty:
        coverage_counts = monthly_metadata.get("source_coverage_counts", {})
        both_count = int(coverage_counts.get("both", monthly["source_coverage"].eq("both").sum()))
        numeric_only_count = int(coverage_counts.get("left_only", monthly["source_coverage"].eq("left_only").sum()))
        publications_only_count = int(coverage_counts.get("right_only", monthly["source_coverage"].eq("right_only").sum()))
        i1, i2, i3, i4 = st.columns(4)
        i1.metric("Joined country-month rows", f"{len(monthly):,}")
        i2.metric("Geographies", f"{monthly['country'].nunique():,}")
        i3.metric("Both sources present", f"{both_count:,}")
        i4.metric("Unmatched rows", f"{numeric_only_count + publications_only_count:,}")
        st.caption(
            f"Integration snapshot: {monthly_metadata.get('retrieved_at_utc', 'timestamp not recorded')} · "
            f"Numeric source: {monthly_metadata.get('numeric_source_file', 'not recorded')} · "
            f"Publication source: {monthly_metadata.get('text_source_file', 'not recorded')}."
        )
        integration_country = st.selectbox(
            "Integrated geography",
            sorted(monthly["country"].dropna().astype(str).unique()),
            index=sorted(monthly["country"].dropna().astype(str).unique()).index("USA")
            if "USA" in set(monthly["country"].dropna().astype(str)) else 0,
            key="monthly_integration_country",
        )
        integration_view = monthly[monthly["country"].astype(str) == integration_country].copy()
        integration_columns = [
            column for column in [
                "country", "period", "cpi_u_sa", "unemployment_rate_sa",
                "nonfarm_employment_sa", "inflation_pressure", "labour_weakness",
                "economic_slowdown", "document_count", "source_coverage",
            ] if column in integration_view.columns
        ]
        st.dataframe(
            integration_view[integration_columns].sort_values("period"),
            use_container_width=True,
            hide_index=True,
        )
        st.download_button(
            "Download filtered monthly integration",
            data=integration_view.to_csv(index=False).encode("utf-8"),
            file_name=f"heterosignal_monthly_integration_{integration_country}.csv",
            mime="text/csv",
            key="download_monthly_integration",
        )
        st.warning(
            f"Only {both_count} of {len(monthly):,} joined rows contain both numeric BLS observations "
            f"and publication records; {numeric_only_count} are numeric-only and "
            f"{publications_only_count} are publication-only. The full outer join preserves unmatched "
            "rows. This is a data-alignment diagnostic, not evidence that publication phrases predict "
            "the monthly economic indicators."
        )
    else:
        st.info("The separate U.S. monthly integration dataset is unavailable.")

elif page == "National Data Comparison":
    st.subheader("National Data Comparison")
    st.write(
        "Explore national official statistics across countries. The comparison engine only "
        "places series together when indicator code, unit, publication frequency, index base "
        "and source aggregation definition match exactly."
    )

    if official_national.empty:
        st.warning("The canonical national observations dataset is empty.")
    else:
        compare_data = official_national.copy()
        compare_data["date"] = pd.to_datetime(compare_data["date"], errors="coerce")
        compare_data = compare_data.dropna(subset=["date", "value", "country", "indicator"])
        for column in ["frequency", "unit", "index_base", "aggregation"]:
            if column not in compare_data:
                compare_data[column] = ""
            compare_data[column] = compare_data[column].fillna("").astype(str).str.strip()

        compatibility = (
            compare_data.groupby(
                ["indicator", "frequency", "unit", "index_base", "aggregation"],
                dropna=False,
            )
            .agg(countries=("country", "nunique"), observations=("value", "size"))
            .reset_index()
        )
        compatibility = compatibility[compatibility["countries"] >= 2].copy()
        if compatibility.empty:
            st.info(
                "No indicator-definition groups currently have observations from at least "
                "two countries. The catalogue and Country Explorer still expose each country's "
                "national series individually."
            )
        else:
            compatibility = compatibility.reset_index(drop=True)
            selected_choice = st.selectbox(
                "Comparable series definition",
                compatibility.index.tolist(),
                format_func=lambda idx: (
                    f"{compatibility.at[idx, 'indicator']} · "
                    f"{compatibility.at[idx, 'frequency']} · "
                    f"{compatibility.at[idx, 'unit']} · "
                    f"base={compatibility.at[idx, 'index_base'] or 'not stated'} · "
                    f"{compatibility.at[idx, 'countries']} countries · "
                    f"{compatibility.at[idx, 'aggregation']}"
                ),
                key="national_compare_definition",
            )
            definition = compatibility.loc[selected_choice]
            selected_group = compare_data[
                (compare_data["indicator"] == definition["indicator"])
                & (compare_data["frequency"] == definition["frequency"])
                & (compare_data["unit"] == definition["unit"])
                & (compare_data["index_base"] == definition["index_base"])
                & (compare_data["aggregation"] == definition["aggregation"])
            ].copy()

            country_name_map = {
                "AUS": "Australia", "AUT": "Austria", "BEL": "Belgium",
                "BRA": "Brazil", "CAN": "Canada", "CHE": "Switzerland",
                "DEU": "Germany", "ESP": "Spain", "FRA": "France",
                "GBR": "United Kingdom", "IND": "India", "ITA": "Italy",
                "JPN": "Japan", "KOR": "South Korea", "LUX": "Luxembourg",
                "NLD": "Netherlands", "RUS": "Russia", "SGP": "Singapore",
                "SWE": "Sweden", "USA": "United States",
            }
            country_codes = sorted(selected_group["country"].unique())
            selected_countries = st.multiselect(
                "Countries to compare",
                country_codes,
                default=country_codes,
                format_func=lambda code: f"{country_name_map.get(code, code)} ({code})",
                key="national_compare_countries",
            )
            selected_group = selected_group[
                selected_group["country"].isin(selected_countries)
            ].sort_values(["date", "country"])

            selected_group_countries = set(selected_group["country"].dropna().astype(str).unique())
            assessment = None
            if len(selected_group_countries) >= 2:
                for candidate in national_comparability_assessment.get("assessments", []):
                    if (
                        candidate.get("indicator") == str(definition["indicator"])
                        and selected_group_countries.issubset(set(candidate.get("countries", [])))
                    ):
                        assessment = candidate
                        break
            if assessment:
                if assessment.get("status") == "harmonised":
                    st.info(
                        f"Methodological assessment — {assessment.get('label', 'Harmonised source definition')}: "
                        f"{assessment.get('explanation', '')} "
                        f"Interpretation: {assessment.get('interpretation', '')}"
                    )
                else:
                    st.warning(
                        f"Comparability caution — {assessment.get('label', 'National definitions')}: "
                        f"{assessment.get('explanation', '')} "
                        f"Interpretation: {assessment.get('interpretation', '')}"
                    )
            elif len(selected_group_countries) >= 2:
                st.warning(
                    "Methodological comparability has not been independently established for this "
                    "combination. Matching stored labels are a screening rule, not proof that survey "
                    "populations, index baskets, seasonal adjustment or statistical methods are equivalent."
                )

            if selected_group.empty:
                st.info("Select at least one country with observations.")
            else:
                st.caption(
                    f"Frequency: {definition['frequency']} · Unit: {definition['unit']} · "
                    f"Index base: {definition['index_base'] or 'not stated'} · "
                    f"Definition: {definition['aggregation'] or 'not recorded'}"
                )
                fig = px.line(
                    selected_group,
                    x="date",
                    y="value",
                    color="country",
                    markers=False,
                    title=str(definition["indicator"]),
                    hover_data=["source", "unit", "frequency", "index_base", "aggregation"],
                    labels={
                        "date": "Observation date",
                        "value": str(definition["unit"]),
                        "country": "Country",
                    },
                )
                fig.update_layout(height=470, margin=dict(l=10, r=10, t=55, b=10))
                st.plotly_chart(fig, use_container_width=True)

                coverage_table = selected_group.groupby("country", as_index=False).agg(
                    observations=("value", "count"),
                    first_observation=("date", "min"),
                    latest_observation=("date", "max"),
                    latest_value=("value", lambda values: values.iloc[-1]),
                    source=("source", "first"),
                )
                coverage_table["country_name"] = coverage_table["country"].map(
                    country_name_map
                ).fillna(coverage_table["country"])
                st.dataframe(
                    coverage_table[[
                        "country_name", "country", "observations",
                        "first_observation", "latest_observation", "latest_value", "source",
                    ]].rename(columns={
                        "country_name": "Country",
                        "country": "ISO-3",
                        "observations": "Observations",
                        "first_observation": "First observation",
                        "latest_observation": "Latest observation",
                        "latest_value": "Latest value",
                        "source": "Official source",
                    }),
                    use_container_width=True,
                    hide_index=True,
                )
                st.download_button(
                    "Download comparison data",
                    data=selected_group.to_csv(index=False).encode("utf-8"),
                    file_name=f"national_comparison_{definition['indicator']}.csv",
                    mime="text/csv",
                    key="download_national_comparison",
                )
                with st.expander("Inspect the exact compatibility rule"):
                    st.write(
                        "The selected country series share the same stored indicator identifier, "
                        "frequency, unit, index base and aggregation description. Series with a "
                        "different base year, seasonal adjustment or aggregation method are "
                        "excluded rather than silently converted."
                    )
                    st.dataframe(
                        selected_group[[
                            "country", "date", "value", "source", "source_url",
                            "frequency", "unit", "index_base", "aggregation",
                        ]],
                        use_container_width=True,
                        hide_index=True,
                    )

    st.markdown("### National source versus World Bank WDI")
    st.info(
        "The former three-country annual diagnostic is retained in the repository's "
        "reconciliation dataset and Data Catalogue. WDI annual indicators are not merged "
        "into native monthly or quarterly charts because their definitions and frequencies "
        "are not universally equivalent."
    )


elif page == "Data Catalogue & Coverage":
    st.subheader("Data Catalogue & Coverage")
    st.write(
        "A repository-wide inventory of the processed datasets used by HeteroSignal. "
        "The catalogue distinguishes canonical analytical datasets, country-level source extracts, "
        "model outputs, publication records, metadata and graph exports."
    )

    national_series = national_metadata.get("series", [])
    national_series_frame = pd.DataFrame(national_series)
    national_country_count = (
        official_national["country"].nunique() if not official_national.empty else 0
    )
    national_observation_count = len(official_national)
    wdi_country_count = observations["country"].nunique()
    document_count = len(documents)
    processed_files = sorted(
        path for path in DATA.iterdir()
        if path.is_file() and not path.name.startswith(".")
    )
    csv_files = [path.name for path in processed_files if path.suffix.lower() == ".csv"]
    json_files = [path.name for path in processed_files if path.suffix.lower() == ".json"]

    st.markdown("### Repository data snapshot")
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Countries in national layer", f"{national_country_count}/20")
    k2.metric("National observations", f"{national_observation_count:,}")
    k3.metric("Native-frequency series", f"{len(national_series):,}")
    k4.metric("WDI observations", f"{len(observations):,}")
    k5.metric("Official publications", f"{document_count:,}")
    st.caption(
        f"National layer generated: {national_metadata.get('generated_at_utc', 'not recorded')} · "
        f"WDI extract retrieved: {wdi_metadata.get('retrieved_at_utc', 'not recorded')} · "
        f"Publication snapshot: {text_metadata.get('retrieved_at_utc', 'not recorded')}."
    )

    st.markdown("### National-data coverage by country")
    if not national_series_frame.empty:
        national_series_frame["missing_periods_within_range"] = pd.to_numeric(
            national_series_frame["missing_periods_within_range"], errors="coerce"
        ).fillna(0)
        country_coverage = national_series_frame.groupby("country", as_index=False).agg(
            series=("indicator", "nunique"),
            observations=("observations", "sum"),
            incomplete_series=("missing_periods_within_range", lambda values: int(values.gt(0).sum())),
            first_period=("first_date", "min"),
            latest_period=("last_date", "max"),
        )
        country_coverage["country_name"] = country_coverage["country"].map({
            "AUS": "Australia", "AUT": "Austria", "BEL": "Belgium",
            "BRA": "Brazil", "CAN": "Canada", "CHE": "Switzerland",
            "DEU": "Germany", "ESP": "Spain", "FRA": "France",
            "GBR": "United Kingdom", "IND": "India", "ITA": "Italy",
            "JPN": "Japan", "KOR": "South Korea", "LUX": "Luxembourg",
            "NLD": "Netherlands", "RUS": "Russia", "SGP": "Singapore",
            "SWE": "Sweden", "USA": "United States",
        }).fillna(country_coverage["country"])
        st.dataframe(
            country_coverage[[
                "country_name", "country", "series", "observations",
                "incomplete_series", "first_period", "latest_period",
            ]].rename(columns={
                "country_name": "Country", "country": "ISO-3",
                "series": "Series", "observations": "Observations",
                "incomplete_series": "Series with gaps",
                "first_period": "First period", "latest_period": "Latest period",
            }).sort_values("Country"),
            use_container_width=True, hide_index=True,
        )
        st.caption(
            "A series with gaps is not automatically defective: some source histories contain genuine "
            "missing periods. Values are not interpolated. The table reports each series' observed range."
        )
    else:
        st.warning("National-series metadata is unavailable.")

    st.markdown("### World Bank WDI panel coverage")
    if not coverage.empty:
        coverage_display = coverage.copy()
        coverage_display["indicator_name"] = coverage_display["indicator"].map(INDICATORS).fillna(
            coverage_display["indicator"]
        )
        st.dataframe(
            coverage_display[[
                "country", "indicator_name", "expected_years", "observed_years",
                "missing_years", "completeness_pct",
            ]].rename(columns={
                "country": "Country", "indicator_name": "Indicator",
                "expected_years": "Expected years", "observed_years": "Observed years",
                "missing_years": "Missing years", "completeness_pct": "Completeness (%)",
            }),
            use_container_width=True, hide_index=True,
        )
    else:
        st.info("WDI coverage report is not available.")

    st.markdown("### National-source versus WDI reconciliation")
    if not national_reconciliation.empty:
        recon_summary = national_reconciliation.groupby(
            ["country", "concept", "national_indicator"], as_index=False
        ).agg(
            common_years=("year", "nunique"),
            first_year=("year", "min"),
            last_year=("year", "max"),
            mean_absolute_difference=("absolute_difference", "mean"),
            max_absolute_difference=("absolute_difference", "max"),
        )
        st.caption(
            f"{len(national_reconciliation):,} diagnostic comparisons across "
            f"{len(recon_summary):,} country–concept groups. This is a partial reconciliation, "
            "not a complete comparison of all 20 national layers."
        )
        st.dataframe(recon_summary, use_container_width=True, hide_index=True)
        with st.expander("Inspect individual reconciliation observations"):
            selected_recon_country = st.selectbox(
                "Reconciliation country",
                sorted(national_reconciliation["country"].dropna().unique()),
                key="catalogue_recon_country",
            )
            recon_rows = national_reconciliation[
                national_reconciliation["country"] == selected_recon_country
            ].sort_values(["concept", "year"])
            st.dataframe(recon_rows, use_container_width=True, hide_index=True)
    else:
        st.info("No national/WDI reconciliation records are available.")

    st.markdown("### Official-source pilot datasets")
    st.write(
        "These provider-specific extracts are displayed as a separate research layer. "
        "They are not merged into the canonical WDI panel or the consolidated national series table."
    )

    pilot_annual_frames = []
    if not france_national.empty:
        france_pilot = france_national.rename(columns={
            "country_code": "country", "annual_value": "value",
        }).copy()
        pilot_annual_frames.append(france_pilot[
            ["year", "country", "indicator", "value", "unit", "observations", "aggregation"]
        ])
    if not netherlands_national.empty:
        netherlands_pilot = netherlands_national.rename(columns={
            "country_code": "country", "annual_value": "value",
            "source_observations": "observations",
        }).copy()
        pilot_annual_frames.append(netherlands_pilot[
            ["year", "country", "indicator", "value", "unit", "observations", "aggregation"]
        ])
        nl_hicp = netherlands_national[
            (netherlands_national["indicator"] == "hicp")
            & pd.to_numeric(netherlands_national["annual_inflation_pct"], errors="coerce").notna()
        ].copy()
        if not nl_hicp.empty:
            nl_hicp["indicator"] = "hicp_inflation_yoy_annual_mean"
            nl_hicp["annual_value"] = pd.to_numeric(nl_hicp["annual_inflation_pct"], errors="coerce")
            nl_hicp["unit"] = "%"
            nl_hicp["aggregation"] = nl_hicp["inflation_method"]
            pilot_annual_frames.append(nl_hicp.rename(columns={
                "country_code": "country", "annual_value": "value",
                "source_observations": "observations",
            })[["year", "country", "indicator", "value", "unit", "observations", "aggregation"]])
    if not luxembourg_national.empty:
        lux_rows = []
        lux_specs = {
            "hicp_index_mean_2015_100": ("index (2015=100)", "hicp_index_mean_2015_100"),
            "unemployment_rate_mean": ("%", "unemployment_rate_mean"),
            "hicp_inflation_yoy_mean": ("%", "hicp_inflation_yoy_mean"),
            "real_gdp_growth": ("%", "real_gdp_growth"),
        }
        for _, row in luxembourg_national.iterrows():
            for indicator_name, (unit_name, column_name) in lux_specs.items():
                value = pd.to_numeric(pd.Series([row.get(column_name)]), errors="coerce").iloc[0]
                if pd.notna(value):
                    lux_rows.append({
                        "year": row["year"], "country": row.get("country", "LUX"),
                        "indicator": indicator_name, "value": value, "unit": unit_name,
                        "observations": (row.get("hicp_months", 1) if "hicp" in indicator_name else (row.get("unemployment_months", 1) if "unemployment" in indicator_name else 1)),
                        "aggregation": "Provider-specific annual pilot aggregation; see metadata.",
                    })
        if lux_rows:
            pilot_annual_frames.append(pd.DataFrame(lux_rows))

    pilot_annual = pd.concat(pilot_annual_frames, ignore_index=True) if pilot_annual_frames else pd.DataFrame()
    if not pilot_annual.empty:
        pilot_annual["year"] = pd.to_numeric(pilot_annual["year"], errors="coerce")
        pilot_annual["value"] = pd.to_numeric(pilot_annual["value"], errors="coerce")
        pilot_annual = pilot_annual.dropna(subset=["year", "value"])
        pilot_annual["year"] = pilot_annual["year"].astype(int)
        pilot_country_names = {
            "FRA": "France", "NLD": "Netherlands", "LUX": "Luxembourg", "BEL": "Belgium"
        }
        p1, p2, p3, p4 = st.columns(4)
        p1.metric("Annual pilot countries", f"{pilot_annual['country'].nunique()}")
        p2.metric("Annual pilot rows", f"{len(pilot_annual):,}")
        p3.metric("Belgium GDP observations", f"{len(belgium_national):,}")
        p4.metric("Provider extracts", "4")
        pilot_country = st.selectbox(
            "Pilot country",
            sorted(pilot_annual["country"].dropna().unique()),
            format_func=lambda code: f"{pilot_country_names.get(code, code)} ({code})",
            key="official_pilot_country",
        )
        country_pilot = pilot_annual[pilot_annual["country"] == pilot_country].copy()
        pilot_indicators = sorted(country_pilot["indicator"].dropna().unique())
        pilot_indicator = st.selectbox(
            "Annual pilot indicator", pilot_indicators, key="official_pilot_indicator"
        )
        selected_pilot_series = country_pilot[
            country_pilot["indicator"] == pilot_indicator
        ].sort_values("year")
        pilot_unit_values = selected_pilot_series["unit"].dropna()
        pilot_unit = str(pilot_unit_values.iloc[0]) if not pilot_unit_values.empty else "Value"
        pilot_figure = px.line(
            selected_pilot_series, x="year", y="value", markers=True,
            title=f"{pilot_country_names.get(pilot_country, pilot_country)} · {pilot_indicator}",
            hover_data=["observations", "aggregation"],
        )
        pilot_figure.update_layout(
            xaxis_title="Year", yaxis_title=pilot_unit,
            margin=dict(l=10, r=10, t=55, b=10),
        )
        st.plotly_chart(pilot_figure, use_container_width=True)
        st.dataframe(
            selected_pilot_series[[
                "year", "value", "unit", "observations", "aggregation"
            ]].rename(columns={
                "year": "Year", "value": "Value", "unit": "Unit",
                "observations": "Source observations", "aggregation": "Annual aggregation",
            }),
            use_container_width=True, hide_index=True,
        )
        st.download_button(
            "Download selected annual pilot series",
            data=selected_pilot_series.to_csv(index=False).encode("utf-8"),
            file_name=f"{pilot_country.lower()}_{pilot_indicator}_pilot.csv",
            mime="text/csv", key="download_selected_official_pilot",
        )
    else:
        st.warning("Annual official-source pilot extracts are unavailable.")

    if not belgium_national.empty:
        st.markdown("#### Belgium · NBB native-frequency GDP pilot")
        st.caption(
            "Quarterly and annual observations are selectable at their original frequency. "
            "Chain-linked real GDP and nominal GDP at current prices are separate concepts."
        )
        belgium_frequency = st.selectbox(
            "NBB observation frequency",
            sorted(belgium_national["frequency"].dropna().unique()),
            key="nbb_pilot_frequency",
        )
        belgium_frequency_frame = belgium_national[
            belgium_national["frequency"] == belgium_frequency
        ].copy()
        belgium_series = st.selectbox(
            "NBB GDP series",
            sorted(belgium_frequency_frame["indicator"].dropna().unique()),
            key="nbb_pilot_series",
        )
        belgium_selected = belgium_frequency_frame[
            belgium_frequency_frame["indicator"] == belgium_series
        ].sort_values("date").copy()
        belgium_selected["date"] = pd.to_datetime(belgium_selected["date"], errors="coerce")
        belgium_fig = px.line(
            belgium_selected, x="date", y="value", markers=True,
            title=f"Belgium · {belgium_series}",
            hover_data=["period", "unit", "series_key"],
        )
        belgium_fig.update_layout(
            xaxis_title="Observation period", yaxis_title=str(belgium_selected["unit"].iloc[0]),
            margin=dict(l=10, r=10, t=55, b=10),
        )
        st.plotly_chart(belgium_fig, use_container_width=True)
        st.dataframe(
            belgium_selected[[
                "period", "value", "unit", "price_basis", "reference_year",
                "adjustment", "series_key",
            ]],
            use_container_width=True, hide_index=True,
        )
        st.download_button(
            "Download selected NBB series",
            data=belgium_selected.to_csv(index=False).encode("utf-8"),
            file_name=f"bel_nbb_{belgium_series}_{belgium_frequency}.csv",
            mime="text/csv", key="download_nbb_pilot_series",
        )

    with st.expander("Pilot provenance, coverage and methodological limitations"):
        pilot_metadata_items = [
            ("France · INSEE", france_pilot_metadata),
            ("Netherlands · CBS", netherlands_pilot_metadata),
            ("Luxembourg · STATEC", luxembourg_pilot_metadata),
            ("Belgium · NBB", belgium_pilot_metadata),
        ]
        for provider_label, metadata in pilot_metadata_items:
            st.markdown(f"**{provider_label}**")
            if metadata:
                st.caption(
                    f"Status: {metadata.get('status', 'not recorded')} · "
                    f"Coverage target: {metadata.get('coverage_target', 'not recorded')}."
                )
                st.json(metadata.get("limitations", []), expanded=False)
            else:
                st.warning(f"Metadata unavailable for {provider_label}.")
        st.info(
            "These pilots retain provider-specific units, frequencies, index bases and aggregation rules. "
            "They are exploratory source extracts, not yet reconciled into a common cross-country panel."
        )

    st.markdown("### Processed repository files")
    st.write(
        "This inventory is generated from the actual data/processed directory at runtime. "
        "It includes canonical datasets, country extracts, intermediate source files, model outputs, "
        "metadata, integrity records and graph exports."
    )
    asset_rows = []
    for path in processed_files:
        asset_rows.append({
            "File": path.name,
            "Format": path.suffix.lower().lstrip(".").upper() or "Other",
            "Size (KB)": round(path.stat().st_size / 1024, 1),
        })
    asset_frame = pd.DataFrame(asset_rows)
    st.metric("Processed assets discovered", f"{len(asset_frame):,}")
    st.dataframe(
        asset_frame.sort_values(["Format", "File"]),
        use_container_width=True, hide_index=True,
    )

    st.markdown("### Official national-source discovery registry")
    st.write(
        "This registry is stored separately from processed observations. It tracks organizations "
        "and documented access routes; a listed candidate is not automatically an operational data feed."
    )
    if not source_registry.empty:
        registry = source_registry.copy()
        registry["country_code"] = registry["country_code"].fillna("").astype(str)
        registry["status"] = registry["status"].fillna("status_not_recorded").astype(str)
        registry_countries = sorted(registry["country_code"].loc[registry["country_code"] != ""].unique())
        registry_statuses = sorted(registry["status"].unique())
        r1, r2, r3 = st.columns(3)
        distinct_organizations = int(registry["source_id"].nunique())
        metadata_organization_count = source_registry_metadata.get("organization_count")
        r1.metric("Distinct organization IDs", f"{distinct_organizations:,}")
        r2.metric("Countries represented", f"{len(registry_countries):,}")
        r3.metric(
            "Unverified candidates",
            f"{int(registry['status'].eq('candidate_unverified').sum()):,}",
        )
        f1, f2 = st.columns(2)
        with f1:
            registry_country_filter = st.selectbox(
                "Registry country",
                ["All countries"] + registry_countries,
                key="source_registry_country",
            )
        with f2:
            registry_status_filter = st.selectbox(
                "Registry status",
                ["All statuses"] + registry_statuses,
                key="source_registry_status",
            )
        registry_view = registry.copy()
        if registry_country_filter != "All countries":
            registry_view = registry_view[registry_view["country_code"] == registry_country_filter]
        if registry_status_filter != "All statuses":
            registry_view = registry_view[registry_view["status"] == registry_status_filter]
        registry_columns = [
            "country", "country_code", "organization", "organization_type",
            "status", "retrieval_method", "language", "verification_note",
        ]
        registry_columns = [column for column in registry_columns if column in registry_view.columns]
        st.caption(
            f"Showing {len(registry_view):,} of {len(registry):,} registry records, "
            f"representing {distinct_organizations:,} distinct organization IDs. "
            "Registry records, organizations, configured feeds and publications are different counts."
        )
        if metadata_organization_count is not None and int(metadata_organization_count) != distinct_organizations:
            st.warning(
                f"Registry metadata reports {metadata_organization_count} organizations, but the current "
                f"CSV contains {distinct_organizations} distinct organization IDs across {len(registry):,} rows. "
                "The registry count needs reconciliation before it is quoted as a definitive total."
            )
        st.dataframe(
            registry_view[registry_columns],
            use_container_width=True, hide_index=True,
        )
        with st.expander("Registry methodology and regional providers"):
            st.write(source_registry_metadata.get("important_methodology", "Methodology not recorded."))
            st.json(source_registry_metadata.get("regional_sources", []), expanded=False)
    else:
        st.info("The national organization source registry is not available in this repository snapshot.")

    if not documented_endpoints.empty:
        with st.expander("Documented API, RSS and download endpoints"):
            endpoint_columns = [
                "country_code", "organization", "channel_type", "endpoint_or_base_url",
                "format", "access_requirements", "verification_status_and_notes",
            ]
            endpoint_columns = [column for column in endpoint_columns if column in documented_endpoints.columns]
            st.caption(
                f"{len(documented_endpoints):,} documented endpoint records. "
                "Verification notes distinguish tested integrations from documented or untested interfaces."
            )
            st.dataframe(
                documented_endpoints[endpoint_columns],
                use_container_width=True, hide_index=True,
            )

    api_probe_records = api_catalogue.get("sources", [])
    api_probe_frame = pd.DataFrame(api_probe_records)
    if not api_probe_frame.empty:
        with st.expander("Official API catalogue discovery probes"):
            st.caption(
                "These are discovery attempts, not validated datasets. A successful catalogue response "
                "still requires provider-specific indicator mapping and observation-level validation."
            )
            if "status" in api_probe_frame.columns:
                probe_status = api_probe_frame["status"].fillna("not_recorded").value_counts()
                st.dataframe(
                    probe_status.rename_axis("Probe status").reset_index(name="Sources"),
                    use_container_width=True, hide_index=True,
                )
            probe_columns = [
                column for column in [
                    "organization", "country", "source_id", "status",
                    "error_type", "error", "catalogue_url",
                ] if column in api_probe_frame.columns
            ]
            st.dataframe(
                api_probe_frame[probe_columns],
                use_container_width=True, hide_index=True,
            )

    if csv_files:
        st.markdown("#### Inspect a CSV dataset")
        selected_csv = st.selectbox(
            "CSV file", csv_files,
            index=csv_files.index("national_official_observations.csv")
            if "national_official_observations.csv" in csv_files else 0,
            key="catalogue_csv_file",
        )
        selected_frame = read_csv(selected_csv)
        st.caption(
            f"{len(selected_frame):,} rows · {len(selected_frame.columns):,} columns · "
            f"showing up to the first 100 rows."
        )
        st.dataframe(selected_frame.head(100), use_container_width=True, hide_index=True)
        csv_path = DATA / selected_csv
        st.download_button(
            "Download selected CSV",
            data=csv_path.read_bytes(),
            file_name=selected_csv,
            mime="text/csv",
            key="catalogue_csv_download",
        )

    if json_files:
        with st.expander("Inspect a JSON metadata or diagnostic file"):
            selected_json = st.selectbox(
                "JSON file", json_files, key="catalogue_json_file"
            )
            st.json(read_json(selected_json), expanded=False)

    st.markdown("### Data integration rules")
    st.info(
        "The dashboard keeps the annual WDI panel and native-frequency national observations as "
        "separate analytical layers. Monthly, quarterly and annual series are not silently resampled "
        "or combined. CPI and HICP, index levels and inflation rates, and index series with different "
        "base years remain distinct. The country-level files are source extracts; the consolidated "
        "national_official_observations.csv is the canonical national-series table."
    )
    manifest_files = integrity_manifest.get("files", [])
    if isinstance(manifest_files, list):
        st.caption(
            f"Integrity manifest: {len(manifest_files):,} recorded file entries · "
            f"manifest generated at {integrity_manifest.get('generated_at_utc', 'timestamp not recorded')}."
        )


st.divider()
st.caption("HeteroSignal · Research prototype · Data sources and methodological limitations are documented in the GitHub repository.")
