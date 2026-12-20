"""Streamlit dashboard for official and synthetic HeteroSignal datasets."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from heterosignal.feature_integration import build_integrated_features


ROOT = Path(__file__).resolve().parent
PROCESSED = ROOT / "data" / "processed"


@st.cache_data
def load_official_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    observations = pd.read_csv(PROCESSED / "international_indicators.csv")
    documents = pd.read_csv(PROCESSED / "official_economic_text_signals.csv")
    coverage = pd.read_csv(PROCESSED / "coverage_report.csv")
    model_metrics = pd.read_csv(PROCESSED / "ml_gdp_growth_metrics.csv")
    bls_observations = pd.read_csv(PROCESSED / "us_monthly_indicators.csv")
    monthly_integrated = pd.read_csv(
        PROCESSED / "us_monthly_integrated_features.csv"
    )
    integrated = build_integrated_features(
        observations, documents, frequency="annual"
    )
    return (
        observations,
        documents,
        coverage,
        model_metrics,
        integrated,
        bls_observations,
        monthly_integrated,
    )


@st.cache_data
def load_indicator_names() -> dict[str, str]:
    config = json.loads(
        (ROOT / "configs" / "international_comparison.json").read_text(encoding="utf-8")
    )
    return {item["code"]: item["name"] for item in config["indicators"]}


@st.cache_data
def load_provenance_graph_metadata() -> dict[str, object]:
    return json.loads(
        (PROCESSED / "heterosignal_provenance_graph.metadata.json").read_text(
            encoding="utf-8"
        )
    )


@st.cache_data
def load_demo_features() -> pd.DataFrame:
    observations = pd.read_csv(ROOT / "data/sample/economic_indicators.csv")
    documents = pd.read_csv(ROOT / "data/sample/economic_news_aligned_sample.csv")
    return build_integrated_features(observations, documents)


st.set_page_config(page_title="HeteroSignal", page_icon="📊", layout="wide")
st.title("HeteroSignal")
st.caption("Heterogeneous economic data integration and experimental early-warning signals")

mode = st.sidebar.radio("Dataset", ["Official data", "Synthetic demonstration"])

if mode == "Official data":
    (
        observations,
        documents,
        coverage,
        model_metrics,
        integrated,
        bls_observations,
        monthly_integrated,
    ) = load_official_data()
    indicator_names = load_indicator_names()

    st.info(
        "Official-data view: annual World Bank WDI observations cover 2000–2023. "
        "Monthly BLS CPI, unemployment, and payroll series cover the recent U.S. period "
        "and overlap with Federal Reserve RSS communications. Other central-bank "
        "geographies remain separate where no matching numeric source is configured."
    )

    geographies = sorted(
        set(observations["country"].dropna().astype(str))
        | set(documents["country"].dropna().astype(str))
    )
    selected_geography = st.selectbox("Geography", geographies)
    selected_indicator = st.selectbox(
        "Economic indicator",
        sorted(observations["indicator"].unique()),
        format_func=lambda code: f"{indicator_names.get(code, code)} ({code})",
    )

    geo_observations = observations.loc[
        (observations["country"] == selected_geography)
        & (observations["indicator"] == selected_indicator)
    ].copy()
    geo_documents = documents.loc[
        documents["country"] == selected_geography
    ].copy()
    geo_coverage = coverage.loc[
        (coverage["country"] == selected_geography)
        & (coverage["indicator"] == selected_indicator)
    ].copy()
    geo_integrated = integrated.loc[
        integrated["country"] == selected_geography
    ].copy()

    monthly_geo = monthly_integrated.loc[
        monthly_integrated["country"] == selected_geography
    ].copy()
    signal_fields = [
        "inflation_pressure",
        "labour_weakness",
        "economic_slowdown",
    ]
    nonzero_signal_documents = (
        geo_documents[signal_fields].fillna(0).abs().sum(axis=1).gt(0).sum()
        if not geo_documents.empty else 0
    )
    first, second, third, fourth, fifth = st.columns(5)
    first.metric("Numeric observations", len(geo_observations))
    second.metric("Official feed items", len(geo_documents))
    third.metric("Non-zero text signals", int(nonzero_signal_documents))
    fourth.metric(
        "Months with both sources",
        int((monthly_geo["source_coverage"] == "both").sum()),
    )
    fifth.metric(
        "WDI completeness",
        f"{geo_coverage['completeness_pct'].mean():.1f}%"
        if not geo_coverage.empty else "N/A",
    )

    st.subheader("World Bank economic time series")
    if geo_observations.empty:
        st.info("No national WDI series is available for this geography selection.")
    else:
        chart_data = geo_observations.sort_values("date").set_index("date")[["value"]]
        st.line_chart(chart_data)
        st.caption(
            f"{indicator_names.get(selected_indicator, selected_indicator)} · "
            f"{geo_observations['unit'].iloc[0]} · "
            "World Development Indicators (WDI)"
        )

    st.subheader("Recent U.S. monthly indicators")
    geo_bls = bls_observations.loc[
        bls_observations["country"] == selected_geography
    ].copy()
    if geo_bls.empty:
        st.info("Monthly BLS series are currently configured for the United States only.")
    else:
        bls_series = st.selectbox(
            "BLS monthly series",
            sorted(geo_bls["indicator"].unique()),
            format_func=lambda code: geo_bls.loc[
                geo_bls["indicator"] == code, "series_name"
            ].iloc[0],
        )
        selected_bls = geo_bls.loc[geo_bls["indicator"] == bls_series].copy()
        st.line_chart(selected_bls.sort_values("date").set_index("date")[["value"]])
        st.caption(
            f"{selected_bls['unit'].iloc[0]} · U.S. Bureau of Labor Statistics"
        )

    st.subheader("Monthly numeric-text integration")
    if monthly_geo.empty:
        st.info("No monthly integrated records are available for this geography.")
    else:
        st.dataframe(
            monthly_geo.sort_values("period"),
            use_container_width=True,
            hide_index=True,
        )

    st.subheader("Official central-bank text signals")
    if geo_documents.empty:
        st.info("No official RSS signal records are currently available for this geography.")
    else:
        signal_columns = [
            "published_at",
            "source",
            "title",
            "inflation_pressure",
            "labour_weakness",
            "economic_slowdown",
            "matched_terms",
            "source_url",
        ]
        st.dataframe(
            geo_documents[signal_columns].sort_values("published_at", ascending=False),
            use_container_width=True,
            hide_index=True,
        )

    st.subheader("Data coverage")
    if geo_coverage.empty:
        st.info("No national coverage report exists for this geography.")
    else:
        st.dataframe(geo_coverage, use_container_width=True, hide_index=True)

    graph_metadata = load_provenance_graph_metadata()
    st.subheader("Heterogeneous provenance graph")
    graph_nodes, graph_edges = st.columns(2)
    graph_nodes.metric("Graph nodes", int(graph_metadata["node_count"]))
    graph_edges.metric("Graph edges", int(graph_metadata["edge_count"]))
    st.caption(
        "GraphML links sources, geographies, numeric observations, official "
        "documents, and non-zero rule-based signal categories. It is a provenance "
        "graph, not a causal or semantic knowledge graph."
    )
    st.json({
        "node_types": graph_metadata["node_type_counts"],
        "edge_types": graph_metadata["edge_type_counts"],
    })

    st.subheader("GDP-growth model benchmark")
    st.dataframe(model_metrics, use_container_width=True, hide_index=True)
    st.caption(
        "The Random Forest has lower MAE/RMSE than the simple baselines on one "
        "chronological holdout, but its R² is negative. This is exploratory, "
        "not validated forecasting performance."
    )

    st.subheader("Integrated country-period view")
    st.dataframe(geo_integrated, use_container_width=True, hide_index=True)

    st.markdown(
        "Methods: [WDI data](docs/world_bank_data.md) · "
        "[RSS ingestion](docs/rss_ingestion.md) · "
        "[Feature integration](docs/feature_integration.md) · "
        "[ML experiment](docs/real_data_ml_experiment.md)"
    )

else:
    st.warning(
        "Synthetic demonstration mode: the bundled observations and news documents "
        "use fictional countries and do not describe real economic conditions."
    )
    features = load_demo_features()
    countries = sorted(features["country"].dropna().unique())
    selected_country = st.selectbox("Country", countries)
    country_data = features.loc[features["country"] == selected_country].copy()

    first, second, third = st.columns(3)
    first.metric("Country-month records", len(country_data))
    second.metric("Text documents", int(country_data["document_count"].fillna(0).sum()))
    third.metric(
        "Periods with both sources",
        int((country_data["source_coverage"] == "both").sum()),
    )

    st.subheader("Quantitative indicators")
    indicator_columns = [
        column
        for column in ("inflation_rate", "unemployment_rate")
        if column in country_data.columns and country_data[column].notna().any()
    ]
    if indicator_columns:
        st.line_chart(country_data.set_index("period")[indicator_columns])
    else:
        st.info("No numeric indicator values are available for this selection.")

    st.subheader("Text-derived economic signals")
    signal_columns = [
        column
        for column in ("inflation_pressure", "labour_weakness", "economic_slowdown")
        if column in country_data.columns
    ]
    if signal_columns:
        st.bar_chart(country_data.set_index("period")[signal_columns])

    st.subheader("Integrated synthetic dataset")
    st.dataframe(country_data, use_container_width=True, hide_index=True)

st.caption(
    "Signal values are transparent keyword matches, not sentiment probabilities, "
    "causal effects, or validated forecasts."
)
