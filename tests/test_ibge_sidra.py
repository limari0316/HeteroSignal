from __future__ import annotations

import pytest

from heterosignal.ibge_sidra import normalize_ibge_ipca


HEADER = {
    "NC": "Nível Territorial (Código)",
    "NN": "Nível Territorial",
    "MC": "Unidade de Medida (Código)",
    "MN": "Unidade de Medida",
    "V": "Valor",
    "D1C": "Brasil (Código)",
    "D1N": "Brasil",
    "D2C": "Variável (Código)",
    "D2N": "Variável",
    "D3C": "Mês (Código)",
    "D3N": "Mês",
}


def _row(period: str, value: str) -> dict:
    return {"NC": "1", "NN": "Brasil", "MC": "30", "MN": "Número-índice",
            "V": value, "D1C": "1", "D1N": "Brasil", "D2C": "2266",
            "D2N": "IPCA index", "D3C": period, "D3N": period}


def test_normalizes_sidra_header_and_monthly_index_observations():
    result = normalize_ibge_ipca([HEADER, _row("202510", "7350.2"), _row("202511", "7403.29")])
    assert len(result) == 2
    assert result.iloc[0]["country"] == "BRA"
    assert result.iloc[0]["indicator"] == "ipca_index_1993_12"
    assert result.iloc[0]["date"] == pytest.approx(__import__("pandas").Timestamp("2025-10-01"))
    assert result.iloc[1]["value"] == pytest.approx(7403.29)
    assert result.iloc[1]["unit"] == "index_points"
    assert result.iloc[1]["index_base"] == "1993-12-01"


def test_rejects_duplicate_months():
    with pytest.raises(ValueError, match="duplicate monthly"):
        normalize_ibge_ipca([HEADER, _row("202511", "7403.29"), _row("202511", "7403.30")])


def test_rejects_invalid_period():
    with pytest.raises(ValueError, match="YYYYMM"):
        normalize_ibge_ipca([HEADER, _row("2025-11", "7403.29")])
