"""Runtime smoke tests for the Streamlit dashboard."""

from pathlib import Path

from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def test_dashboard_overview_renders_without_exception() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
    assert not app.exception
    assert any("National observations" in metric.label for metric in app.metric)
    assert any("National country-series" in metric.label for metric in app.metric)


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
    assert any(
        select.label == "Comparable series definition"
        for select in app.selectbox
    )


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
