"""Lightweight contract checks for the PostgreSQL schema examples."""

from pathlib import Path


def test_schema_includes_numeric_and_text_provenance_tables() -> None:
    schema = (Path(__file__).resolve().parents[1] / "sql/schema.sql").read_text()

    assert "CREATE TABLE IF NOT EXISTS data_sources" in schema
    assert "CREATE TABLE IF NOT EXISTS economic_observations" in schema
    assert "CREATE TABLE IF NOT EXISTS text_documents" in schema
    assert "CREATE TABLE IF NOT EXISTS text_signal_results" in schema
    assert "unique_source_document" in schema
    assert "matched_terms JSONB" in schema
