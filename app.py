"""Streamlit interface for exploring the synthetic HeteroSignal prototype."""

from pathlib import Path

import pandas as pd
import streamlit as st

from heterosignal.feature_integration import build_integrated_features


ROOT = Path(__file__).resolve().parent


@st.cache_data
def load_demo_features() -> pd.DataFrame:
    observations = pd.read_csv(ROOT / "data/sample/economic_indicators.csv")
    documents = pd.read_csv(ROOT / "data/sample/economic_news_aligned_sample.csv")
    return build_integrated_features(observations, documents)


st.set_page_config(page_title="HeteroSignal", page_icon="📊", layout="wide")
st.title("HeteroSignal")
st.caption("Heterogeneous economic data integration and experimental early-warning signals")

st.warning(
    "Demonstration mode: all bundled observations and news documents are synthetic. "
    "This dashboard does not display real economic conditions or validated forecasts."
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

st.subheader("Integrated country-month dataset")
st.dataframe(country_data, use_container_width=True, hide_index=True)

st.caption(
    "Signal values are transparent keyword counts aggregated as monthly means. "
    "They are not sentiment probabilities, causal effects, or forecasts."
)
st.markdown(
    "Methodology: [Feature integration](docs/feature_integration.md) · "
    "[Text analytics](docs/text_analytics.md) · "
    "[Implementation status](docs/implementation_status.md)"
)
