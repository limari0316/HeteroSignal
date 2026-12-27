# Manual review queue: directional text signals

**Snapshot:** 2026-12-27T21:57:21.585742Z  
**Corpus:** 494 documents from 24 configured official feeds  
**Matched documents:** 27 (5.47%)  
**Purpose:** human review of phrase-level matches; this file does not label matches as true or false positives automatically.

## Review protocol

For each document, open the official source link and inspect the surrounding passage for every matched phrase. Record one decision in `reports/text_signal_manual_review.csv`:

- `valid_risk` — phrase describes an adverse macroeconomic development or risk.
- `valid_resilience` — phrase describes an improvement or resilience development.
- `valid_mixed` — both directions are supported in context.
- `false_positive` — phrase is negated, hypothetical, quoted as an example, unrelated to the category, or otherwise misleading.
- `needs_context` — source page or surrounding passage is unavailable/ambiguous.

Do not infer direction from a title alone. Pay particular attention to mixed documents: a release may report different movements across periods, subgroups, or indicators. A matched phrase is screening evidence, not a verified economic event.

## Initial audit observations

The current snapshot includes several cases that deserve careful contextual review:

1. **Mixed labour evidence:** Statistics Canada's Q3 2026 job-vacancy release contains both `vacancies fell` and `vacancies increased`. Inspect the reference periods and measures before deciding whether both are valid.
2. **Mixed labour evidence:** the November 2026 Labour Force Survey contains employment-fell and employment-increased phrases, alongside falling unemployment. Check whether these refer to different populations, periods, or revisions.
3. **Mixed macro evidence:** the Bank of Canada rate announcement includes inflation upside risks and stronger economic activity. This may be a valid mixed macroeconomic assessment rather than a classifier error.
4. **Context-dependent inflation wording:** the Bank of Russia regional price-growth release has a title saying growth decelerated but also a phrase match for food prices rose. Check the regional and monthly context.
5. **Broad institutional statements:** FOMC statements and central-bank interviews recur in the corpus. Repeated document types are not duplicates by themselves; inspect each publication's actual passage.

These are audit priorities, not predetermined false-positive findings. No accuracy or precision score should be reported until the queue has been reviewed.

## Output

The companion CSV contains all 27 matched documents, source links, phrase maps, and blank `review_decision` / `review_notes` columns. Keep the original extracted evidence unchanged; record human judgments separately.
