# Human annotation protocol for economic text signals

## Purpose

This protocol defines a future human-reviewed evaluation set for the
rule-based text-signal baseline. The repository currently contains a blank
annotation template, not a labelled research corpus. No accuracy claim should
be made until the template has been completed and reviewed.

## Unit of annotation

One row represents one RSS document identified by its stable `document_id`.
Annotators should review the publisher's original item using the source URL
and title in `data/processed/official_economic_text_signals.csv`. Review the
available title and feed summary, not an inferred interpretation of the
publisher or the economy.

Do not copy full article text into the repository. Follow publisher terms and
record only the document ID, binary labels, annotator identifier, and concise
annotation notes.

## Label definitions

For each category, use:

- `1`: the title or available summary explicitly contains evidence relevant
  to the category.
- `0`: the available title or summary does not contain such evidence.

| Category | Positive evidence examples | Do not label positive merely because |
|---|---|---|
| `inflation_pressure` | Rising or elevated consumer prices, accelerating inflation, or explicit inflationary pressure | A release merely mentions inflation, disinflation, easing prices, interest rates, or monetary policy without evidence of upward price pressure |
| `labour_weakness` | Rising unemployment, job losses, layoffs, or explicitly weakening employment | A release mentions wages, employment growth, or labour-market policy without evidence of weakness |
| `economic_slowdown` | Contraction, recession, slowing growth, falling output, or weakening demand | A release mentions GDP, economic growth, or recovery without evidence of a slowdown |

Labels are independent: a document may be positive for multiple categories,
one category, or none.

## Ambiguous and insufficient items

- Use `0` when the available feed title/summary does not provide explicit
  evidence. Do not infer a positive label from general institutional context.
- If the feed summary is too short, unavailable, or unclear to decide, do not
  guess. Exclude the item from the completed evaluation set or resolve it
  through a documented adjudication process.
- Keep the annotation unit consistent: the current baseline processes feed
  titles and summaries, not the full article body.
- Record a short note for borderline decisions in `annotation_notes`.

## Current annotation queue

`data/annotations/annotation_queue.csv` is pre-populated with all 113 records from the current official RSS snapshot. It includes each document ID, geography, publisher, date, title, source URL, and language. The three category columns are intentionally blank for human labels. Rule-based predictions are deliberately omitted from the queue to reduce annotator bias; they remain in the processed prediction CSV and are joined by `document_id` during evaluation. This queue is a snapshot: regenerate it from the latest processed CSV before starting a new annotation round if the feed data changes.

To prepare the evaluation file, copy the queue to `data/annotations/reviewed_annotations.csv`, fill the three human-label columns with `0` or `1`, and add an annotator identifier. Exclude rows that cannot be judged under the protocol rather than guessing.

## Recommended review process

1. Review the current queue across all configured publishers and publication dates.
2. Have two annotators independently label the same documents.
3. Compare disagreements by category and resolve them through discussion or
   a third reviewer.
4. Save the reviewed and adjudicated rows in
   `data/annotations/reviewed_annotations.csv`.
5. Preserve the source file version, annotation date, annotator identifiers,
   and any exclusions in a separate study log.
6. Run the evaluation command and report the number of labelled documents,
   positive examples, precision, recall, and F1 for each category.

The current evaluation utility reports binary precision, recall, and F1 for
rule scores above a configurable threshold. It does not calculate
inter-annotator agreement. Agreement statistics should be reported separately
before adjudication if two annotators are used.

## Run evaluation

After filling the blind annotation queue with reviewed labels:

```bash
python scripts/evaluate_text_signals.py \
  --annotations data/annotations/reviewed_annotations.csv \
  --predictions data/processed/official_economic_text_signals.csv \
  --output data/processed/text_signal_human_evaluation.csv
```

The evaluator requires unique document IDs, all three binary label columns,
and matching rule-based prediction rows. It fails on missing IDs or invalid
labels rather than silently dropping them.

## Pilot annotation status (23 December 2026)

The first pilot review contains nine human-confirmed rows in
`data/annotations/reviewed_annotations.csv`. All nine received `0` for each
of the three categories because the available titles/summaries did not contain
explicit evidence under the definitions above. One additional item (an ECB
PDF speech entry) was excluded because its queue title/summary was insufficient
to judge under the title/summary-only protocol; the exclusion is recorded in
`data/annotations/excluded_annotations.csv`.

A separate source-diverse supplementary review queue is available at
`data/annotations/supplementary_review_queue.csv`. It contains three statistical
releases from Statistics Finland (inflation), Destatis (employment), and the
Central Statistics Office Ireland (GDP). These are candidates, not yet
human-labelled observations. In particular, the Irish GDP release contains
both a strong quarterly increase and a year-to-date decline, so its slowdown
label requires careful application of the protocol.

The nine-row pilot is too small and contains no positive labels; it is not a
representative evaluation set and cannot support precision, recall, F1, or
claims about model performance. The rule-based NLP baseline therefore remains
unevaluated on a meaningful human-labelled sample.

The rule-based lexicons are intentionally directional and conservative. Generic mentions such as “inflation”, “unemployment”, or “economic growth” are not sufficient by themselves to trigger a risk flag. A match should identify an explicit pressure, deterioration, easing, or recovery phrase. This reduces obvious topic-mention false positives but may lower recall; the resulting coverage rate must be reported rather than optimized in isolation.

The RSS retrieval metadata now records document-level signal coverage, category counts, and coverage by publisher and language. These diagnostics describe rule activation, not precision or recall. Human-labelled evaluation remains necessary before making performance claims.

