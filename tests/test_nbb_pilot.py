from __future__ import annotations

from heterosignal.nbb_pilot import normalise_nbb_probe


def _probe(label: str, key: str, frequency: str, price: str, periods: list[str]):
    observations = []
    for period, value in periods:
        observations.append({
            "FREQ": frequency,
            "ACCOUNT": "2",
            "INDICATOR": "B1GM",
            "BRANCH": "VZ",
            "PRICES": price,
            "ADJUSTMENT": "Y",
            "TIME_PERIOD": period,
            "OBS_VALUE": str(value),
        })
    return {
        "label": label,
        "key": key,
        "url": "https://example.test/nbb",
        "status": "retrieved_with_records",
        "http_status": 200,
        "content_type": "application/xml",
        "row_count": len(observations),
        "observations": observations,
    }


def test_normalise_nbb_gdp_probe_preserves_frequency_units_and_provenance():
    payload = {
        "status": "retrieved_with_records",
        "probes": [
            _probe(
                "quarterly_real_gdp_chain_linked",
                "Q.2.B1GM.VZ.L.Y",
                "Q",
                "L",
                [("2024-Q1", 100.0), ("2024-Q2", 101.5)],
            ),
            _probe(
                "quarterly_nominal_gdp",
                "Q.2.B1GM.VZ.V.Y",
                "Q",
                "V",
                [("2024-Q1", 120.0)],
            ),
            _probe(
                "annual_real_gdp_chain_linked",
                "A.2.B1GM.VZ.L.Y",
                "A",
                "L",
                [("2023", 390.0), ("2024", 400.0)],
            ),
        ],
    }

    frame, metadata = normalise_nbb_probe(payload)

    assert len(frame) == 5
    assert set(frame["country"]) == {"BEL"}
    assert set(frame["unit"]) == {"million EUR"}
    assert set(frame["source"]) == {"National Bank of Belgium (NBB.Stat)"}
    assert set(frame["frequency"]) == {"quarterly", "annual"}
    assert frame.loc[frame["period"] == "2024-Q2", "date"].iloc[0] == "2024-04-01"
    assert frame.loc[frame["period"] == "2024", "date"].iloc[0] == "2024-01-01"
    assert metadata["status"] == (
        "official_source_extracted_and_committed_not_merged_to_canonical_wdi_panel"
    )
    assert metadata["observation_count"] == 5


def test_normalise_nbb_probe_rejects_duplicate_periods():
    duplicate = _probe(
        "quarterly_real_gdp_chain_linked",
        "Q.2.B1GM.VZ.L.Y",
        "Q",
        "L",
        [("2024-Q1", 100.0), ("2024-Q1", 101.0)],
    )
    payload = {
        "status": "retrieved_with_records",
        "probes": [
            duplicate,
            _probe("quarterly_nominal_gdp", "Q.2.B1GM.VZ.V.Y", "Q", "V", [("2024-Q1", 120)]),
            _probe("annual_real_gdp_chain_linked", "A.2.B1GM.VZ.L.Y", "A", "L", [("2024", 400)]),
        ],
    }

    try:
        normalise_nbb_probe(payload)
    except ValueError as exc:
        assert "Duplicate period" in str(exc)
    else:
        raise AssertionError("Expected duplicate period validation to fail")
