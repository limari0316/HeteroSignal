# Text analytics prototype

## Purpose

HeteroSignal uses transparent first-step text features to connect unstructured
economic communications with quantitative indicators. The project includes
both a rule-based English baseline and language-specific phrase lexicons.

## Method

- Text is case-folded, Unicode-normalised, accent-folded, and whitespace is normalised; common hyphen and apostrophe variants are handled.
- Documented phrases are matched as whole phrases against editable lexicons.
- Each positive phrase contributes +1 and each negative phrase contributes -1
  to its category. The extractor also preserves positive and negative phrase
  lists and counts separately, so mixed evidence is not lost when the net
  category score is zero.
- Matched phrases are returned both per category and as a document-level list for auditability.
- Language is supplied explicitly by source metadata; no automatic language
  detection is performed.

Current categories are inflation pressure, labour-market weakness, and
economic slowdown. Supported language codes are English, French, Spanish,
Italian, and German.

## Data

The small text CSV files under `data/sample/` are synthetic demonstration
material. Separately, the RSS pipeline retrieves official central-bank
communications from the ECB, Federal Reserve, Reserve Bank of Australia, and
Bank of Canada, plus topic-specific statistical releases from Istat. It combines all available feed titles, descriptions, summaries, and content fields in memory and
stores source references plus derived signal scores under
`data/processed/official_economic_text_signals.csv`; raw article text is not
committed.

The current 12 configured RSS feeds provide English metadata and text fields. The latest snapshot has 113 unique records, 13 documents with at least one matched phrase, eight with positive risk-direction scores, and six with negative resilience-direction scores; one document contains both directions. The
multilingual lexicons are a tested capability for future source expansion,
not a claim that the current live dataset contains multiple languages.

## Important limitations

This is not a trained NLP model, contextual language model, or validated
sentiment classifier. Phrase matching can miss paraphrases, misunderstand
negation, morphology, irony, quotations, and domain-specific context. The
lexicons have not been evaluated against a human-annotated corpus. Unsupported
languages raise an explicit error rather than silently using the English
lexicon.

The initial monthly BLS/text integration has only one matched month. It
demonstrates source alignment, not predictive or causal value.

## Next research steps

1. Extend attributable text archives and language coverage.
2. Create a manually reviewed, multilingual annotation sample.
3. Measure precision, recall, and F1 for each category and language.
4. Compare the lexicon baseline with suitable trained NLP models.
5. Check whether text signals add out-of-sample predictive value beyond
   quantitative indicators.


## Human-reviewed evaluation

A blank annotation template and explicit labelling protocol are available in
[data/annotations](../data/annotations/annotation_template.csv) and
[the annotation protocol](text_signal_annotation_protocol.md). The evaluator
reports per-category precision, recall, and F1 against binary human labels.
No labelled research corpus is currently committed, so the baseline's
real-world accuracy remains unknown.
