-- Starter analytical queries for the HeteroSignal schema.
-- Run after creating the tables in schema.sql and loading licensed data.

-- 1. Latest observation for each indicator and geography.
SELECT DISTINCT ON (eo.indicator_id, eo.geography_code)
    i.indicator_code,
    eo.geography_code,
    eo.observation_date,
    eo.value,
    i.unit
FROM economic_observations AS eo
JOIN indicators AS i
    ON i.indicator_id = eo.indicator_id
ORDER BY
    eo.indicator_id,
    eo.geography_code,
    eo.observation_date DESC;

-- 2. Number of observations by source.
SELECT
    ds.source_name,
    COUNT(*) AS observation_count,
    MIN(eo.observation_date) AS first_observation,
    MAX(eo.observation_date) AS last_observation
FROM economic_observations AS eo
JOIN data_sources AS ds
    ON ds.source_id = eo.source_id
GROUP BY ds.source_name
ORDER BY observation_count DESC;

-- 3. Average value by indicator and calendar year.
SELECT
    i.indicator_code,
    eo.geography_code,
    EXTRACT(YEAR FROM eo.observation_date)::INTEGER AS observation_year,
    AVG(eo.value) AS average_value,
    COUNT(*) AS observations_used
FROM economic_observations AS eo
JOIN indicators AS i
    ON i.indicator_id = eo.indicator_id
WHERE eo.status IN ('observed', 'revised')
GROUP BY
    i.indicator_code,
    eo.geography_code,
    EXTRACT(YEAR FROM eo.observation_date)
ORDER BY
    i.indicator_code,
    eo.geography_code,
    observation_year;


-- 4. Monthly text signal averages by geography.
SELECT
    td.geography_code,
    DATE_TRUNC('month', td.published_at)::DATE AS observation_month,
    tsr.signal_category,
    AVG(tsr.signal_score) AS mean_signal_score,
    COUNT(DISTINCT td.document_id) AS documents_used
FROM text_documents AS td
JOIN text_signal_results AS tsr
    ON tsr.document_id = td.document_id
WHERE td.geography_code IS NOT NULL
GROUP BY
    td.geography_code,
    DATE_TRUNC('month', td.published_at),
    tsr.signal_category
ORDER BY
    td.geography_code,
    observation_month,
    tsr.signal_category;

-- 5. Example monthly join between numeric indicators and text signals.
-- This query aligns monthly aggregates by geography and month. It does not
-- impute missing values; unmatched source periods are excluded by the inner join.
WITH numeric_monthly AS (
    SELECT
        eo.geography_code,
        DATE_TRUNC('month', eo.observation_date)::DATE AS observation_month,
        i.indicator_code,
        AVG(eo.value) AS mean_indicator_value
    FROM economic_observations AS eo
    JOIN indicators AS i
        ON i.indicator_id = eo.indicator_id
    WHERE eo.status IN ('observed', 'revised')
    GROUP BY
        eo.geography_code,
        DATE_TRUNC('month', eo.observation_date),
        i.indicator_code
),
text_monthly AS (
    SELECT
        td.geography_code,
        DATE_TRUNC('month', td.published_at)::DATE AS observation_month,
        tsr.signal_category,
        AVG(tsr.signal_score) AS mean_signal_score
    FROM text_documents AS td
    JOIN text_signal_results AS tsr
        ON tsr.document_id = td.document_id
    WHERE td.geography_code IS NOT NULL
    GROUP BY
        td.geography_code,
        DATE_TRUNC('month', td.published_at),
        tsr.signal_category
)
SELECT
    n.geography_code,
    n.observation_month,
    n.indicator_code,
    n.mean_indicator_value,
    t.signal_category,
    t.mean_signal_score
FROM numeric_monthly AS n
JOIN text_monthly AS t
    ON t.geography_code = n.geography_code
    AND t.observation_month = n.observation_month
ORDER BY
    n.geography_code,
    n.observation_month,
    n.indicator_code,
    t.signal_category;
