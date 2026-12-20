"""Optional PostgreSQL persistence for validated economic observations."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd


def load_wdi_observations(
    connection_url: str,
    observations: pd.DataFrame,
    indicator_metadata: list[dict[str, Any]],
    *,
    source_name: str = "World Bank: World Development Indicators (WDI)",
    source_url: str = "https://api.worldbank.org/v2",
    licence_note: str = "Review dataset-specific licence and third-party restrictions before reuse.",
) -> dict[str, int]:
    """Create the PostgreSQL schema and idempotently load WDI observations.

    SQLAlchemy and psycopg are optional dependencies. Existing observations
    with the same source, indicator, date, and geography are updated in place.
    """
    try:
        from sqlalchemy import create_engine, text
    except ImportError as exc:
        raise ImportError(
            "PostgreSQL loading requires the optional dependencies; install heterosignal[db]."
        ) from exc

    required = {"country", "indicator", "date", "value", "unit", "source"}
    missing = required.difference(observations.columns)
    if missing:
        raise ValueError(f"Observations are missing columns: {sorted(missing)}")
    if observations.empty:
        raise ValueError("Observations must contain at least one row")

    frame = observations[list(required)].copy()
    frame["date"] = pd.to_datetime(frame["date"], errors="raise").dt.date
    frame["value"] = pd.to_numeric(frame["value"], errors="raise")
    if frame[["country", "indicator", "date", "value"]].isna().any().any():
        raise ValueError("Country, indicator, date, and value cannot be missing")
    if frame.duplicated(["country", "indicator", "date"]).any():
        raise ValueError("Duplicate country-indicator-date observations found")

    metadata_by_code = {
        str(item["code"]): item
        for item in indicator_metadata
        if item.get("code")
    }
    schema_path = Path(__file__).resolve().parents[2] / "sql" / "schema.sql"
    schema_sql = schema_path.read_text(encoding="utf-8")
    schema_sql = "\n".join(
        line for line in schema_sql.splitlines()
        if not line.lstrip().startswith("--")
    )

    engine = create_engine(connection_url)
    try:
        with engine.begin() as connection:
            for statement in schema_sql.split(";"):
                sql_statement = statement.strip()
                if sql_statement:
                    connection.exec_driver_sql(sql_statement)

            source_id = connection.execute(
                text("SELECT source_id FROM data_sources WHERE source_name = :name LIMIT 1"),
                {"name": source_name},
            ).scalar_one_or_none()
            if source_id is None:
                source_id = connection.execute(
                    text(
                        """
                        INSERT INTO data_sources (source_name, source_url, licence, notes)
                        VALUES (:name, :url, :licence, :notes)
                        RETURNING source_id
                        """
                    ),
                    {
                        "name": source_name,
                        "url": source_url,
                        "licence": licence_note,
                        "notes": "World Development Indicators API source_id=2.",
                    },
                ).scalar_one()

            indicator_ids: dict[str, int] = {}
            for code in sorted(frame["indicator"].unique()):
                meta = metadata_by_code.get(code, {})
                unit_values = frame.loc[frame["indicator"] == code, "unit"].dropna().unique()
                unit = str(meta.get("unit") or (unit_values[0] if len(unit_values) else "unspecified"))
                name = str(meta.get("name") or code)
                description = str(meta.get("role") or "")
                indicator_id = connection.execute(
                    text(
                        """
                        INSERT INTO indicators (
                            indicator_code, indicator_name, description, unit, frequency
                        )
                        VALUES (:code, :name, :description, :unit, 'annual')
                        ON CONFLICT (indicator_code) DO UPDATE SET
                            indicator_name = EXCLUDED.indicator_name,
                            description = EXCLUDED.description,
                            unit = EXCLUDED.unit,
                            frequency = EXCLUDED.frequency
                        RETURNING indicator_id
                        """
                    ),
                    {
                        "code": code,
                        "name": name,
                        "description": description,
                        "unit": unit,
                    },
                ).scalar_one()
                indicator_ids[code] = int(indicator_id)

            insert_statement = text(
                """
                INSERT INTO economic_observations (
                    source_id, indicator_id, observation_date, geography_code, value, status
                )
                VALUES (
                    :source_id, :indicator_id, :observation_date, :geography_code, :value, 'observed'
                )
                ON CONFLICT (
                    source_id, indicator_id, observation_date, geography_code
                ) DO UPDATE SET
                    value = EXCLUDED.value,
                    status = 'observed',
                    loaded_at = CURRENT_TIMESTAMP
                """
            )
            records = [
                {
                    "source_id": int(source_id),
                    "indicator_id": indicator_ids[str(row.indicator)],
                    "observation_date": row.date,
                    "geography_code": str(row.country),
                    "value": float(row.value),
                }
                for row in frame.itertuples(index=False)
            ]
            connection.execute(insert_statement, records)
    finally:
        engine.dispose()

    return {
        "source_count": 1,
        "indicator_count": len(indicator_ids),
        "observation_count": len(frame),
    }


"""Optional PostgreSQL persistence for provenance-aware text documents and signals."""

import ast
import json
from typing import Any

import pandas as pd


def load_text_documents_and_signals(
    connection_url: str,
    documents: pd.DataFrame,
    *,
    method_name: str = "multilingual_rule_lexicon",
    method_version: str = "1.0",
    licence_note: str = (
        "Metadata and derived signals only; review publisher terms before reuse."
    ),
) -> dict[str, int]:
    """Idempotently persist document metadata and derived signals.

    Full document text is never stored. The document URL, publisher, timestamp,
    geography key, and language are retained for provenance. A content hash is
    left null unless a true content digest is supplied by a future source adapter.
    """
    try:
        from sqlalchemy import create_engine, text
    except ImportError as exc:
        raise ImportError(
            "PostgreSQL persistence requires optional dependencies; install heterosignal[db]."
        ) from exc

    required = {
        "document_id", "country", "published_at", "source", "source_url",
        "language", "matched_terms", "inflation_pressure", "labour_weakness",
        "economic_slowdown",
    }
    missing = required.difference(documents.columns)
    if missing:
        raise ValueError(f"Text documents are missing columns: {sorted(missing)}")
    if documents.empty:
        raise ValueError("Text documents must contain at least one row")

    selected_columns = list(required)
    if "matched_terms_by_category" in documents.columns:
        selected_columns.append("matched_terms_by_category")
    frame = documents[selected_columns].copy()
    if frame["document_id"].isna().any() or frame["document_id"].duplicated().any():
        raise ValueError("Document IDs must be present and unique")
    if frame[["source", "published_at"]].isna().any().any():
        raise ValueError("Source and publication timestamp cannot be missing")
    frame["published_at"] = pd.to_datetime(
        frame["published_at"], utc=True, errors="raise"
    )
    signal_columns = [
        "inflation_pressure", "labour_weakness", "economic_slowdown"
    ]
    for column in signal_columns:
        frame[column] = pd.to_numeric(frame[column], errors="raise")
        if frame[column].isna().any():
            raise ValueError(f"Signal column {column} contains missing values")

    def parse_terms(value: Any) -> list[str]:
        if isinstance(value, list):
            terms = value
        elif pd.isna(value):
            terms = []
        else:
            try:
                terms = json.loads(str(value))
            except json.JSONDecodeError:
                terms = ast.literal_eval(str(value))
        if not isinstance(terms, list) or not all(isinstance(item, str) for item in terms):
            raise ValueError("matched_terms must contain a list of strings")
        return terms

    frame["matched_terms"] = frame["matched_terms"].map(parse_terms)

    def parse_category_terms(value: Any) -> dict[str, list[str]]:
        if isinstance(value, dict):
            mapping = value
        elif pd.isna(value):
            mapping = {}
        else:
            try:
                mapping = json.loads(str(value))
            except json.JSONDecodeError:
                mapping = ast.literal_eval(str(value))
        if not isinstance(mapping, dict):
            raise ValueError("matched_terms_by_category must be a mapping")
        parsed: dict[str, list[str]] = {}
        for category, terms in mapping.items():
            if not isinstance(category, str) or not isinstance(terms, list):
                raise ValueError("Category phrase evidence must map names to lists")
            if not all(isinstance(item, str) for item in terms):
                raise ValueError("Category phrase evidence must contain strings")
            parsed[category] = terms
        return parsed

    if "matched_terms_by_category" in frame.columns:
        frame["matched_terms_by_category"] = frame["matched_terms_by_category"].map(
            parse_category_terms
        )
    else:
        # Older extracts retain document-level terms only; do not misattribute
        # those phrases to every individual signal category.
        frame["matched_terms_by_category"] = [{} for _ in range(len(frame))]

    engine = create_engine(connection_url)
    source_ids: dict[str, int] = {}
    document_count = 0
    signal_count = 0
    schema_path = Path(__file__).resolve().parents[2] / "sql" / "schema.sql"
    schema_sql = schema_path.read_text(encoding="utf-8")
    schema_sql = "\n".join(
        line for line in schema_sql.splitlines()
        if not line.lstrip().startswith("--")
    )

    try:
        with engine.begin() as connection:
            for statement in schema_sql.split(";"):
                sql_statement = statement.strip()
                if sql_statement:
                    connection.exec_driver_sql(sql_statement)

            for publisher in sorted(frame["source"].astype(str).unique()):
                source_id = connection.execute(
                    text("SELECT source_id FROM data_sources WHERE source_name = :name LIMIT 1"),
                    {"name": publisher},
                ).scalar_one_or_none()
                if source_id is None:
                    source_id = connection.execute(
                        text(
                            """
                            INSERT INTO data_sources (source_name, licence, notes)
                            VALUES (:name, :licence, :notes)
                            RETURNING source_id
                            """
                        ),
                        {
                            "name": publisher,
                            "licence": licence_note,
                            "notes": "Publisher metadata; document URLs are stored per record.",
                        },
                    ).scalar_one()
                source_ids[publisher] = int(source_id)

            document_upsert = text(
                """
                INSERT INTO text_documents (
                    source_id, external_document_key, geography_code,
                    published_at, language_code, content_uri, content_hash
                )
                VALUES (
                    :source_id, :external_key, :geography, :published_at,
                    :language, :content_uri, :content_hash
                )
                ON CONFLICT (source_id, external_document_key) DO UPDATE SET
                    geography_code = EXCLUDED.geography_code,
                    published_at = EXCLUDED.published_at,
                    language_code = EXCLUDED.language_code,
                    content_uri = EXCLUDED.content_uri,
                    content_hash = EXCLUDED.content_hash
                RETURNING document_id
                """
            )
            signal_upsert = text(
                """
                INSERT INTO text_signal_results (
                    document_id, signal_category, signal_score, matched_terms,
                    method_name, method_version
                )
                VALUES (
                    :document_id, :category, :score, CAST(:matched_terms AS jsonb),
                    :method_name, :method_version
                )
                ON CONFLICT (
                    document_id, signal_category, method_name, method_version
                ) DO UPDATE SET
                    signal_score = EXCLUDED.signal_score,
                    matched_terms = EXCLUDED.matched_terms,
                    extracted_at = CURRENT_TIMESTAMP
                """
            )

            for row in frame.itertuples(index=False):
                publisher = str(row.source)
                document_pk = connection.execute(
                    document_upsert,
                    {
                        "source_id": source_ids[publisher],
                        "external_key": str(row.document_id),
                        "geography": None if pd.isna(row.country) else str(row.country),
                        "published_at": row.published_at.to_pydatetime(),
                        "language": None if pd.isna(row.language) else str(row.language),
                        "content_uri": None if pd.isna(row.source_url) else str(row.source_url),
                        "content_hash": None,
                    },
                ).scalar_one()
                document_count += 1
                for category in signal_columns:
                    terms = row.matched_terms_by_category.get(category, [])
                    connection.execute(
                        signal_upsert,
                        {
                            "document_id": int(document_pk),
                            "category": category,
                            "score": float(getattr(row, category)),
                            "matched_terms": json.dumps(terms, ensure_ascii=False),
                            "method_name": method_name,
                            "method_version": method_version,
                        },
                    )
                    signal_count += 1
    finally:
        engine.dispose()

    return {
        "source_count": len(source_ids),
        "document_count": document_count,
        "signal_count": signal_count,
    }
