from __future__ import annotations

from scripts.probe_public_apis import _content_type_matches


def test_content_type_matches_parameters_and_structured_suffixes() -> None:
    assert _content_type_matches("application/json; charset=utf-8", ["application/json"])
    assert _content_type_matches(
        "application/vnd.sdmx.structure+xml; version=2.1",
        ["application/vnd.sdmx.structure+xml"],
    )


def test_content_type_rejects_html_for_expected_sdmx_xml() -> None:
    assert not _content_type_matches(
        "text/html; charset=utf-8",
        ["application/vnd.sdmx.structure+xml"],
    )


def test_content_type_without_expectation_is_permitted() -> None:
    assert _content_type_matches("application/octet-stream", [])
