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


def test_ons_mm23_inspection_selects_national_cpi_index_column():
    from scripts.probe_public_apis import _inspect_ons_mm23_csv

    body = (
        b'"Title","CPI INDEX 00: ALL ITEMS 2015=100","Other series"\n'
        b'"2025 JAN","135.1","12.0"\n'
        b'"2025 FEB","135.4","12.1"\n'
    )
    result = _inspect_ons_mm23_csv(body)
    assert result["monthly_observations"] == 2
    assert result["first_month"] == "2025-01"
    assert result["last_month"] == "2025-02"
    assert result["first_index_value"] == 135.1
    assert result["last_index_value"] == 135.4
    assert result["missing_months_within_range"] == 0


def test_ine_catalogue_selects_only_national_overall_index_series():
    import json
    from scripts.probe_public_apis import _select_ine_national_overall_cpi_series

    body = json.dumps([
        {
            "COD": "IPC1", "Nombre": "National. Overall index. Index.",
            "T3_Unidad": "Index", "T3_Periodicidad": "Monthly",
            "T3_Clasificacion": "Base 2025",
        },
        {
            "COD": "IPC2", "Nombre": "National. Overall index. Annual change.",
            "T3_Unidad": "Rates", "T3_Periodicidad": "Monthly",
            "T3_Clasificacion": "Base 2025",
        },
        {
            "COD": "IPC3", "Nombre": "National. Balears (Illes). Overall index. Index.",
            "T3_Unidad": "Index", "T3_Periodicidad": "Monthly",
            "T3_Clasificacion": "Base 2025",
        },
    ]).encode("utf-8")
    result = _select_ine_national_overall_cpi_series(body)
    assert [item["series_id"] for item in result] == ["IPC1", "IPC2"]
