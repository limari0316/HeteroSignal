-- HeteroSignal relational data model
-- PostgreSQL-compatible initial schema.
-- Store source provenance separately from the observations it provides.

CREATE TABLE IF NOT EXISTS data_sources (
    source_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_name TEXT NOT NULL,
    source_url TEXT,
    licence TEXT,
    retrieved_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS indicators (
    indicator_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    indicator_code TEXT NOT NULL UNIQUE,
    indicator_name TEXT NOT NULL,
    description TEXT,
    unit TEXT NOT NULL,
    frequency TEXT NOT NULL,
    CONSTRAINT valid_frequency
        CHECK (frequency IN ('daily', 'monthly', 'quarterly', 'annual', 'irregular'))
);

CREATE TABLE IF NOT EXISTS economic_observations (
    observation_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_id BIGINT NOT NULL REFERENCES data_sources(source_id),
    indicator_id BIGINT NOT NULL REFERENCES indicators(indicator_id),
    observation_date DATE NOT NULL,
    geography_code TEXT NOT NULL,
    value NUMERIC(20, 6) NOT NULL,
    status TEXT NOT NULL DEFAULT 'observed',
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT valid_observation_status
        CHECK (status IN ('observed', 'estimated', 'revised', 'missing')),
    CONSTRAINT unique_source_observation
        UNIQUE (source_id, indicator_id, observation_date, geography_code)
);

CREATE INDEX IF NOT EXISTS idx_observations_indicator_date
    ON economic_observations (indicator_id, observation_date);

CREATE INDEX IF NOT EXISTS idx_observations_geography_date
    ON economic_observations (geography_code, observation_date);
