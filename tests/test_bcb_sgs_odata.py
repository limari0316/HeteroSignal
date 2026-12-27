from __future__ import annotations

from unittest.mock import Mock

import pytest

from heterosignal.bcb_sgs_odata import (
    BCBAPIError,
    fetch_latest_values,
    search_series,
)


def test_search_series_uses_official_odata_catalogue_and_parses_metadata():
    session = Mock()
    response = Mock()
    response.json.return_value = {
        "value": [{
            "Codigo": 433,
            "Nome": "IPCA - variação mensal",
            "Situacao": "Ativa",
            "Periodicidade": "Mensal",
            "DataUltimoValor": "2026-11-01",
        }]
    }
    session.get.return_value = response

    rows = search_series(session, "IPCA")

    assert rows[0]["Codigo"] == 433
    assert rows[0]["Periodicidade"] == "Mensal"
    args, kwargs = session.get.call_args
    assert args[0].endswith("/Series")
    assert kwargs["params"]["$filter"] == "contains(tolower(Nome),'ipca')"


def test_fetch_latest_values_uses_series_code_and_returns_rows():
    session = Mock()
    response = Mock()
    response.json.return_value = {
        "value": [
            {"CodigoSerie": 433, "Data": "2026-11-01", "Valor": "0.18"},
            {"CodigoSerie": 433, "Data": "2026-10-01", "Valor": "0.09"},
        ]
    }
    session.get.return_value = response

    rows = fetch_latest_values(session, 433, limit=2)

    assert len(rows) == 2
    assert rows[0]["Data"] == "2026-11-01"
    assert session.get.call_args.kwargs["params"]["$filter"] == "CodigoSerie eq 433"


def test_unexpected_odata_shape_raises_clear_error():
    session = Mock()
    response = Mock()
    response.json.return_value = {"items": []}
    session.get.return_value = response

    with pytest.raises(BCBAPIError, match="Unexpected OData response shape"):
        search_series(session, "IPCA")
