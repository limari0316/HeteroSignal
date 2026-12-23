from __future__ import annotations

import json
from email.message import Message

import pandas as pd
import pytest

from heterosignal.sdmx import ApiResponse, SDMXClient


class FakeResponse:
    def __init__(self, body: bytes, content_type: str = "text/csv") -> None:
        self.body = body
        self.status = 200
        self.headers = Message()
        self.headers["Content-Type"] = content_type

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def read(self) -> bytes:
        return self.body

    def geturl(self) -> str:
        return "https://example.test/data"


def test_get_sets_content_negotiation_and_returns_response(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, object] = {}

    def fake_urlopen(request: object, timeout: int) -> FakeResponse:
        captured["request"] = request
        captured["timeout"] = timeout
        return FakeResponse(b"ok", "text/plain")

    monkeypatch.setattr("heterosignal.sdmx.urlopen", fake_urlopen)
    result = SDMXClient(timeout=12).get(
        "https://example.test/data",
        accept="text/csv",
        headers={"Origin": "https://dataexplorer.nbb.be"},
    )

    assert isinstance(result, ApiResponse)
    assert result.status_code == 200
    assert result.content_type == "text/plain"
    assert result.body == b"ok"
    request = captured["request"]
    assert request.get_header("Accept") == "text/csv"
    assert request.get_header("Origin") == "https://dataexplorer.nbb.be"
    assert captured["timeout"] == 12


def test_get_rejects_non_http_urls() -> None:
    with pytest.raises(ValueError, match="HTTP"):
        SDMXClient().get("file:///tmp/data.csv")


def test_fetch_csv_decodes_machine_readable_table(monkeypatch: pytest.MonkeyPatch) -> None:
    client = SDMXClient()
    monkeypatch.setattr(
        client,
        "get",
        lambda *args, **kwargs: ApiResponse(
            "https://example.test/data.csv", 200, "text/csv", b"period,value\n2025,2.4\n"
        ),
    )
    frame, response = client.fetch_csv("https://example.test/data.csv")
    assert list(frame.columns) == ["period", "value"]
    assert frame.iloc[0]["value"] == 2.4
    assert response.content_type == "text/csv"


def test_fetch_json_decodes_json(monkeypatch: pytest.MonkeyPatch) -> None:
    client = SDMXClient()
    monkeypatch.setattr(
        client,
        "get",
        lambda *args, **kwargs: ApiResponse(
            "https://example.test/data.json", 200, "application/json", json.dumps({"ok": True}).encode()
        ),
    )
    payload, _ = client.fetch_json("https://example.test/data.json")
    assert payload == {"ok": True}


def test_fetch_xml_validates_xml(monkeypatch: pytest.MonkeyPatch) -> None:
    client = SDMXClient()
    monkeypatch.setattr(
        client,
        "get",
        lambda *args, **kwargs: ApiResponse(
            "https://example.test/structure", 200, "application/xml", b"<Structure />"
        ),
    )
    root, _ = client.fetch_xml("https://example.test/structure")
    assert root.tag == "Structure"
