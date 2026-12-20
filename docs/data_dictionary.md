# Initial Data Dictionary

This document describes the first relational model. It is an initial design and may be extended when real data sources are selected.

## `data_sources`

| Field | Meaning |
|---|---|
| `source_id` | Internal unique identifier |
| `source_name` | Name of the dataset publisher or source |
| `source_url` | Original dataset or documentation URL |
| `licence` | Licence or usage terms, when known |
| `retrieved_at` | Timestamp when the source was registered |
| `notes` | Methodological or provenance notes |

## `indicators`

| Field | Meaning |
|---|---|
| `indicator_id` | Internal unique identifier |
| `indicator_code` | Stable code used by the source or project |
| `indicator_name` | Human-readable indicator name |
| `description` | Definition and interpretation |
| `unit` | Measurement unit |
| `frequency` | Observation frequency |

Allowed frequency values: `daily`, `monthly`, `quarterly`, `annual`, and `irregular`.

## `economic_observations`

| Field | Meaning |
|---|---|
| `observation_id` | Internal unique identifier |
| `source_id` | Foreign key to the source |
| `indicator_id` | Foreign key to the indicator |
| `observation_date` | Date the value refers to |
| `geography_code` | Country or region code |
| `value` | Numeric observation |
| `status` | Observation status |
| `loaded_at` | Timestamp when the row entered the database |

Allowed status values: `observed`, `estimated`, `revised`, and `missing`.

## Design decisions

- Source metadata is stored separately so that provenance is not lost when observations are transformed.
- Indicator definitions are separated from observations to avoid repeating units and descriptions in every row.
- Geography is represented by a code; the project will document the code system selected for each dataset.
- The initial uniqueness constraint prevents duplicate observations from the same source for the same indicator, date, and geography.
- Real-world datasets may require additional dimensions, such as seasonal adjustment, currency, price basis, or revision vintage. These will be added only when required by selected sources.
