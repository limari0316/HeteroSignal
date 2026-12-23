from heterosignal.insee_pilot import annualize


def make_row(indicator, period, value):
    year = int(period[:4])
    return {"indicator": indicator, "period": period, "year": year, "value": value}


def test_quarterly_unemployment_requires_four_complete_quarters():
    rows = [
        make_row("unemployment_rate", f"2024-Q{i}", float(i))
        for i in range(1, 5)
    ]
    rows.pop()
    assert annualize(rows) == []


def test_quarterly_unemployment_uses_mean_of_four_quarters():
    rows = [
        make_row("unemployment_rate", f"2024-Q{i}", float(i))
        for i in range(1, 5)
    ]
    result = annualize(rows)
    assert len(result) == 1
    assert result[0]["annual_value"] == 2.5


def test_annual_gdp_growth_is_not_aggregated_as_quarterly():
    rows = [make_row("real_gdp_growth_annual", "2024", 1.7)]
    result = annualize(rows)
    assert len(result) == 1
    assert result[0]["annual_value"] == 1.7


def test_hicp_requires_all_twelve_months_and_keeps_index_separate():
    rows = [
        make_row("hicp_index", f"2024-{month:02d}", 100.0 + month)
        for month in range(1, 13)
    ]
    rows += [
        make_row("hicp_inflation_yoy", f"2024-{month:02d}", 2.0)
        for month in range(1, 12)
    ]
    result = annualize(rows)
    assert len(result) == 1
    assert result[0]["indicator"] == "hicp_index_mean"
    assert result[0]["annual_value"] == 106.5


def test_hicp_inflation_from_annual_mean_index_needs_previous_year():
    rows = []
    for year, base in ((2023, 100.0), (2024, 105.0)):
        rows.extend(
            make_row("hicp_index", f"{year}-{month:02d}", base)
            for month in range(1, 13)
        )
    result = annualize(rows)
    derived = [row for row in result if row["indicator"] == "hicp_inflation_from_annual_mean_index"]
    assert len(derived) == 1
    assert derived[0]["year"] == 2024
    assert round(derived[0]["annual_value"], 8) == 5.0


def test_1999_hicp_is_baseline_only_for_2000_inflation():
    rows = []
    for year, base in ((1999, 100.0), (2000, 102.0)):
        rows.extend(
            make_row("hicp_index", f"{year}-{month:02d}", base)
            for month in range(1, 13)
        )
    result = annualize(rows)
    assert all(row["year"] >= 2000 for row in result)
    assert any(
        row["indicator"] == "hicp_inflation_from_annual_mean_index"
        and row["year"] == 2000
        and round(row["annual_value"], 8) == 2.0
        for row in result
    )
