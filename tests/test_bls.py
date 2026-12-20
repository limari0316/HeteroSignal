from __future__ import annotations

import json
from io import BytesIO

import pytest

from heterosignal import bls


SERIES = [
    {
        "series_id": "CUSR0000SA0",
        "indicator": "cpi_u_sa",
        "name": "CPI-U all items, seasonally adjusted",
        "unit": "index, 1982-84=100",
    },
    {
        "series_id": "LNS14000000",
        "indicator": "unemployment_rate_sa",
        "name": "Unemployment rate, seasonally adjusted",
        "unit": "% of civilian labour force",
    },
]


def test_download_bls_monthly_indicators_parses_months_and_footnotes(monkeypatch) -> None:
    payload = {
        "status": "REQUEST_SUCCEEDED",
        "message": [],
        "Results": {
            "series": [
                {
                    "seriesID": "CUSR0000SA0",
                    "data": [
                        {"year": "2026", "period": "M01", "value": "325.1", "footnotes": [{}]},
                        {"year": "2026", "period": "M13", "value": "324.0", "footnotes": [{}]},
                        {"year": "2026", "period": "M02", "value": ".", "footnotes": [{}]},
                        {"year": "2026", "period": "M03", "value": "-", "footnotes": [{}]},
                    ],
                },
                {
                    "seriesID": "LNS14000000",
                    "data": [
                        {
                            "year": "2026",
                            "period": "M01",
                            "value": "4.2",
                            "footnotes": [{"code": "P", "text": "Preliminary."}],
                        }
                    ],
                },
            ]
        },
    }
    requests = []

    def fake_urlopen(request, timeout):
        requests.append(request)
        return BytesIO(json.dumps(payload).encode("utf-8"))

    monkeypatch.setattr(bls, "urlopen", fake_urlopen)
    result = bls.download_bls_monthly_indicators(SERIES, 2024, 2026)

    assert len(requests) == 1
    assert requests[0].get_method() == "POST"
    request_body = json.loads(requests[0].data.decode("utf-8"))
    assert request_body["seriesid"] == ["CUSR0000SA0", "LNS14000000"]
    assert request_body["startyear"] == "2024"
    assert request_body["endyear"] == "2026"
    assert len(result) == 2
    assert "2026-01-01" in set(result["date"])
    assert "2026-02-01" not in set(result["date"])
    assert set(result["status"]) == {"observed", "preliminary"}


def test_download_bls_monthly_indicators_rejects_invalid_range() -> None:
    with pytest.raises(ValueError, match="at most 10"):
        bls.download_bls_monthly_indicators(SERIES, 2010, 2021)


def test_download_bls_monthly_indicators_rejects_failed_api_response(monkeypatch) -> None:
    payload = {"status": "REQUEST_FAILED", "message": ["invalid series"]}
    monkeypatch.setattr(
        bls, "urlopen", lambda request, timeout: BytesIO(json.dumps(payload).encode())
    )
    with pytest.raises(ValueError, match="invalid series"):
        bls.download_bls_monthly_indicators(SERIES, 2024, 2026)

def test_fetch_configured_bls_writes_csv_and_provenance(tmp_path, monkeypatch) -> None:
    import pandas as pd
    from scripts import fetch_bls_monthly

    config_path = tmp_path / "bls.json"
    config_path.write_text(
        json.dumps({
            "dataset_name": "test_bls",
            "start_year": 2024,
            "end_year": 2026,
            "series": SERIES,
        }),
        encoding="utf-8",
    )
    frame = pd.DataFrame([{
        "country": "USA",
        "indicator": "cpi_u_sa",
        "date": "2026-01-01",
        "value": 325.1,
        "unit": "index",
        "source": bls.BLS_SOURCE,
        "source_series_id": "CUSR0000SA0",
        "series_name": "CPI",
        "frequency": "monthly",
        "status": "observed",
        "footnotes": "",
    }])
    monkeypatch.setattr(
        fetch_bls_monthly,
        "download_bls_monthly_indicators",
        lambda series, start_year, end_year: frame,
    )
    output = tmp_path / "observations.csv"
    metadata = fetch_bls_monthly.fetch_configured_bls(config_path, output)

    assert output.exists()
    assert output.with_suffix(".metadata.json").exists()
    assert metadata["row_count"] == 1
    assert metadata["first_observation"] == "2026-01-01"

