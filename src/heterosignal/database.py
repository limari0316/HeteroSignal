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
