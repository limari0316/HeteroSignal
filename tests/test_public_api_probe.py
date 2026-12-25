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


def test_austria_vpi_inspector_filters_all_items_and_parses_decimal_comma():
    from scripts.probe_public_apis import _inspect_austria_vpi_csv

    body = (
        b"C-VPIZR-0;C-VPICOICOP18_5-0;F-VPIMZBM;F-VPIPZVM;F-VPIPZVJM\n"
        b"VPIZR-202501;VPICOICOP18-0;125,10000;0,20000;2,50000\n"
        b"VPIZR-202501;VPICOICOP18-01;120,00000;0,10000;1,90000\n"
        b"VPIZR-202502;VPICOICOP18-0;125,40000;0,30000;2,70000\n"
        b"VPIZR-2025;VPICOICOP18-0;125,20000;0,00000;2,60000\n"
    )
    result = _inspect_austria_vpi_csv(body)
    assert result["monthly_observations"] == 2
    assert result["first_month"] == "2025-01"
    assert result["last_month"] == "2025-02"
    assert result["first_index_value"] == 125.1
    assert result["last_index_value"] == 125.4
    assert result["last_monthly_change_percent"] == 0.3
    assert result["last_annual_change_percent"] == 2.7
    assert result["missing_months_within_range"] == 0


def test_bls_v1_inspector_keeps_monthly_periods_and_ignores_annual_average():
    import json
    from scripts.probe_public_apis import _inspect_bls_v1_response

    body = json.dumps({
        "status": "REQUEST_SUCCEEDED",
        "Results": {
            "series": [
                {
                    "seriesID": "CUSR0000SA0",
                    "data": [
                        {"year": "2025", "period": "M01", "value": "317.671"},
                        {"year": "2025", "period": "M02", "value": "318.120"},
                        {"year": "2025", "period": "M13", "value": "317.9"},
                    ],
                },
                {
                    "seriesID": "LNS14000000",
                    "data": [
                        {"year": "2025", "period": "M01", "value": "4.0"},
                        {"year": "2025", "period": "M02", "value": "4.1"},
                        {"year": "2025", "period": "M13", "value": "4.0"},
                    ],
                },
            ]
        },
    }).encode("utf-8")
    result = _inspect_bls_v1_response(body)
    assert result["series"]["CUSR0000SA0"]["monthly_observations"] == 2
    assert result["series"]["CUSR0000SA0"]["first_month"] == "2025-01"
    assert result["series"]["CUSR0000SA0"]["last_month"] == "2025-02"
    assert result["series"]["LNS14000000"]["last_value"] == 4.1


def test_eurostat_jsonstat_inspector_reports_dimension_codes_and_values():
    import json
    from scripts.probe_public_apis import _inspect_eurostat_jsonstat

    body = json.dumps({
        "class": "dataset",
        "label": "HICP monthly data",
        "updated": "2026-12-17T23:00:00+0100",
        "id": ["unit", "coicop", "geo", "time"],
        "size": [2, 2, 1, 1],
        "dimension": {
            "unit": {"label": "Unit", "category": {
                "index": {"I25": 0, "RCH_A": 1},
                "label": {"I25": "Index, 2025=100", "RCH_A": "Annual rate of change"}
            }},
            "coicop": {"label": "COICOP", "category": {
                "index": {"TOTAL": 0, "CP01": 1},
                "label": {"TOTAL": "All-items HICP", "CP01": "Food and non-alcoholic beverages"}
            }},
            "geo": {"label": "Geopolitical entity", "category": {
                "index": {"DE": 0}, "label": {"DE": "Germany"}
            }},
            "time": {"label": "Time", "category": {
                "index": {"2026-11": 0}, "label": {"2026-11": "November 2026"}
            }},
        },
        "value": {"0": 126.7, "1": 2.1, "2": 119.4, "3": 1.8}
    }).encode("utf-8")
    result = _inspect_eurostat_jsonstat(body)
    assert result["dataset_label"] == "HICP monthly data"
    assert result["dimensions"]["coicop"]["first_categories"][0]["code"] == "TOTAL"
    assert result["dimensions"]["unit"]["category_count"] == 2
    assert result["value_count"] == 4


def test_oecd_sdmx_json_inspector_reads_observation_time_dimension():
    import json
    from scripts.probe_public_apis import _inspect_oecd_sdmx_json

    body = json.dumps({
        "data": {
            "dataSets": [{
                "observations": {
                    "0:0:0": [100.0],
                    "0:0:1": [101.0],
                }
            }],
            "structures": [{
                "dimensions": {
                    "observation": [
                        {"id": "REF_AREA", "name": "Reference area",
                         "values": [{"id": "RUS", "name": "Russian Federation"}]},
                        {"id": "FREQ", "name": "Frequency",
                         "values": [{"id": "M", "name": "Monthly"}]},
                        {"id": "TIME_PERIOD", "name": "Time period",
                         "values": [
                             {"id": "2025-01", "name": "2025-01"},
                             {"id": "2025-02", "name": "2025-02"},
                         ]},
                    ]
                }
            }]
        }
    }).encode("utf-8")
    result = _inspect_oecd_sdmx_json(body)
    assert result["observation_count"] == 2
    assert result["time_count"] == 2
    assert result["first_time_periods"] == ["2025-01", "2025-02"]
    assert result["dimension_summary"][0]["first_values"][0]["id"] == "RUS"


def test_cbr_category_inspector_finds_inflation_and_policy_rate_indicators():
    import json
    from scripts.probe_public_apis import _inspect_cbr_category_json

    body = json.dumps({
        "category": [
            {"category_id": 1, "category_name": "Денежно-кредитная статистика",
             "indicator_name": "Денежный агрегат М2"},
            {"category_id": 2, "category_name": "Инфляция и ключевая ставка",
             "indicator_name": "Инфляция, % г/г"},
            {"category_id": 2, "category_name": "Инфляция и ключевая ставка",
             "indicator_name": "Ключевая ставка, % годовых"},
        ]
    }, ensure_ascii=False).encode("utf-8")
    result = _inspect_cbr_category_json(body)
    assert result["category_rows"] == 3
    assert len(result["matching_indicators"]) == 2


def test_cbr_inflation_page_inspector_extracts_xlsx_download():
    from scripts.probe_public_apis import _inspect_cbr_inflation_html

    html = (
        '<a href="/Queries/UniDbQuery/DownloadExcel/200266?From=01.01.2021">XLSX</a>'
        '<table><tr><td>11.2026</td><td>14.00</td><td>7.29</td></tr></table>'
        '<a href="https://rosstat.gov.ru">Rosstat</a>'
    ).encode("utf-8")
    result = _inspect_cbr_inflation_html(html)
    assert result["xlsx_links"][0].endswith("From=01.01.2021")
    assert result["table_date_label_count"] == 1
    assert result["has_rosstat_source"] is True
