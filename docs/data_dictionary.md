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


## `text_documents`

| Field | Meaning |
|---|---|
| `document_id` | Internal unique document identifier |
| `source_id` | Foreign key to the publisher/source |
| `external_document_key` | Stable identifier assigned by the source |
| `geography_code` | Country or regional key supplied by the source or a documented mapping |
| `published_at` | Publication timestamp |
| `language_code` | Language identifier, when known |
| `content_uri` | Link to the original document, where permitted |
| `content_hash` | Optional digest of retrieved content; the current RSS adapter leaves it null because full article bytes are not fetched |

The schema avoids requiring full text storage. Store source text only when
licensing and retention terms permit it.

## `text_signal_results`

| Field | Meaning |
|---|---|
| `text_signal_id` | Internal unique result identifier |
| `document_id` | Foreign key to the source document |
| `signal_category` | Name of the extracted signal |
| `signal_score` | Numeric score from the selected extraction method |
| `matched_terms` | JSON array of matched phrases for auditability |
| `method_name` | Extraction method identifier |
| `method_version` | Version of the lexicon/model |
| `extracted_at` | Extraction timestamp |

The schema also supports idempotent persistence of derived RSS document metadata and category scores through `load_text_documents_and_signals`. Document URLs, publisher, timestamp, and language are retained; full article text is not stored. Category-specific matched phrases, extraction method, and method version are recorded for auditability.

## Country-period integration table (in-memory)

The Python integration utility creates a country-period table with monthly or annual frequency:
- `country` and `period` as explicit join keys;
- one column per numeric indicator, aggregated as a monthly mean;
- one column per text signal category, aggregated as a mean across documents;
- `document_count` to indicate text coverage;
- `source_coverage` with `both`, `left_only`, or `right_only` values.

Missing values are preserved. No imputation or geographic inference is performed.
