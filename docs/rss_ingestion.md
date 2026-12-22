# Official economic RSS ingestion

## Sources

The configured feeds in `configs/official_rss_sources.json` are published by
central banks:

- European Central Bank press releases: https://www.ecb.europa.eu/rss/press.html
- Federal Reserve press releases: https://www.federalreserve.gov/feeds/press_all.xml
- Reserve Bank of Australia media releases: https://www.rba.gov.au/rss/rss-cb-media-releases.xml
- Bank of Canada press releases: https://www.bankofcanada.ca/content_type/press-releases/feed/

The publishers describe these feeds as channels for their latest releases and
communications. They are rolling feeds, not complete historical archives.
Check the publishers' current terms and attribution requirements before
redistributing any content.

## Pipeline

`heterosignal.rss_ingestion.fetch_rss_documents` supports RSS 2.0 and Atom
feeds. Each source configuration explicitly supplies its geographic scope,
source name, language, and feed URL. The connector does not infer geography
from article wording.

`build_rss_signal_extract` applies the transparent rule-based economic
lexicon to each feed item's title and summary. The processed output retains
document identifiers, publisher, source URL, title, publication timestamp,
language, geographic scope, matched phrases, and signal scores. It does not
write the raw feed text to the processed CSV.

Run manually:

```bash
python -m pip install -e .
python scripts/fetch_rss_signals.py \
  --config configs/official_rss_sources.json \
  --output data/processed/official_economic_text_signals.csv
```

The command also writes a JSON metadata sidecar with retrieval time, source
successes/errors, and record counts. A feed that is temporarily unavailable
does not prevent other configured feeds from being processed; the failure is
recorded in the metadata.

## Geographic interpretation

- Federal Reserve, Reserve Bank of Australia, and Bank of Canada entries are
  tagged USA, AUS, and CAN respectively.
- ECB communications are tagged EMU with `geography_level=region`. EMU is a
  euro-area region, not a sovereign country. It must not be joined to a
  national observation as if it were one.

## Limitations

- Only titles and RSS summaries are analysed; full articles are not fetched.
- The configured live feeds currently use English-language sources. The
  reusable lexicon module contains English, French, Spanish, Italian, and
  German phrase sets, but those language variants have not been evaluated on
  a representative multilingual corpus. The method remains rule-based and
  does not reliably understand context, negation, or paraphrases.
- Central-bank communications are not a representative sample of all economic
  news and may reflect institutional messaging rather than the whole economy.
- RSS retention and item counts vary by publisher.
- The derived scores are exploratory features, not validated sentiment
  measures or early-warning signals.


## First committed extract diagnostics

The committed retrieval on 20 December 2026 contains 46 feed entries from the
four configured publishers. Only one document has a non-zero rule-based signal
score. This low match rate is not evidence that the remaining documents are
economically unimportant; it indicates that the small phrase lexicon has
limited coverage of the available titles and summaries. The result motivates
manual annotation and lexicon review rather than post-hoc widening of terms
without evaluation.


The scheduled World Bank retrieval workflow also refreshes this feed snapshot before building the integrated graph. The multilingual rule-based matcher includes more specific English expressions commonly used in central-bank communications. Nested generic phrases are suppressed when a longer phrase in the same category matches, reducing double-counting and polarity cancellation.

The NLP dashboard reports document-level coverage by publisher. Feed items with no matched terms remain in the dataset and graph as documents with provenance; they are not discarded or interpreted as proof that no macroeconomic risk exists.
