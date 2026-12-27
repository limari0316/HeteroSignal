"""Runtime smoke tests for the Streamlit dashboard."""

from pathlib import Path

from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def test_dashboard_overview_renders_without_exception() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
    assert not app.exception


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


def test_national_comparison_discovers_cross_country_series() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=45).run()
    app.radio[0].set_value("National Data Comparison").run()

    assert not app.exception
    assert any(
        "comparable national indicator group" in select.label.lower()
        and len(select.options) > 0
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
