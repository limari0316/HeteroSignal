from __future__ import annotations

from io import BytesIO

import pandas as pd

from heterosignal.article_text import enrich_documents_with_article_text, fetch_article_text


class _Response(BytesIO):
    def __init__(self, content: bytes, content_type: str = "text/html; charset=utf-8") -> None:
        super().__init__(content)
        self.headers = {"Content-Type": content_type}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


def test_fetch_article_text_prefers_article_and_ignores_navigation(monkeypatch) -> None:
    repeated = "The unemployment rate increased and employment declined. " * 12
    body = (
        "<html><body><nav>Navigation menu and unrelated inflation warning</nav>"
        f"<main><article><h1>Economic update</h1><p>{repeated}</p></article></main>"
        "<footer>Footer with unrelated job losses</footer></body></html>"
    ).encode()
    monkeypatch.setattr("heterosignal.article_text.urlopen", lambda request, timeout: _Response(body))
    result = fetch_article_text("https://example.org/release")
    assert "unemployment rate increased" in result
    assert "Navigation menu" not in result
    assert "Footer" not in result


def test_fetch_article_text_rejects_non_https_and_non_html(monkeypatch) -> None:
    assert fetch_article_text("http://example.org/release") == ""
    monkeypatch.setattr(
        "heterosignal.article_text.urlopen",
        lambda request, timeout: _Response(b"not html", "application/pdf"),
    )
    assert fetch_article_text("https://example.org/release") == ""


def test_enrichment_falls_back_to_feed_text_and_limits_pages_per_source(monkeypatch) -> None:
    documents = pd.DataFrame([
        {"source": "Feed A", "source_url": "https://example.org/1", "text": "RSS summary one"},
        {"source": "Feed A", "source_url": "https://example.org/2", "text": "RSS summary two"},
        {"source": "Feed B", "source_url": "https://example.net/3", "text": "RSS summary three"},
    ])
    monkeypatch.setattr(
        "heterosignal.article_text.fetch_article_text",
        lambda url, timeout: ("Full article text with unemployment increased and job losses reported. " * 5) if url.endswith("/1") else "",
    )
    result, metadata = enrich_documents_with_article_text(documents, max_articles_per_source=1, workers=1)
    assert "unemployment increased" in result.loc[0, "text"]
    assert result.loc[1, "text"] == "RSS summary two"
    assert result.loc[2, "text"] == "RSS summary three"
    assert metadata == {"article_pages_attempted": 2, "article_pages_enriched": 1, "article_pages_unavailable": 1}
