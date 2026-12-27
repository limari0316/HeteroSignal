from __future__ import annotations

from io import BytesIO

import pandas as pd
import pytest

from heterosignal import rss_ingestion


RSS_XML = b"""<?xml version="1.0"?>
<rss version="2.0">
  <channel>
    <item>
      <title>Inflation pressure rises</title>
      <link>https://example.org/releases/1</link>
      <guid>release-1</guid>
      <pubDate>Mon, 01 Jan 2024 12:00:00 GMT</pubDate>
      <description><![CDATA[<p>Prices increased and unemployment remains elevated.</p>]]></description>
    </item>
    <item>
      <title>Missing date item</title>
      <link>https://example.org/releases/2</link>
      <description>No date, so this entry is ignored.</description>
    </item>
  </channel>
</rss>
"""


ATOM_XML = b"""<?xml version="1.0"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <title>Economic slowdown reported</title>
    <link href="https://example.net/news/1" rel="alternate" />
    <id>atom-1</id>
    <updated>2024-02-01T10:30:00Z</updated>
    <summary>Output fell during the quarter.</summary>
  </entry>
</feed>
"""


RSS_RICH_XML = b"""<?xml version="1.0"?>
<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/">
  <channel>
    <item>
      <title>Economic conditions update</title>
      <link>https://example.org/releases/rich</link>
      <guid>release-rich</guid>
      <pubDate>Mon, 01 Jan 2024 12:00:00 GMT</pubDate>
      <description><![CDATA[Short summary for the release.]]></description>
      <content:encoded><![CDATA[<p>Consumer prices rose and the labour market weakened.</p>]]></content:encoded>
    </item>
  </channel>
</rss>
"""


def test_fetch_rss_documents_parses_rss_and_deduplicates(monkeypatch) -> None:
    calls = []

    def fake_urlopen(url, timeout):
        calls.append((url, timeout))
        return BytesIO(RSS_XML)

    monkeypatch.setattr(rss_ingestion, "urlopen", fake_urlopen)
    sources = [
        {
            "source_id": "fed",
            "source_name": "Federal Reserve",
            "feed_url": "https://example.org/feed.xml",
            "country": "usa",
            "geography_level": "country",
            "language": "en",
        }
    ]
    documents = rss_ingestion.fetch_rss_documents(sources, max_items_per_source=10)

    assert len(calls) == 1
    assert len(documents) == 1
    assert documents.iloc[0]["country"] == "USA"
    assert documents.iloc[0]["published_at"] == "2024-01-01T12:00:00+00:00"
    assert documents.iloc[0]["text"] == (
        "Inflation pressure rises. Prices increased and unemployment remains elevated."
    )
    assert documents.iloc[0]["document_id"]


def test_fetch_rss_documents_supports_atom_feeds(monkeypatch) -> None:
    monkeypatch.setattr(
        rss_ingestion, "urlopen", lambda url, timeout: BytesIO(ATOM_XML)
    )
    documents = rss_ingestion.fetch_rss_documents(
        [{
            "source_id": "ecb",
            "source_name": "European Central Bank",
            "feed_url": "https://example.net/feed.xml",
            "country": "EMU",
            "geography_level": "region",
        }]
    )

    assert len(documents) == 1
    assert documents.iloc[0]["country"] == "EMU"
    assert documents.iloc[0]["geography_level"] == "region"
    assert documents.iloc[0]["source_url"] == "https://example.net/news/1"


def test_build_rss_signal_extract_keeps_provenance_but_not_raw_text() -> None:
    documents = pd.DataFrame(
        [{
            "document_id": "abc",
            "country": "USA",
            "geography_level": "country",
            "published_at": "2024-01-01T12:00:00+00:00",
            "source": "Federal Reserve",
            "source_url": "https://example.org/release",
            "title": "Inflation pressure rises",
            "language": "en",
            "text": "Inflationary pressure and job losses increased.",
        }]
    )

    signals = rss_ingestion.build_rss_signal_extract(documents)

    assert "text" not in signals.columns
    assert signals.loc[0, "source_url"] == "https://example.org/release"
    assert signals.loc[0, "inflation_pressure"] == 1
    assert signals.loc[0, "labour_weakness"] == 1
    assert signals.loc[0, "signal_count"] == 2


def test_fetch_rss_documents_validates_source_configuration() -> None:
    with pytest.raises(ValueError, match="Feed configuration"):
        rss_ingestion.fetch_rss_documents([{"source_id": "missing"}])

def test_fetch_configured_signals_saves_only_derived_output(tmp_path, monkeypatch) -> None:
    from scripts import fetch_rss_signals

    config_path = tmp_path / "sources.json"
    config_path.write_text(
        __import__("json").dumps({
            "dataset_name": "demo",
            "max_items_per_source": 5,
            "sources": [{
                "source_id": "fed",
                "source_name": "Federal Reserve",
                "feed_url": "https://example.org/feed.xml",
                "country": "USA",
                "geography_level": "country",
                "language": "en",
            }],
        }),
        encoding="utf-8",
    )
    documents = pd.DataFrame([{
        "document_id": "doc-1",
        "country": "USA",
        "geography_level": "country",
        "published_at": "2024-01-01T00:00:00+00:00",
        "source": "Federal Reserve",
        "source_url": "https://example.org/release",
        "title": "Inflation pressure",
        "language": "en",
        "text": "Inflation and job losses increased.",
    }])
    monkeypatch.setattr(
        fetch_rss_signals,
        "fetch_rss_documents",
        lambda sources, max_items_per_source, diagnostics=None: documents,
    )

    output = tmp_path / "signals.csv"
    signals, metadata = fetch_rss_signals.fetch_configured_signals(config_path, output)

    assert output.exists()
    assert output.with_suffix(".metadata.json").exists()
    assert "text" not in signals.columns
    assert "text" not in pd.read_csv(output).columns
    assert metadata["successful_sources"] == ["fed"]
    assert metadata["document_count"] == 1
    assert metadata["documents_with_signal"] == 1
    assert metadata["document_signal_rate"] == 1.0
    assert metadata["category_document_counts"]["labour_weakness"] == 1
    assert metadata["source_coverage"][0]["documents"] == 1



def test_fetch_configured_signals_deduplicates_same_source_url(tmp_path, monkeypatch) -> None:
    from scripts import fetch_rss_signals

    config_path = tmp_path / "sources.json"
    config_path.write_text(
        __import__("json").dumps({
            "dataset_name": "demo",
            "max_items_per_source": 5,
            "sources": [
                {"source_id": "feed-a", "source_name": "Feed A", "feed_url": "https://example.org/a", "country": "USA", "geography_level": "country", "language": "en"},
                {"source_id": "feed-b", "source_name": "Feed B", "feed_url": "https://example.org/b", "country": "USA", "geography_level": "country", "language": "en"},
            ],
        }),
        encoding="utf-8",
    )
    base = {
        "country": "USA", "geography_level": "country",
        "published_at": "2024-01-01T00:00:00+00:00",
        "source_url": "https://example.org/shared-release",
        "title": "Inflationary pressure rises", "language": "en",
        "text": "Inflationary pressure rises.",
    }
    frames = iter([
        pd.DataFrame([{**base, "document_id": "doc-a", "source": "Feed A"}]),
        pd.DataFrame([{**base, "document_id": "doc-b", "source": "Feed B"}]),
    ])
    monkeypatch.setattr(
        fetch_rss_signals, "fetch_rss_documents",
        lambda sources, max_items_per_source, diagnostics=None: next(frames),
    )

    signals, metadata = fetch_rss_signals.fetch_configured_signals(
        config_path, tmp_path / "signals.csv"
    )

    assert len(signals) == 1
    assert metadata["document_count"] == 1
    assert metadata["duplicate_documents_removed"] == 1


def test_fetch_rss_documents_combines_summary_and_content_fields(monkeypatch) -> None:
    monkeypatch.setattr(
        rss_ingestion, "urlopen", lambda url, timeout: BytesIO(RSS_RICH_XML)
    )
    documents = rss_ingestion.fetch_rss_documents([{
        "source_id": "stats",
        "source_name": "Official statistics office",
        "feed_url": "https://example.org/rich.xml",
        "country": "ITA",
        "geography_level": "country",
        "language": "en",
    }])

    assert len(documents) == 1
    assert documents.iloc[0]["text"] == (
        "Economic conditions update. Short summary for the release. "
        "Consumer prices rose and the labour market weakened."
    )


def test_fetch_configured_signals_separates_risk_and_resilience(tmp_path, monkeypatch) -> None:
    from scripts import fetch_rss_signals

    config_path = tmp_path / "sources.json"
    config_path.write_text(
        __import__("json").dumps({
            "dataset_name": "demo",
            "sources": [{
                "source_id": "stats", "source_name": "Official statistics",
                "feed_url": "https://example.org/feed.xml", "country": "ITA",
                "geography_level": "country", "language": "en",
            }],
        }),
        encoding="utf-8",
    )
    documents = pd.DataFrame([
        {
            "document_id": "risk", "country": "ITA", "geography_level": "country",
            "published_at": "2024-01-01T00:00:00+00:00", "source": "Official statistics",
            "source_url": "https://example.org/risk", "title": "Prices rise",
            "language": "en", "text": "Consumer prices rose during the month.",
        },
        {
            "document_id": "resilience", "country": "ITA", "geography_level": "country",
            "published_at": "2024-02-01T00:00:00+00:00", "source": "Official statistics",
            "source_url": "https://example.org/resilience", "title": "Unemployment falls",
            "language": "en", "text": "The unemployment rate fell during the month.",
        },
        {
            "document_id": "mixed", "country": "ITA", "geography_level": "country",
            "published_at": "2024-03-01T00:00:00+00:00", "source": "Official statistics",
            "source_url": "https://example.org/mixed", "title": "Mixed labour indicators",
            "language": "en", "text": "Employment fell, but the unemployment rate declined.",
        },
    ])
    monkeypatch.setattr(
        fetch_rss_signals, "fetch_rss_documents",
        lambda sources, max_items_per_source, diagnostics=None: documents,
    )

    _, metadata = fetch_rss_signals.fetch_configured_signals(
        config_path, tmp_path / "signals.csv"
    )

    assert metadata["documents_with_signal"] == 3
    assert metadata["documents_with_risk_signal"] == 2
    assert metadata["documents_with_resilience_signal"] == 2
    assert metadata["documents_with_mixed_evidence"] == 1
    assert metadata["category_risk_document_counts"]["inflation_pressure"] == 1
    assert metadata["category_risk_document_counts"]["labour_weakness"] == 1
    assert metadata["category_resilience_document_counts"]["labour_weakness"] == 2



def test_fetch_configured_signals_distinguishes_empty_feed_from_error(tmp_path, monkeypatch) -> None:
    from scripts import fetch_rss_signals

    config_path = tmp_path / "sources.json"
    sources = [
        {"source_id": "empty", "source_name": "Empty feed", "feed_url": "https://example.org/empty", "country": "ITA", "geography_level": "country", "language": "en"},
        {"source_id": "active", "source_name": "Active feed", "feed_url": "https://example.org/active", "country": "USA", "geography_level": "country", "language": "en"},
    ]
    config_path.write_text(
        __import__("json").dumps({"dataset_name": "demo", "sources": sources}),
        encoding="utf-8",
    )
    active_documents = pd.DataFrame([{
        "document_id": "doc-1", "country": "USA", "geography_level": "country",
        "published_at": "2024-01-01T00:00:00+00:00", "source": "Active feed",
        "source_url": "https://example.org/release", "title": "Inflation pressure",
        "language": "en", "text": "Inflation pressure increased.",
    }])
    frames = iter([pd.DataFrame(columns=active_documents.columns), active_documents])
    monkeypatch.setattr(
        fetch_rss_signals, "fetch_rss_documents",
        lambda sources, max_items_per_source, diagnostics=None: next(frames),
    )

    _, metadata = fetch_rss_signals.fetch_configured_signals(
        config_path, tmp_path / "signals.csv"
    )

    assert metadata["successful_sources"] == ["active"]
    assert metadata["empty_sources"] == ["empty"]
    assert metadata["source_results"] == [
        {"source_id": "empty", "status": "success_empty", "documents": 0},
        {"source_id": "active", "status": "success_with_records", "documents": 1},
    ]


def test_fetch_rss_documents_supports_rdf_item_about_links(monkeypatch) -> None:
    rdf_xml = b"""<?xml version="1.0"?>
    <rdf:RDF
      xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"
      xmlns="http://purl.org/rss/1.0/"
      xmlns:dc="http://purl.org/dc/elements/1.1/">
      <channel><title>Official statistics</title></channel>
      <item rdf:about="https://example.es/releases/1">
        <title>Employment and unemployment update</title>
        <dc:date>2026-12-20T09:00:00Z</dc:date>
        <description>Employment increased during the quarter.</description>
      </item>
    </rdf:RDF>
    """

    def fake_urlopen(url, timeout):
        return BytesIO(rdf_xml)

    monkeypatch.setattr(rss_ingestion, "urlopen", fake_urlopen)
    documents = rss_ingestion.fetch_rss_documents(
        [{
            "source_id": "ine",
            "source_name": "Spanish Statistical Office",
            "feed_url": "https://example.es/rss.xml",
            "country": "ESP",
            "geography_level": "country",
            "language": "es",
        }]
    )

    assert len(documents) == 1
    assert documents.iloc[0]["source_url"] == "https://example.es/releases/1"
    assert documents.iloc[0]["published_at"] == "2026-12-20T09:00:00+00:00"



def test_fetch_rss_documents_reports_feed_parse_diagnostics(monkeypatch) -> None:
    xml = b"""<?xml version='1.0'?>
    <rss><channel>
      <item><title>Valid release</title><link>https://example.org/1</link><pubDate>Tue, 01 Jan 2024 00:00:00 GMT</pubDate></item>
      <item><title>Missing date</title><link>https://example.org/2</link></item>
      <item><link>https://example.org/3</link><pubDate>Tue, 01 Jan 2024 00:00:00 GMT</pubDate></item>
    </channel></rss>"""
    monkeypatch.setattr(rss_ingestion, "urlopen", lambda url, timeout: BytesIO(xml))
    diagnostics = []
    documents = rss_ingestion.fetch_rss_documents([{
        "source_id": "diagnostic-feed",
        "source_name": "Diagnostic feed",
        "feed_url": "https://example.org/feed.xml",
        "country": "ESP",
        "geography_level": "country",
        "language": "es",
    }], diagnostics=diagnostics)

    assert len(documents) == 1
    assert diagnostics == [{
        "source_id": "diagnostic-feed",
        "root_element": "rss",
        "entry_elements_found": 3,
        "documents_accepted": 1,
        "skipped_missing_title": 1,
        "skipped_missing_link": 0,
        "skipped_missing_or_unparseable_date": 1,
        "missing_link_field_samples": [],
        "missing_date_field_samples": [{}],
        "missing_date_content_samples": [[
            {"tag": "title", "text": "Missing date"},
            {"tag": "link", "text": "https://example.org/2"},
        ]],
        "entry_tag_samples": [["item", "link", "title"]],
        "entry_attribute_samples": [[]],
        "description_link_samples": [],
        "description_date_samples": [],
    }]


def test_fetch_rss_documents_parses_spanish_date_from_ine_title(monkeypatch) -> None:
    xml = """<?xml version='1.0'?>
    <rss><channel><item>
      <title>23&amp;nbsp;Diciembre&amp;nbsp;26. Contabilidad Nacional Trimestral</title>
      <link>https://www.ine.es/dyngs/Prensa/CNTR3T26.htm</link>
      <description>El PIB registró una variación trimestral.</description>
    </item></channel></rss>""".encode("utf-8")
    monkeypatch.setattr(rss_ingestion, "urlopen", lambda url, timeout: BytesIO(xml))
    documents = rss_ingestion.fetch_rss_documents([{
        "source_id": "ine",
        "source_name": "Instituto Nacional de Estadística",
        "feed_url": "https://ine.es/dyngs/Prensa/es/rssNovedades.xml",
        "country": "ESP",
        "geography_level": "country",
        "language": "es",
    }])

    assert len(documents) == 1
    assert documents.iloc[0]["published_at"] == "2026-12-23T00:00:00+00:00"
    assert documents.iloc[0]["source_url"] == "https://www.ine.es/dyngs/Prensa/CNTR3T26.htm"


def test_fetch_rss_documents_diagnoses_links_and_dates_in_description(monkeypatch) -> None:
    xml = """<?xml version='1.0'?>
    <rss><channel><item>
      <title>Nota de prensa</title>
      <description><![CDATA[<p>Publicada el 23/12/2026</p><a href="/dyngs/Prensa/es/nota.htm">Leer más</a>]]></description>
    </item></channel></rss>""".encode("utf-8")
    monkeypatch.setattr(rss_ingestion, "urlopen", lambda url, timeout: BytesIO(xml))
    diagnostics = []
    documents = rss_ingestion.fetch_rss_documents([{
        "source_id": "ine",
        "source_name": "Instituto Nacional de Estadística",
        "feed_url": "https://ine.es/dyngs/Prensa/es/rssNovedades.xml",
        "country": "ESP",
        "geography_level": "country",
        "language": "es",
    }], diagnostics=diagnostics)

    assert documents.empty
    assert diagnostics[0]["description_link_samples"] == [
        ["https://ine.es/dyngs/Prensa/es/nota.htm"]
    ]
    assert diagnostics[0]["description_date_samples"] == [["23/12/2026"]]


def test_build_rss_signal_extract_adds_separate_macro_topic_coverage() -> None:
    documents = pd.DataFrame([{
        "document_id": "topic-only",
        "country": "USA",
        "geography_level": "country",
        "published_at": "2024-01-01T12:00:00+00:00",
        "source": "Federal Reserve",
        "source_url": "https://example.org/release",
        "title": "Economic overview",
        "language": "en",
        "text": "The release discusses inflation, employment, GDP and exports.",
    }])

    result = rss_ingestion.build_rss_signal_extract(documents)

    assert result.loc[0, "has_macro_topic"] == 1
    assert result.loc[0, "macro_topic_count"] >= 4
    assert result.loc[0, "signal_count"] == 0
    assert "topic_inflation_prices" in result.columns
    assert "macro_topics_matched" in result.columns
