"""Optional transient extraction of article-page text linked from official feeds.

Article text is used only in memory for signal extraction. Derived exports retain
provenance and matched phrases, never the fetched page body.
"""
from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

import pandas as pd


class _ArticleTextParser(HTMLParser):
    """Extract readable article/main text while excluding common page chrome."""

    _SKIP = {"script", "style", "noscript", "svg", "nav", "footer", "header", "aside", "form", "button", "iframe", "template"}
    _BLOCK = {"article", "main", "section", "p", "h1", "h2", "h3", "h4", "li", "blockquote", "br", "div"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.skip_depth = 0
        self.article_depth = 0
        self.article_parts: list[str] = []
        self.body_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag in self._SKIP:
            self.skip_depth += 1
        if tag in {"article", "main"}:
            self.article_depth += 1
        if tag in self._BLOCK:
            self._append_boundary()

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in self._SKIP and self.skip_depth:
            self.skip_depth -= 1
        if tag in {"article", "main"} and self.article_depth:
            self.article_depth -= 1
        if tag in self._BLOCK:
            self._append_boundary()

    def _append_boundary(self) -> None:
        if self.skip_depth:
            return
        if self.article_depth:
            self.article_parts.append(" ")
        self.body_parts.append(" ")

    def handle_data(self, data: str) -> None:
        if self.skip_depth:
            return
        value = data.strip()
        if value:
            self.body_parts.append(value)
            if self.article_depth:
                self.article_parts.append(value)

    @staticmethod
    def _clean(parts: list[str]) -> str:
        return re.sub(r"\\s+", " ", " ".join(parts)).strip()

    def result(self, min_chars: int = 250, max_chars: int = 12000) -> str:
        article = self._clean(self.article_parts)
        body = self._clean(self.body_parts)
        selected = article if len(article) >= min_chars else body
        return selected[:max_chars] if len(selected) >= min_chars else ""


def fetch_article_text(url: str, *, timeout: int = 10) -> str:
    """Fetch one HTTPS article page and return a bounded readable text excerpt."""
    parsed = urlparse(str(url))
    if parsed.scheme != "https" or not parsed.netloc:
        return ""
    request = Request(url, headers={
        "User-Agent": "Mozilla/5.0 (compatible; HeteroSignal/0.1; +https://github.com/limari0316/HeteroSignal)",
        "Accept": "text/html,application/xhtml+xml",
    })
    try:
        with urlopen(request, timeout=timeout) as response:
            content_type = response.headers.get("Content-Type", "").lower()
            if content_type and "html" not in content_type:
                return ""
            payload = response.read(1_500_000)
    except (HTTPError, URLError, TimeoutError, OSError, ValueError):
        return ""
    charset_match = re.search(rb"charset=['\"]?([\\w-]+)", payload[:4096], re.I)
    encoding = charset_match.group(1).decode("ascii", errors="ignore") if charset_match else "utf-8"
    try:
        html_text = payload.decode(encoding, errors="replace")
    except LookupError:
        html_text = payload.decode("utf-8", errors="replace")
    parser = _ArticleTextParser()
    try:
        parser.feed(html_text)
        return parser.result()
    except Exception:
        return ""


def enrich_documents_with_article_text(
    documents: pd.DataFrame,
    *,
    max_articles_per_source: int = 10,
    timeout: int = 10,
    workers: int = 8,
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Append transient article text to RSS text, bounded per source."""
    required = {"source", "source_url", "text"}
    missing = required.difference(documents.columns)
    if missing:
        raise ValueError(f"Documents are missing columns: {sorted(missing)}")
    if documents.empty or max_articles_per_source <= 0:
        return documents.copy(), {"article_pages_attempted": 0, "article_pages_enriched": 0, "article_pages_unavailable": 0}

    selected: list[int] = []
    for _, group in documents.groupby("source", sort=False, dropna=False):
        selected.extend(group.head(max_articles_per_source).index.tolist())

    enriched = documents.copy()
    futures = {}
    with ThreadPoolExecutor(max_workers=max(1, workers)) as executor:
        for index in selected:
            futures[executor.submit(fetch_article_text, str(documents.at[index, "source_url"]), timeout=timeout)] = index
        for future in as_completed(futures):
            index = futures[future]
            try:
                article = future.result()
            except Exception:
                article = ""
            if article:
                original = str(enriched.at[index, "text"]).strip()
                if article.casefold() not in original.casefold():
                    enriched.at[index, "text"] = f"{original}. {article}".strip(". ")

    successful = sum(
        1 for index in selected
        if str(enriched.at[index, "text"]) != str(documents.at[index, "text"])
    )
    return enriched, {
        "article_pages_attempted": len(selected),
        "article_pages_enriched": successful,
        "article_pages_unavailable": len(selected) - successful,
    }
