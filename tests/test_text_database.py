from __future__ import annotations

import json
import os
from pathlib import Path

import pandas as pd
import pytest

from heterosignal.database import load_text_documents_and_signals


DATABASE_URL = os.getenv("HETEROSIGNAL_TEST_DATABASE_URL")


def _sample_documents() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "document_id": "doc-001",
                "country": "USA",
                "published_at": "2026-12-01T10:00:00Z",
                "source": "Federal Reserve press releases",
                "source_url": "https://example.org/release/1",
                "language": "en",
                "matched_terms": '["price pressures"]',
                "matched_terms_by_category": (
                    "{'inflation_pressure': ['price pressures'], "
                    "'labour_weakness': [], 'economic_slowdown': []}"
                ),
                "inflation_pressure": 1,
                "labour_weakness": 0,
                "economic_slowdown": 0,
            },
            {
                "document_id": "doc-002",
                "country": "EMU",
                "published_at": "2026-12-02T10:00:00Z",
                "source": "ECB press releases",
                "source_url": "https://example.org/release/2",
                "language": "en",
                "matched_terms": "[]",
                "matched_terms_by_category": {
                    "inflation_pressure": [],
                    "labour_weakness": [],
                    "economic_slowdown": ["economic slowdown"],
                },
                "inflation_pressure": 0,
                "labour_weakness": 0,
                "economic_slowdown": 1,
            },
        ]
    )


def test_text_loader_rejects_duplicate_document_ids_before_connecting():
    frame = pd.concat([_sample_documents(), _sample_documents().iloc[[0]]], ignore_index=True)
    with pytest.raises(ValueError, match="unique"):
        load_text_documents_and_signals("unused", frame)


def test_text_loader_rejects_malformed_matched_terms_before_connecting():
    frame = _sample_documents()
    frame.loc[0, "matched_terms"] = '{"not": "a list"}'
    with pytest.raises(ValueError, match="list of strings"):
        load_text_documents_and_signals("unused", frame)


def test_postgres_text_loader_is_idempotent_and_does_not_store_raw_text():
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

    frame = _sample_documents()
    result = load_text_documents_and_signals(DATABASE_URL, frame)
    assert result == {"source_count": 2, "document_count": 2, "signal_count": 6}

    # A second load updates the same document/signal keys rather than duplicating them.
    frame["inflation_pressure"] = frame["inflation_pressure"].astype(float)
    frame.loc[0, "inflation_pressure"] = 0.5
    repeated = load_text_documents_and_signals(DATABASE_URL, frame)
    assert repeated == {"source_count": 2, "document_count": 2, "signal_count": 6}

    engine = create_engine(DATABASE_URL)
    try:
        with engine.connect() as connection:
            docs = connection.execute(text("SELECT COUNT(*) FROM text_documents")).scalar_one()
            signals = connection.execute(
                text("SELECT COUNT(*) FROM text_signal_results")
            ).scalar_one()
            updated_score = connection.execute(
                text(
                    """
                    SELECT signal_score FROM text_signal_results AS s
                    JOIN text_documents AS d ON d.document_id = s.document_id
                    WHERE d.external_document_key = 'doc-001'
                      AND s.signal_category = 'inflation_pressure'
                    """
                )
            ).scalar_one()
            stored_terms = connection.execute(
                text(
                    """
                    SELECT s.matched_terms::text FROM text_signal_results AS s
                    JOIN text_documents AS d ON d.document_id = s.document_id
                    WHERE d.external_document_key = 'doc-001'
                      AND s.signal_category = 'inflation_pressure'
                    """
                )
            ).scalar_one()
            columns = connection.execute(
                text(
                    """
                    SELECT column_name FROM information_schema.columns
                    WHERE table_name = 'text_documents'
                    """
                )
            ).scalars().all()
        assert docs == 2
        assert signals == 6
        assert float(updated_score) == pytest.approx(0.5)
        assert json.loads(stored_terms) == ["price pressures"]
        assert "raw_text" not in columns
    finally:
        engine.dispose()

    # Exercise the loader against the committed, real RSS extract as well.
    real_extract = pd.read_csv(
        Path(__file__).resolve().parents[1]
        / "data"
        / "processed"
        / "official_economic_text_signals.csv"
    )
    real_result = load_text_documents_and_signals(DATABASE_URL, real_extract)
    assert real_result["document_count"] == len(real_extract)
    assert real_result["signal_count"] == len(real_extract) * 3
