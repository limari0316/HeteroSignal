# Official economic RSS ingestion

## Sources

The configuration combines eight existing central-bank feeds with four topic-specific statistical feeds from Istat (12 feeds in total). The added feeds are designed to increase the share of releases about labour markets, prices, GDP, and the economic outlook:

- European Central Bank press releases: https://www.ecb.europa.eu/rss/press.html
- European Central Bank statistical press releases: https://www.ecb.europa.eu/rss/statpress.html
- Federal Reserve all press releases: https://www.federalreserve.gov/feeds/press_all.xml
- Federal Reserve monetary-policy releases: https://www.federalreserve.gov/feeds/press_monetary.xml
- Reserve Bank of Australia media releases: https://www.rba.gov.au/rss/rss-cb-media-releases.xml
- Reserve Bank of Australia Statement on Monetary Policy: https://www.rba.gov.au/rss/rss-cb-smp.xml
- Reserve Bank of Australia Bulletin: https://www.rba.gov.au/rss/rss-cb-bulletin.xml
- Bank of Canada press releases: https://www.bankofcanada.ca/content_type/press-releases/feed/
- Istat employment and unemployment: https://www.istat.it/en/tag/employment-and-unemployment/?feed=rss2
- Istat preliminary GDP estimate: https://www.istat.it/en/tag/gdp-estimate/?feed=rss2
- Istat economic outlook: https://www.istat.it/en/tag/economic-outlook/?feed=rss2
- Istat consumer prices: https://www.istat.it/en/tag/consumer-prices/?feed=rss2

The feeds are rolling publication windows, not complete historical archives. Check each publisher's current terms and attribution requirements before redistributing content.

## Pipeline

The RSS connector supports RSS 2.0 and Atom feeds. Each source configuration explicitly supplies its geographic scope, source name, language, and feed URL. The connector does not infer geography from article wording.

The signal extractor combines the title with all distinct available RSS/Atom description, summary, and content fields before applying the transparent rule-based economic lexicon. Some feeds expose more text than a short description; the connector now uses those additional fields rather than stopping at the first one. The processed output retains document identifiers, publisher, source URL, title, publication timestamp, language, geographic scope, matched phrases, and signal scores. It does not write raw feed text to the processed CSV.

Run manually:

```bash
python -m pip install -e .
python scripts/fetch_rss_signals.py \
  --config configs/official_rss_sources.json \
  --output data/processed/official_economic_text_signals.csv
```

The command also writes a JSON metadata sidecar with retrieval time, source successes/errors, record counts, and the number of duplicate source URLs removed. Topic feeds can syndicate the same release; exact duplicate URLs are reduced to one record. A feed that is temporarily unavailable does not prevent other configured feeds from being processed; the failure is recorded in metadata.

## Geographic interpretation

- Federal Reserve entries are tagged USA.
- Reserve Bank of Australia entries are tagged AUS.
- Bank of Canada entries are tagged CAN.
- ECB communications are tagged EMU with `geography_level=region`. EMU is a euro-area region, not a sovereign country. It must not be joined to a national observation as if it were one.

## Latest snapshot and limitations

The current configured snapshot contains 113 unique records from all 12 configured feeds, with five duplicate source URLs removed and no source errors. Thirteen documents (11.5%) contain at least one matched phrase. Eight have at least one positive risk-direction score (7.1% of all documents) and six have at least one negative resilience-direction score (5.3%). One document contains both directions and is counted in both groups. The first expanded run exposed a false-positive rule that treated the neutral phrase “consumer prices” as inflation pressure. That phrase and other ambiguous topic-only expressions have been removed; only directional wording is intended to trigger risk or resilience scores. These figures describe rule activations, not measured precision or recall. The dashboard shows matched and unmatched documents by publisher.

Only feed-provided titles and text fields are analysed; full article pages are not fetched. When a feed exposes both a short description and a longer content field, both are processed in memory; raw text is not committed. The currently configured live feeds are English-language sources, including the English-language Istat feed endpoints. The reusable lexicon module contains English, French, Spanish, Italian, and German phrase sets, but those language variants have not been evaluated on a representative multilingual corpus. The method remains rule-based and does not reliably understand context, negation, or paraphrases.

Central-bank communications are not a representative sample of all economic news and may reflect institutional messaging rather than the whole economy. Positive scores indicate phrases associated with deterioration; negative scores indicate easing or resilience language. A document may contain both directions. The derived scores are exploratory features, not validated sentiment measures or early-warning signals. Feed items with no matched terms remain in the dataset and graph as provenance records; they are not discarded or interpreted as proof that no macroeconomic risk exists.

## Automated graph refresh

The RSS workflow commits the derived text-signal extract and metadata. A separate provenance-graph workflow runs after either the numeric-data or RSS-data workflow succeeds. It checks out the latest main branch and rebuilds the GraphML export, preventing concurrent data workflows from overwriting the same graph metadata.
