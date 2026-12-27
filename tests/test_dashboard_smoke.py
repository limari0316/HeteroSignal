"""Runtime smoke tests for the Streamlit dashboard."""

from pathlib import Path
import json
import re

import pandas as pd

from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def test_dashboard_overview_renders_without_exception() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
    assert not app.exception
    assert any("National observations" in metric.label for metric in app.metric)
    assert any("National country-series" in metric.label for metric in app.metric)


def test_dashboard_sections_display_complete_repository_snapshots() -> None:
    data_dir = Path(__file__).resolve().parents[1] / "data" / "processed"
    wdi = pd.read_csv(data_dir / "international_indicators.csv")
    national = pd.read_csv(data_dir / "national_official_observations.csv")
    publications = pd.read_csv(data_dir / "official_economic_text_signals.csv")
    graph = json.loads((data_dir / "heterosignal_provenance_graph.metadata.json").read_text(encoding="utf-8"))
    forecast = pd.read_csv(data_dir / "ml_gdp_growth_metrics.csv")

    # Overview: canonical WDI and national layers must both be represented.
    overview = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
    overview_metrics = {metric.label: metric.value for metric in overview.metric}
    assert overview_metrics["WDI observations"] == f"{len(wdi):,}"
    assert overview_metrics["National observations"] == f"{len(national):,}"

    # Forecasting: the dashboard must expose the saved holdout evaluation size.
    model = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
    model.radio[0].set_value("Forecasting & Model Evaluation").run()
    model_metrics = {metric.label: metric.value for metric in model.metric}
    assert model_metrics["Test observations"] == f"{int(forecast.n_test.max()):,}"

    # News: no subset or stale copy may silently replace the full publication CSV.
    news = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
    news.radio[0].set_value("News & Signals").run()
    news_metrics = {metric.label: metric.value for metric in news.metric}
    country_publications = publications[publications["geography_level"] == "country"]
    regional_publications = publications[publications["geography_level"] == "region"]
    assert news_metrics["Documents collected"] == f"{len(publications):,}"
    assert news_metrics["Countries with publications"] == f"{country_publications.country.nunique()} / 20"
    assert news_metrics["National publication records"] == f"{len(country_publications):,}"
    assert news_metrics["Regional records (EMU etc.)"] == f"{len(regional_publications):,}"

    # Knowledge graph: dashboard headline counts must match its graph metadata.
    graph_page = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
    graph_page.radio[0].set_value("Data & Knowledge Graph").run()
    graph_metrics = {metric.label: metric.value for metric in graph_page.metric[:4]}
    assert graph_metrics["Nodes"] == f"{int(graph['node_count']):,}"
    assert graph_metrics["Relationships"] == f"{int(graph['edge_count']):,}"

    # Official National Data and the catalogue must expose the same canonical row count.
    official = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
    official.radio[0].set_value("Official National Data").run()
    official_metrics = {metric.label: metric.value for metric in official.metric}
    assert official_metrics["National observations"] == f"{len(national):,}"

    catalogue = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
    catalogue.radio[0].set_value("Data Catalogue & Coverage").run()
    catalogue_metrics = {metric.label: metric.value for metric in catalogue.metric}
    assert catalogue_metrics["Official publications"] == f"{len(publications):,}"
    assert catalogue_metrics["WDI observations"] == f"{len(wdi):,}"


def test_official_national_page_description_covers_annual_series() -> None:
    source = APP_PATH.read_text(encoding="utf-8")
    assert "monthly, quarterly or annual frequency" in source


def test_official_national_page_exposes_all_countries_and_south_korea() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
    app.radio[0].set_value("Official National Data").run()

    assert not app.exception
    assert len(app.selectbox[0].options) == 20
    assert any(option.endswith("(KOR)") for option in app.selectbox[0].options)

    app.selectbox[0].set_value("KOR").run()
    assert not app.exception



def test_country_explorer_exposes_native_frequency_series() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=45).run()
    app.radio[0].set_value("Country Explorer").run()

    assert not app.exception
    assert any(
        "national" in select.label.lower()
        and any("cpi" in str(option).lower() for option in select.options)
        for select in app.selectbox
    )


def test_national_comparison_page_renders_compatible_series() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=45).run()
    app.radio[0].set_value("National Data Comparison").run()

    assert not app.exception
    definition_select = next(
        select for select in app.selectbox
        if select.label == "Comparable series definition"
    )
    assert len(definition_select.options) == len(set(definition_select.options))

    source = APP_PATH.read_text(encoding="utf-8")
    assert "compatibility.at[idx, 'aggregation']" in source
    assert "definition = compatibility.loc[selected_choice]" in source
    assert "national_comparability_assessment.json" in source
    assert "Methodological comparability has not been independently established" in source
    assert "Comparability caution" in source
    assert "Methodological assessment" in source

    # The first alphabetic group is the national CPI pair (Belgium/Netherlands).
    definition_select.set_value(0).run()
    assert not app.exception
    assert any("national CPI baskets" in item.value for item in app.warning)


def test_dashboard_data_catalogue_exposes_processed_datasets() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=45).run()
    app.radio[0].set_value("Data Catalogue & Coverage").run()

    assert not app.exception
    assert any(
        "national_official_observations.csv" in select.options
        for select in app.selectbox
    )
    assert any(
        "official_economic_text_signals.csv" in select.options
        for select in app.selectbox
    )


def test_news_signals_page_reports_languages_and_exposes_publication_exports() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=45).run()
    app.radio[0].set_value("News & Signals").run()

    assert not app.exception
    assert any("Languages represented: English, French, German, Spanish, Swedish" in item.value
               for item in app.caption)
    assert any("Download filtered publications" in item.label for item in app.get("download_button"))
    assert any("Download complete publication snapshot" in item.label
               for item in app.get("download_button"))


def test_forecasting_page_exposes_saved_predictions_and_model_design() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
    app.radio[0].set_value("Forecasting & Model Evaluation").run()

    assert not app.exception
    assert any("Inspect model design and data limitations" in item.label for item in app.get("expander"))
    assert any(select.label == "Prediction country" for select in app.selectbox)
    assert any(select.label == "Prediction method" for select in app.selectbox)
    assert any(select.label == "Forecast country" for select in app.selectbox)


def test_knowledge_graph_page_exposes_graphml_and_metadata_downloads() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
    app.radio[0].set_value("Data & Knowledge Graph").run()

    assert not app.exception
    labels = [item.label for item in app.get("download_button")]
    assert "Download international provenance GraphML" in labels
    assert "Download international graph metadata" in labels
    assert "Download U.S. monthly provenance GraphML" in labels
    assert "Download U.S. monthly graph metadata" in labels



def test_national_series_display_tolerates_missing_optional_metadata_columns() -> None:
    source = APP_PATH.read_text(encoding="utf-8")
    assert "series.reindex(columns=display_columns).copy()" in source
    assert '"aggregation", "source", "source_url"' in source

def test_official_national_page_exposes_full_series_inventory_and_coverage() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
    app.radio[0].set_value("Official National Data").run()

    assert not app.exception
    assert any(metric.label == "National countries" and metric.value == "20" for metric in app.metric)
    assert any(metric.label == "National series" and metric.value == "91" for metric in app.metric)
    assert any(metric.label == "National observations" and metric.value == "22,288" for metric in app.metric)
    assert any(item.label == "Full national-series inventory and coverage" for item in app.get("expander"))
    assert any(item.label == "Explicit missing-period audit" for item in app.get("expander"))
    assert any(item.label == "Download complete national-series inventory" for item in app.get("download_button"))


def test_official_national_page_exposes_japan_native_frequency_series() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
    app.radio[0].set_value("Official National Data").run()
    assert not app.exception
    assert any(select.label == "Japan official series" for select in app.selectbox)
    assert "Download selected Japan series" in [item.label for item in app.get("download_button")]


def test_official_national_page_exposes_istat_validation_without_claiming_observations() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
    app.radio[0].set_value("Official National Data").run()

    assert not app.exception
    assert any("Istat national-source validation" in item.value for item in app.markdown)
    assert any(metric.label == "Istat dataflows discovered" for metric in app.metric)
    assert any(metric.label == "GDP tests with numeric rows" for metric in app.metric)
    assert any("not observed GDP values" in item.value for item in app.info)


def test_official_national_page_exposes_statbel_cpi_and_unemployment_explorers() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
    app.radio[0].set_value("Official National Data").run()

    assert not app.exception
    assert any(select.label == "Statbel CPI base year" for select in app.selectbox)
    assert any(select.label == "Statbel CPI measure" for select in app.selectbox)
    assert any(select.label == "Statbel unemployment sex" for select in app.selectbox)
    assert any(select.label == "Statbel unemployment age group" for select in app.selectbox)
    labels = [item.label for item in app.get("download_button")]
    assert "Download selected Statbel CPI series" in labels
    assert "Download selected Statbel unemployment series" in labels


def test_official_national_page_exposes_bls_monthly_and_text_integration() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
    app.radio[0].set_value("Official National Data").run()

    assert not app.exception
    assert any(metric.label == "BLS monthly observations" for metric in app.metric)
    month_metrics = {
        metric.label: metric.value
        for metric in app.metric
        if metric.label in {"First month", "Latest month"}
    }
    assert set(month_metrics) == {"First month", "Latest month"}
    assert all(re.fullmatch(r"\d{4}-\d{2}", value) for value in month_metrics.values())
    assert any(select.label == "BLS indicator" for select in app.selectbox)
    assert any(select.label == "Integrated geography" for select in app.selectbox)
    assert any(metric.label == "Both sources present" for metric in app.metric)
    assert any(
        "Only 5 of 66 joined rows contain both numeric BLS observations" in item.value
        for item in app.warning
    )



def test_data_catalogue_exposes_national_source_discovery_registry() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
    app.radio[0].set_value("Data Catalogue & Coverage").run()

    assert not app.exception
    assert any(select.label == "Registry country" for select in app.selectbox)
    assert any(select.label == "Registry status" for select in app.selectbox)
    assert any(
        item.label == "Documented API, RSS and download endpoints"
        for item in app.get("expander")
    )
    assert any(
        item.label == "Official API catalogue discovery probes"
        for item in app.get("expander")
    )



def test_data_catalogue_exposes_official_source_pilot_explorer() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
    app.radio[0].set_value("Data Catalogue & Coverage").run()

    assert not app.exception
    assert any("Official-source pilot datasets" in item.value for item in app.markdown)
    assert any(select.label == "Pilot country" for select in app.selectbox)
    assert any(select.label == "Annual pilot indicator" for select in app.selectbox)
    assert any(select.label == "NBB observation frequency" for select in app.selectbox)
    assert any(select.label == "NBB GDP series" for select in app.selectbox)
    assert any(item.label == "Download selected annual pilot series" for item in app.get("download_button"))
    assert any(item.label == "Download selected NBB series" for item in app.get("download_button"))



def test_official_national_page_exposes_bcb_odata_access_status() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
    app.radio[0].set_value("Official National Data").run()

    assert not app.exception
    assert any("BCB SGS OData access validation" in item.value for item in app.markdown)
    assert any(metric.label == "BCB series discovered" and metric.value == "0" for metric in app.metric)
    assert any("HTTP 403 Forbidden" in item.value for item in app.warning)


def test_japan_quarterly_gdp_periods_are_displayed_as_quarters() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
    app.radio[0].set_value("Official National Data").run()

    japan_indicator = next(
        select for select in app.selectbox if select.label == "Japan official series"
    )
    japan_indicator.set_value("real_gdp_chained_2020_sa_annual_rate").run()

    assert not app.exception
    assert any(metric.label == "First period" and "Q" in metric.value for metric in app.metric)
    assert any(metric.label == "Latest period" and "Q" in metric.value for metric in app.metric)


def test_official_national_page_exposes_series_recency_review() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
    app.radio[0].set_value("Official National Data").run()

    assert not app.exception
    assert any(item.label == "Series recency and update review" for item in app.get("expander"))


def test_official_national_page_exposes_large_change_review() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
    app.radio[0].set_value("Official National Data").run()

    assert not app.exception
    assert any(item.label == "Large period-to-period change screening"
               for item in app.get("expander"))


def test_official_national_page_discloses_single_snapshot_vintage_limitations() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
    app.radio[0].set_value("Official National Data").run()

    assert not app.exception
    assert any("Historical source vintages and revision deltas are not preserved"
               in item.value for item in app.info)
