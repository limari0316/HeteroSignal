"""Configurable RSS ingestion for official economic communications.

Raw feed text is kept in memory for analysis. Downstream extracts should store
source references and derived signals, not redistribute full article content.
"""

from __future__ import annotations

import hashlib
import html
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from urllib.parse import urljoin
from urllib.request import Request, urlopen

import pandas as pd

from heterosignal.multilingual_signals import extract_multilingual_text_signals
from heterosignal.macro_topic_coverage import extract_macro_topic_coverage

DOCUMENT_COLUMNS = [
    "document_id",
    "country",
    "geography_level",
    "published_at",
    "source",
    "source_url",
    "title",
    "language",
    "text",
]


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def _plain_text(value: str) -> str:
    parser = _TextExtractor()
    parser.feed(html.unescape(value))
    return re.sub(r"\s+", " ", " ".join(parser.parts)).strip()


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def _child_text(element: ET.Element, names: set[str]) -> str:
    for child in element.iter():
        if child is element:
            continue
        if _local_name(child.tag) in names:
            text = "".join(child.itertext()).strip()
            if text:
                return text
    return ""


def _child_texts(element: ET.Element, names: set[str]) -> list[str]:
    """Return all non-empty text fields matching the requested XML names."""
    values: list[str] = []
    seen: set[str] = set()
    for child in element.iter():
        if child is element or _local_name(child.tag) not in names:
            continue
        value = _plain_text("".join(child.itertext()))
        if value and value not in seen:
            values.append(value)
            seen.add(value)
    return values


def _join_text_fields(parts: list[str]) -> str:
    """Join title/summary fields without duplicate punctuation or word collisions."""
    combined = ""
    for part in parts:
        value = part.strip()
        if not value:
            continue
        if not combined:
            combined = value
        else:
            separator = " " if combined.endswith((".", "!", "?", ";", ":")) else ". "
            combined += separator + value
    return combined


def _entry_link(element: ET.Element) -> str:
    for child in element.iter():
        if _local_name(child.tag) == "link":
            href = child.attrib.get("href", "").strip()
            text = (child.text or "").strip()
            if href:
                return href
            if text:
                return text

    # RSS 1.0 / RDF items may identify their canonical URL on the item
    # itself rather than in a child <link> element.
    for attribute, value in element.attrib.items():
        if _local_name(attribute) in {"about", "resource", "href"} and value.strip():
            return value.strip()
    return ""


def _parse_datetime(value: str) -> str | None:
    if not value:
        return None
    try:
        parsed = parsedate_to_datetime(value)
    except (TypeError, ValueError, OverflowError):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc).isoformat()

def _parse_spanish_title_date(value: str) -> str | None:
    """Parse dates used as a prefix in INE Spanish RSS titles."""
    normalized = html.unescape(value)
    match = re.search(
        r"\b(\d{1,2})\s+"
        r"(enero|febrero|marzo|abril|mayo|junio|julio|agosto|"
        r"septiembre|octubre|noviembre|diciembre)\s+(\d{2,4})\b",
        normalized,
        flags=re.IGNORECASE,
    )
    if not match:
        return None
    months = {
        "enero": 1, "febrero": 2, "marzo": 3, "abril": 4,
        "mayo": 5, "junio": 6, "julio": 7, "agosto": 8,
        "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
    }
    day = int(match.group(1))
    month = months[match.group(2).casefold()]
    year = int(match.group(3))
    if year < 100:
        year += 2000
    try:
        parsed = datetime(year, month, day, tzinfo=timezone.utc)
    except ValueError:
        return None
    return parsed.isoformat()

def _feed_entries(root: ET.Element) -> list[ET.Element]:
    entries = [
        element
        for element in root.iter()
        if _local_name(element.tag) in {"item", "entry"}
    ]
    return entries


def fetch_rss_documents(
    sources: list[dict[str, str]],
    *,
    max_items_per_source: int = 50,
    timeout: int = 30,
    diagnostics: list[dict[str, object]] | None = None,
) -> pd.DataFrame:
    """Fetch RSS/Atom entries with explicit geography mapping per source."""
    if not sources:
        raise ValueError("sources must contain at least one feed configuration")
    if max_items_per_source < 1:
        raise ValueError("max_items_per_source must be positive")
    if timeout <= 0:
        raise ValueError("timeout must be positive")

    rows: list[dict[str, str]] = []
    seen: set[str] = set()
    required = {"source_id", "source_name", "feed_url", "country", "geography_level"}
    for source in sources:
        missing = required.difference(source)
        if missing:
            raise ValueError(f"Feed configuration is missing fields: {sorted(missing)}")
        request = Request(
            source["feed_url"],
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (compatible; HeteroSignal/0.1; "
                    "+https://github.com/limari0316/HeteroSignal)"
                )
            },
        )
        with urlopen(request, timeout=timeout) as response:
            payload = response.read()
        root = ET.fromstring(payload)

        count = 0
        entries = _feed_entries(root)
        skipped_missing_title = 0
        skipped_missing_link = 0
        skipped_missing_date = 0
        missing_link_field_samples: list[list[str]] = []
        missing_date_field_samples: list[dict[str, str]] = []
        missing_date_content_samples: list[list[dict[str, str]]] = []
        description_link_samples: list[list[str]] = []
        description_date_samples: list[list[str]] = []
        entry_tag_samples: list[list[str]] = []
        entry_attribute_samples: list[list[str]] = []
        for entry in entries:
            title = _child_text(entry, {"title"})
            link = _entry_link(entry)
            published = _child_text(entry, {"pubdate", "published", "updated", "date", "created"})
            published_at = _parse_datetime(published) or _parse_spanish_title_date(title)
            if not title:
                skipped_missing_title += 1
                continue
            if not link:
                skipped_missing_link += 1
                tags = sorted({_local_name(child.tag) for child in entry.iter()})
                if len(missing_link_field_samples) < 3:
                    missing_link_field_samples.append(tags)
                if len(entry_tag_samples) < 3:
                    entry_tag_samples.append(tags)
                if len(entry_attribute_samples) < 3:
                    entry_attribute_samples.append(sorted({
                        key for child in entry.iter() for key in child.attrib
                    }))
                descriptions = [
                    "".join(child.itertext()).strip()
                    for child in entry.iter()
                    if child is not entry and _local_name(child.tag) in {"description", "summary", "content", "encoded"}
                ]
                if descriptions:
                    raw_description = " ".join(value for value in descriptions if value)
                    hrefs = re.findall(r"""href=["']([^"']+)["']""", raw_description, flags=re.IGNORECASE)
                    if len(description_link_samples) < 3:
                        description_link_samples.append([urljoin(source["feed_url"], href) for href in hrefs[:5]])
                    date_text = _plain_text(raw_description) + " " + (title or "")
                    date_candidates = re.findall(
                        r"\b(?:\d{4}-\d{1,2}-\d{1,2}|\d{1,2}/\d{1,2}/\d{4}|"
                        r"\d{1,2}-\d{1,2}-\d{4}|\d{1,2}\s+de\s+"
                        r"(?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|"
                        r"octubre|noviembre|diciembre)\s+de\s+\d{4})\b",
                        date_text,
                        flags=re.IGNORECASE,
                    )
                    if len(description_date_samples) < 3:
                        description_date_samples.append(date_candidates[:5])
                continue
            if not published_at:
                skipped_missing_date += 1
                if len(missing_date_field_samples) < 3:
                    missing_date_field_samples.append({
                        _local_name(child.tag): " ".join(child.itertext()).strip()[:80]
                        for child in entry.iter()
                        if _local_name(child.tag) in {"pubdate", "published", "updated", "date", "created"}
                    })
                if len(missing_date_content_samples) < 3:
                    missing_date_content_samples.append([
                        {
                            "tag": _local_name(child.tag),
                            "text": " ".join(" ".join(child.itertext()).split())[:160],
                        }
                        for child in list(entry)[:12]
                    ])
                if len(entry_tag_samples) < 3:
                    entry_tag_samples.append(sorted({_local_name(child.tag) for child in entry.iter()}))
                if len(entry_attribute_samples) < 3:
                    entry_attribute_samples.append(sorted({
                        key for child in entry.iter() for key in child.attrib
                    }))
                continue

            guid = _child_text(entry, {"guid", "id"}) or link
            document_id = hashlib.sha256(
                f"{source['source_id']}|{guid}".encode("utf-8")
            ).hexdigest()
            if document_id in seen:
                continue
            seen.add(document_id)

            summaries = _child_texts(entry, {"description", "summary", "encoded", "content"})
            text = _plain_text(_join_text_fields([title, *summaries]))
            if not text:
                continue

            rows.append(
                {
                    "document_id": document_id,
                    "country": source["country"].upper(),
                    "geography_level": source["geography_level"],
                    "published_at": published_at,
                    "source": source["source_name"],
                    "source_url": link,
                    "title": _plain_text(title),
                    "language": source.get("language", "en"),
                    "text": text,
                }
            )
            count += 1
            if count >= max_items_per_source:
                break

        if diagnostics is not None:
            diagnostics.append({
                "source_id": source["source_id"],
                "root_element": _local_name(root.tag),
                "entry_elements_found": len(entries),
                "documents_accepted": count,
                "skipped_missing_title": skipped_missing_title,
                "skipped_missing_link": skipped_missing_link,
                "skipped_missing_or_unparseable_date": skipped_missing_date,
                "missing_link_field_samples": missing_link_field_samples,
                "missing_date_field_samples": missing_date_field_samples,
                "missing_date_content_samples": missing_date_content_samples,
                "entry_tag_samples": entry_tag_samples,
                "entry_attribute_samples": entry_attribute_samples,
                "description_link_samples": description_link_samples,
                "description_date_samples": description_date_samples,
            })

    return pd.DataFrame(rows, columns=DOCUMENT_COLUMNS)


def build_rss_signal_extract(
    documents: pd.DataFrame,
) -> pd.DataFrame:
    """Return auditable signals plus provenance, excluding raw feed text."""
    required = {
        "document_id",
        "country",
        "geography_level",
        "published_at",
        "source",
        "source_url",
        "title",
        "language",
        "text",
    }
    missing = required.difference(documents.columns)
    if missing:
        raise ValueError(f"RSS documents are missing columns: {sorted(missing)}")
    if documents.empty:
        return pd.DataFrame(
            columns=[
                "document_id",
                "country",
                "geography_level",
                "published_at",
                "source",
                "source_url",
                "title",
                "language",
                "inflation_pressure",
                "labour_weakness",
                "economic_slowdown",
                "inflation_pressure_risk_matches",
                "inflation_pressure_resilience_matches",
                "labour_weakness_risk_matches",
                "labour_weakness_resilience_matches",
                "economic_slowdown_risk_matches",
                "economic_slowdown_resilience_matches",
                "matched_terms",
                "matched_terms_by_category",
                "positive_terms_by_category",
                "negative_terms_by_category",
                "signal_count",
                "positive_signal_count",
                "negative_signal_count",
                "context_flags_by_category",
                "document_context_flags",
                "context_flag_count",
                "context_review_required",
                "topic_inflation_prices",
                "topic_labour_employment",
                "topic_output_activity",
                "topic_trade_external",
                "topic_investment_business",
                "topic_household_demand",
                "macro_topics_matched",
                "macro_topic_count",
                "has_macro_topic",
            ]
        )

    signals = extract_multilingual_text_signals(
        documents,
        text_column="text",
        id_column="document_id",
        language_column="language",
    )
    topics = extract_macro_topic_coverage(
        documents,
        text_column="text",
        id_column="document_id",
        language_column="language",
    )
    provenance = documents.drop(columns=["text"]).copy()
    return (
        provenance
        .merge(signals, on="document_id", how="inner", validate="one_to_one")
        .merge(topics, on="document_id", how="inner", validate="one_to_one")
    )
