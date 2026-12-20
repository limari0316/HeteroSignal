# Multilingual rule-based text signals

## Supported languages

The language-aware baseline currently supports:

- English (`en`)
- French (`fr`)
- Spanish (`es`)
- Italian (`it`)
- German (`de`)

Each document must carry an explicit language code from source metadata. The
extractor normalises regional tags such as `fr-FR` to `fr`. It does not
perform automatic language detection. Unsupported languages raise an explicit
error rather than silently using the English lexicon.

## Signal categories

Each language has a transparent phrase lexicon for:

- inflation pressure;
- labour-market weakness;
- economic slowdown.

The output includes category scores, matched phrases, and a signal count.
The same aggregation interface is used across languages, but phrase lists
are maintained separately for each language.

## Current RSS usage

The four configured central-bank RSS sources currently provide English
metadata and summaries. The multilingual extractor is therefore a tested
capability for future source expansion; it does not mean that the current
live dataset contains multilingual documents.

## Limitations and evaluation needs

This remains a phrase-matching baseline, not a trained multilingual model.
It does not reliably handle negation, irony, context, morphology, paraphrases,
or domain-specific usage. It has not been evaluated against human annotations
or cross-language benchmark data. Japanese, Korean, Russian, Dutch, Swedish,
Portuguese, Hindi, and other languages in the 20-country comparison are not
yet supported. Additional lexicons must be reviewed by fluent speakers and
evaluated before use in substantive analysis.
