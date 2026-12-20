# Multimodal feature integration

## Purpose

The integration layer combines structured economic observations with signals
extracted from text. The implementation uses an explicit geographic key and an explicitly selected
monthly or annual time bucket; it never guesses a document's country. Choose
`frequency="annual"` when integrating annual World Bank observations. Annual
values are often dated 1 January, but that date does not make them monthly data.

## Input contracts

- Numeric observations: `country`, `indicator`, `date`, `value`.
- Raw text documents: `country`, `published_at`, `document_id`, `text`.
- Alternatively, precomputed signal records may provide `country`, `published_at`, `document_id`, and all three score columns (`inflation_pressure`, `labour_weakness`, `economic_slowdown`). This mode supports derived RSS extracts without requiring raw article text to be stored.

Both sources are reduced to a matching country-period grain before joining.
Numeric observations are averaged within country, period, and indicator. Text
category scores are averaged within country and period, and `document_count`
indicates how many documents contributed. Monthly is the default; annual mode
aggregates all documents in a calendar year alongside annual observations.

## Join semantics

The join is a full outer join on `country` and `period`. The
`source_coverage` column distinguishes rows found in both sources from
numeric-only and text-only periods. Missing values are preserved as missing;
they are not silently imputed or interpreted as zero.

## Demonstration data

`economic_news_aligned_sample.csv` is synthetic demonstration data using
fictional countries. It is designed to illustrate matching keys and temporal
aggregation only. It is not real economic news and cannot support substantive
economic conclusions.

## Limitations and safeguards

- Country tagging is supplied in the input; entity resolution is not implemented.
- Monthly aggregation discards within-month timing.
- The keyword NLP baseline is not contextual and has not been validated.
- A downstream predictive model must use only features available at its
  prediction timestamp. The integration function does not itself guarantee
  absence of target leakage.
