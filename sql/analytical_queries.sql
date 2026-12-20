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
