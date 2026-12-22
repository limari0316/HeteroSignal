# Official economic RSS ingestion

## Sources

The configuration uses eight feeds from four central-bank institutions:

- European Central Bank press releases: https://www.ecb.europa.eu/rss/press.html
- European Central Bank statistical press releases: https://www.ecb.europa.eu/rss/statpress.html
- Federal Reserve all press releases: https://www.federalreserve.gov/feeds/press_all.xml
- Federal Reserve monetary-policy releases: https://www.federalreserve.gov/feeds/press_monetary.xml
- Reserve Bank of Australia media releases: https://www.rba.gov.au/rss/rss-cb-media-releases.xml
- Reserve Bank of Australia Statement on Monetary Policy: https://www.rba.gov.au/rss/rss-cb-smp.xml
- Reserve Bank of Australia Bulletin: https://www.rba.gov.au/rss/rss-cb-bulletin.xml
- Bank of Canada press releases: https://www.bankofcanada.ca/content_type/press-releases/feed/

The feeds are rolling publication windows, not complete historical archives. Check each publisher's current terms and attribution requirements before redistributing content.

## Pipeline

The RSS connector supports RSS 2.0 and Atom feeds. Each source configuration explicitly supplies its geographic scope, source name, language, and feed URL. The connector does not infer geography from article wording.

The signal extractor applies the transparent rule-based economic lexicon to each feed item's title and summary. The processed output retains document identifiers, publisher, source URL, title, publication timestamp, language, geographic scope, matched phrases, and signal scores. It does not write raw feed text to the processed CSV.

Run manually:

```bash
python -m pip install -e .
python scripts/fetch_rss_signals.py \
  --config configs/official_rss_sources.json \
  --output data/processed/official_economic_text_signals.csv
```

The command also writes a JSON metadata sidecar with retrieval time, source successes/errors, and record counts. A feed that is temporarily unavailable does not prevent other configured feeds from being processed; the failure is recorded in metadata.

## Geographic interpretation

- Federal Reserve entries are tagged USA.
- Reserve Bank of Australia entries are tagged AUS.
- Bank of Canada entries are tagged CAN.
- ECB communications are tagged EMU with `geography_level=region`. EMU is a euro-area region, not a sovereign country. It must not be joined to a national observation as if it were one.

## Latest snapshot and limitations

The latest successful snapshot contains 79 records from all eight configured feeds, with no source errors. Three documents (3.8%) have a non-zero rule-based signal score. The dashboard shows matched and unmatched documents by publisher. A low match rate is not evidence that the remaining releases are economically irrelevant; it reflects the limited scope of RSS titles/summaries and the current lexicon.

Only titles and RSS summaries are analysed; full articles are not fetched. The configured live feeds are English-language sources. The reusable lexicon module contains English, French, Spanish, Italian, and German phrase sets, but those language variants have not been evaluated on a representative multilingual corpus. The method remains rule-based and does not reliably understand context, negation, or paraphrases.

Central-bank communications are not a representative sample of all economic news and may reflect institutional messaging rather than the whole economy. The derived scores are exploratory features, not validated sentiment measures or early-warning signals. Feed items with no matched terms remain in the dataset and graph as provenance records; they are not discarded or interpreted as proof that no macroeconomic risk exists.

## Automated graph refresh

The RSS workflow commits the derived text-signal extract and metadata. A separate provenance-graph workflow runs after either the numeric-data or RSS-data workflow succeeds. It checks out the latest main branch and rebuilds the GraphML export, preventing concurrent data workflows from overwriting the same graph metadata.
