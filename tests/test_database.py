from __future__ import annotations

import os

import pandas as pd
import pytest

from heterosignal.database import load_wdi_observations


DATABASE_URL = os.getenv("HETEROSIGNAL_TEST_DATABASE_URL")


def test_postgres_loader_creates_schema_and_upserts_observations() -> None:
    if not DATABASE_URL:
        pytest.skip("HETEROSIGNAL_TEST_DATABASE_URL is not configured")

    from sqlalchemy import create_engine, text

    engine = create_engine(DATABASE_URL)
    try:
        with engine.begin() as connection:
            connection.exec_driver_sql(
                "DROP TABLE IF EXISTS text_signal_results, text_documents, "
                "economic_observations, indicators, data_sources CASCADE"
            )
    finally:
        engine.dispose()

    observations = pd.DataFrame(
        [
            {
                "country": "USA",
                "indicator": "GDP",
                "date": "2022-01-01",
                "value": 2.1,
                "unit": "%",
                "source": "World Bank: WDI",
            },
            {
                "country": "USA",
                "indicator": "CPI",
                "date": "2022-01-01",
                "value": 8.0,
                "unit": "%",
                "source": "World Bank: WDI",
            },
            {
                "country": "GBR",
                "indicator": "GDP",
                "date": "2022-01-01",
                "value": 4.2,
                "unit": "%",
                "source": "World Bank: WDI",
            },
        ]
    )
    metadata = [
        {"code": "GDP", "name": "GDP growth", "role": "economic growth", "unit": "%"},
        {"code": "CPI", "name": "Inflation", "role": "price stability", "unit": "%"},
    ]

    result = load_wdi_observations(DATABASE_URL, observations, metadata)
    assert result == {
        "source_count": 1,
        "indicator_count": 2,
        "observation_count": 3,
    }

    from sqlalchemy import create_engine

    engine = create_engine(DATABASE_URL)
    try:
        with engine.connect() as connection:
            count = connection.execute(
                text("SELECT COUNT(*) FROM economic_observations")
            ).scalar_one()
            original_value = connection.execute(
                text(
                    """
                    SELECT eo.value
                    FROM economic_observations AS eo
                    JOIN indicators AS i ON i.indicator_id = eo.indicator_id
                    WHERE eo.geography_code = 'USA' AND i.indicator_code = 'GDP'
                    """
                )
            ).scalar_one()
        assert count == 3
        assert float(original_value) == pytest.approx(2.1)
    finally:
        engine.dispose()

    observations.loc[
        (observations["country"] == "USA") & (observations["indicator"] == "GDP"),
        "value",
    ] = 2.5
    load_wdi_observations(DATABASE_URL, observations, metadata)

    engine = create_engine(DATABASE_URL)
    try:
        with engine.connect() as connection:
            count = connection.execute(
                text("SELECT COUNT(*) FROM economic_observations")
            ).scalar_one()
            updated_value = connection.execute(
                text(
                    """
                    SELECT eo.value
                    FROM economic_observations AS eo
                    JOIN indicators AS i ON i.indicator_id = eo.indicator_id
                    WHERE eo.geography_code = 'USA' AND i.indicator_code = 'GDP'
                    """
                )
            ).scalar_one()
        assert count == 3
        assert float(updated_value) == pytest.approx(2.5)
    finally:
        engine.dispose()


def test_postgres_loader_rejects_duplicate_observation_keys() -> None:
    observations = pd.DataFrame(
        [
            {"country": "USA", "indicator": "GDP", "date": "2022-01-01", "value": 2.1, "unit": "%", "source": "WDI"},
            {"country": "USA", "indicator": "GDP", "date": "2022-01-01", "value": 2.2, "unit": "%", "source": "WDI"},
        ]
    )
    with pytest.raises(ValueError, match="Duplicate"):
        load_wdi_observations("unused", observations, [])
