# Text analytics prototype

## Purpose

HeteroSignal needs a transparent first step for connecting unstructured text with quantitative indicators. The current `extract_text_signals` function is a small rule-based baseline.

## Method

- Text is case-folded and whitespace is normalised.
- Documented phrases are matched against a small, editable lexicon.
- Each positive phrase contributes +1 and each negative phrase contributes -1 to its category.
- Matched phrases are returned for auditability.

Current categories are inflation pressure, labour-market weakness, and economic slowdown.

## Important limitations

This is not a trained NLP model, contextual language model, or validated sentiment classifier. Phrase matching can miss paraphrases, misunderstand negation, and fail across languages or domains. For example, a phrase can be mentioned hypothetically or quoted without describing current conditions.

The included text CSV is synthetic demonstration material. It is not a collection of real news articles and must not be used to infer actual economic conditions.

## Next research steps

1. Select openly licensed, attributable text data.
2. Create a manually reviewed annotation sample.
3. Measure precision, recall, and F1 for each category.
4. Compare the lexicon baseline with a suitable trained NLP model.
5. Check whether text signals add out-of-sample predictive value beyond quantitative indicators.
