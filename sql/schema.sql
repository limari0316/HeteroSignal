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


-- Unstructured source documents and auditable text-derived signal outputs.
-- Store source references and hashes, and retain full text only when permitted.

CREATE TABLE IF NOT EXISTS text_documents (
    document_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_id BIGINT NOT NULL REFERENCES data_sources(source_id),
    external_document_key TEXT NOT NULL,
    geography_code TEXT,
    published_at TIMESTAMPTZ NOT NULL,
    language_code TEXT,
    content_uri TEXT,
    content_hash TEXT,
    CONSTRAINT unique_source_document UNIQUE (source_id, external_document_key)
);

CREATE TABLE IF NOT EXISTS text_signal_results (
    text_signal_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    document_id BIGINT NOT NULL REFERENCES text_documents(document_id) ON DELETE CASCADE,
    signal_category TEXT NOT NULL,
    signal_score NUMERIC(12, 4) NOT NULL,
    matched_terms JSONB NOT NULL DEFAULT '[]'::jsonb,
    method_name TEXT NOT NULL,
    method_version TEXT NOT NULL,
    extracted_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT unique_document_signal_method
        UNIQUE (document_id, signal_category, method_name, method_version)
);

CREATE INDEX IF NOT EXISTS idx_text_documents_geography_published
    ON text_documents (geography_code, published_at);

CREATE INDEX IF NOT EXISTS idx_text_signals_category
    ON text_signal_results (signal_category, extracted_at);
