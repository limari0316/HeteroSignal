# Official economic RSS ingestion

## Sources

The active configuration is maintained in `configs/official_rss_sources.json` and currently contains 19 official RSS/Atom feeds across five national geographies plus the euro-area region:

- **Euro area (EMU):** European Central Bank press releases and statistical press releases.
- **United States (USA):** Federal Reserve general press releases and monetary-policy releases.
- **Australia (AUS):** Reserve Bank of Australia media releases, Statement on Monetary Policy, and Bulletin.
- **Italy (ITA):** four Istat topic feeds for employment/unemployment, GDP estimates, economic outlook, and consumer prices. These four endpoints timed out in the latest recorded run and produced no documents.
- **Canada (CAN):** Bank of Canada press releases and four Statistics Canada The Daily Atom feeds covering economic accounts, labour, international trade, and prices.
- **Russia (RUS):** three Bank of Russia English feeds for press releases, news, and events/speeches.

The feed configuration is a live rolling window, not a complete historical archive. A configured endpoint is not considered operational merely because it appears in the configuration; each retrieval run records its outcome. Check publisher terms and attribution requirements before redistribution or research use.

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

The committed retrieval snapshot dated **2026-12-23** contains **284 unique publication records** from **15 of 19 configured feeds**. Four Istat topic feeds timed out. Thirteen duplicate source URLs were removed. All 284 records are tagged English.

The country-level distribution is:

| Geography | Records | Interpretation |
|---|---:|---|
| Canada (CAN) | 123 | National |
| Russia (RUS) | 98 | National; English-language Bank of Russia feeds |
| United States (USA) | 30 | National |
| Australia (AUS) | 4 | National |
| Euro area (EMU) | 29 | Regional; not a country |
| **Total** | **284** | **Four national countries plus one region** |

This means the current snapshot does **not** yet provide national publication coverage across the 20-country macro panel. Italy is configured but its four feeds timed out; the other 15 countries have no national publication records in this snapshot. The News & Signals dashboard now displays country-level coverage separately from regional records so this gap is visible.

Four documents (1.4%) contain at least one risk-direction phrase; none contain resilience-direction matches. These are rule activations, not measured precision/recall, verified events, or predictive labels. The low match count may reflect the narrow lexicon, short feed text, source mix, and English-only collection; it must not be interpreted as evidence that risks are absent.

Only feed-provided titles and text fields are analysed; full article pages are not fetched. When a feed exposes both a short description and a longer content field, both are processed in memory; raw text is not committed. Although reusable lexicons exist for English, French, Spanish, Italian, and German, the live snapshot is English-only and the non-English lexicons have not been evaluated on a representative publication corpus.

Central-bank communications and official statistical releases are not a representative sample of all economic news. The derived scores are exploratory screening features, not validated sentiment measures or early-warning signals. Feed items with no matched terms remain in the dataset and graph as provenance records; they are not discarded or interpreted as proof that no macroeconomic risk exists.

## Automated graph refresh

The RSS workflow commits the derived text-signal extract and metadata. A separate provenance-graph workflow runs after either the numeric-data or RSS-data workflow succeeds. It checks out the latest main branch and rebuilds the GraphML export, preventing concurrent data workflows from overwriting the same graph metadata.
