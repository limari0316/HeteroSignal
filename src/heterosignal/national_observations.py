"""Validation and assembly of supplementary official national observations."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

OFFICIAL_COLUMNS = [
    "country", "indicator", "date", "value", "unit", "source",
    "frequency", "index_base", "source_url", "aggregation",
]
OBSERVATION_KEY = ["country", "indicator", "date"]


def combine_official_observations(
    inputs: list[str | Path | pd.DataFrame],
) -> pd.DataFrame:
    """Combine official national series without collapsing frequency or index metadata."""
    if not inputs:
        raise ValueError("At least one official observation input is required")

    frames = []
    for item in inputs:
        if isinstance(item, pd.DataFrame):
            frame = item.copy()
            source_name = "dataframe"
        else:
            source_path = Path(item)
            if not source_path.is_file():
                raise FileNotFoundError(f"Official observation file not found: {source_path}")
            frame = pd.read_csv(source_path)
            source_name = source_path.name
        missing = sorted(set(OFFICIAL_COLUMNS) - set(frame.columns))
        if missing:
            raise ValueError(f"{source_name} is missing columns: {missing}")
        frames.append(frame[OFFICIAL_COLUMNS].copy())

    result = pd.concat(frames, ignore_index=True)
    for column in ("country", "indicator", "unit", "source", "frequency", "source_url", "aggregation"):
        result[column] = result[column].astype("string").str.strip()
        if result[column].isna().any() or result[column].eq("").any():
            raise ValueError(f"Official observation field {column!r} cannot be blank")

    result["date"] = pd.to_datetime(result["date"], errors="raise")
    result["value"] = pd.to_numeric(result["value"], errors="raise")
    if result[["date", "value"]].isna().any().any():
        raise ValueError("Official observations cannot contain missing dates or values")
    if result["country"].str.len().ne(3).any():
        raise ValueError("Country codes must be ISO-3 strings")
    if (~result["frequency"].isin(["monthly", "quarterly", "annual", "daily", "irregular"])).any():
        raise ValueError("Unsupported observation frequency")

    if result.duplicated(OBSERVATION_KEY).any():
        duplicates = result.loc[result.duplicated(OBSERVATION_KEY, keep=False), OBSERVATION_KEY]
        sample = duplicates.head(5).to_dict("records")
        raise ValueError(f"Duplicate country/indicator/date keys: {sample}")

    frequency_counts = result.groupby("indicator")["frequency"].nunique()
    if frequency_counts.gt(1).any():
        raise ValueError("An indicator cannot mix observation frequencies in the same dataset")

    result["index_base"] = result["index_base"].where(result["index_base"].notna(), "")
    return result.sort_values(OBSERVATION_KEY).reset_index(drop=True)



def period_coverage_details(frame: pd.DataFrame) -> tuple[int, int, list[str]]:
    """Return expected periods, missing count and explicit missing labels.

    Coverage is calculated at the series' native monthly, quarterly or annual
    frequency. Irregular and daily series are not assigned an artificial
    regular calendar.
    """
    if frame.empty:
        return 0, 0, []
    frequencies = frame["frequency"].dropna().astype(str).unique()
    if len(frequencies) != 1:
        raise ValueError("A series must contain exactly one observation frequency")
    frequency = frequencies[0]
    frequency_map = {"monthly": "M", "quarterly": "Q", "annual": "Y"}
    period_frequency = frequency_map.get(frequency)
    if period_frequency is None:
        return len(frame), 0, []

    dates = pd.to_datetime(frame["date"], errors="raise")
    actual_periods = pd.PeriodIndex(dates, freq=period_frequency).unique().sort_values()
    expected_periods = pd.period_range(
        start=actual_periods.min(),
        end=actual_periods.max(),
        freq=period_frequency,
    )
    missing = expected_periods.difference(actual_periods)
    if frequency == "quarterly":
        labels = [f"{period.year}-Q{period.quarter}" for period in missing]
    elif frequency == "annual":
        labels = [str(period.year) for period in missing]
    else:
        labels = [str(period) for period in missing]
    return len(expected_periods), len(missing), labels


def assess_series_recency(
    inventory: pd.DataFrame,
    as_of: str | pd.Timestamp | None = None,
) -> pd.DataFrame:
    """Add frequency-aware review flags for potentially outdated series.

    These are screening thresholds, not source-specific release deadlines:
    monthly 100 days, quarterly 200 days, annual 800 days. Daily and
    irregular series are left unclassified because release cadence is
    source-dependent.
    """
    required = {"frequency", "last_date"}
    missing = sorted(required - set(inventory.columns))
    if missing:
        raise ValueError(f"Series inventory is missing columns: {missing}")

    result = inventory.copy()
    reference_date = pd.Timestamp(as_of) if as_of is not None else pd.Timestamp.now(tz="UTC")
    if reference_date.tzinfo is not None:
        reference_date = reference_date.tz_convert("UTC").tz_localize(None)
    reference_date = reference_date.normalize()
    latest = pd.to_datetime(result["last_date"], errors="coerce")
    result["age_days"] = (reference_date - latest.dt.normalize()).dt.days
    thresholds = {"monthly": 100, "quarterly": 200, "annual": 800}
    result["review_threshold_days"] = result["frequency"].map(thresholds).astype("Int64")
    result["recency_status"] = "Not assessed"
    assessable = result["review_threshold_days"].notna() & latest.notna()
    result.loc[assessable & result["age_days"].lt(0), "recency_status"] = "Future-dated"
    result.loc[
        assessable & result["age_days"].ge(0)
        & result["age_days"].le(result["review_threshold_days"].fillna(-1)),
        "recency_status",
    ] = "Within screening window"
    result.loc[
        assessable & result["age_days"].gt(result["review_threshold_days"].fillna(-1)),
        "recency_status",
    ] = "Review update status"
    return result


def detect_robust_change_candidates(
    observations: pd.DataFrame,
    threshold: float = 8.0,
    minimum_observations: int = 6,
) -> pd.DataFrame:
    """Screen large one-period changes using a within-series MAD score.

    Only consecutive native-frequency observations are compared. This avoids
    treating the endpoints of a long missing-data gap as a one-period change.
    The result is a review queue, not an error detector: real shocks, rebasing,
    source revisions and extraction problems can all produce large changes.
    A zero-MAD series is flagged when a change differs from its otherwise
    constant median first difference; its robust z-score is left undefined.
    """
    required = {
        "country", "indicator", "date", "value", "frequency",
        "unit", "source",
    }
    missing = sorted(required - set(observations.columns))
    if missing:
        raise ValueError(f"Observations are missing columns: {missing}")
    if threshold <= 0:
        raise ValueError("threshold must be positive")
    if minimum_observations < 3:
        raise ValueError("minimum_observations must be at least 3")

    findings: list[dict] = []
    frame = observations.copy()
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
    frame["value"] = pd.to_numeric(frame["value"], errors="coerce")
    frame = frame.dropna(subset=["country", "indicator", "date", "value"])

    for (country, indicator), series in frame.groupby(
        ["country", "indicator"], sort=True
    ):
        series = series.sort_values("date")
        if len(series) < minimum_observations:
            continue
        records = series.reset_index(drop=True)
        frequency = str(records["frequency"].iloc[0])
        dates = records["date"].tolist()
        adjacent_positions = []
        for position in range(len(dates) - 1):
            previous_date = dates[position]
            current_date = dates[position + 1]
            if frequency == "monthly":
                period_gap = (
                    current_date.year * 12 + current_date.month
                    - previous_date.year * 12 - previous_date.month
                )
            elif frequency == "quarterly":
                previous_quarter = previous_date.year * 4 + previous_date.quarter
                current_quarter = current_date.year * 4 + current_date.quarter
                period_gap = current_quarter - previous_quarter
            elif frequency == "annual":
                period_gap = current_date.year - previous_date.year
            elif frequency == "daily":
                period_gap = (current_date.date() - previous_date.date()).days
            else:
                period_gap = None
            if period_gap == 1:
                adjacent_positions.append(position)

        if len(adjacent_positions) < minimum_observations - 1:
            continue
        values = records["value"].to_numpy(dtype=float)
        deltas = [
            float(values[position + 1] - values[position])
            for position in adjacent_positions
        ]
        median_delta = float(pd.Series(deltas).median())
        deviations = abs(pd.Series(deltas) - median_delta)
        mad = float(deviations.median())
        if mad > 0:
            scores = 0.6745 * deviations / mad
            selected = scores >= threshold
            reason = "robust_mad_threshold"
        else:
            selected = deviations > 1e-12
            scores = pd.Series(float("nan"), index=deviations.index)
            reason = "non_median_change_with_zero_mad"

        for change_index in selected[selected].index:
            position = adjacent_positions[change_index]
            previous = records.iloc[position]
            current = records.iloc[position + 1]
            change = float(deltas[change_index])
            previous_value = float(previous["value"])
            pct_change = (
                100.0 * change / abs(previous_value)
                if previous_value != 0 else float("nan")
            )
            findings.append({
                "country": str(country),
                "indicator": str(indicator),
                "date": current["date"],
                "previous_date": previous["date"],
                "previous_value": previous_value,
                "value": float(current["value"]),
                "absolute_change": change,
                "percent_change": pct_change,
                "robust_z": (
                    float(scores.iloc[change_index])
                    if pd.notna(scores.iloc[change_index]) else float("nan")
                ),
                "screening_reason": reason,
                "frequency": str(current["frequency"]),
                "unit": str(current["unit"]),
                "source": str(current["source"]),
            })

    columns = [
        "country", "indicator", "date", "previous_date", "previous_value",
        "value", "absolute_change", "percent_change", "robust_z",
        "screening_reason", "frequency", "unit", "source",
    ]
    result = pd.DataFrame(findings, columns=columns)
    if not result.empty:
        result = (
            result.assign(_change_magnitude=result["absolute_change"].abs())
            .sort_values(
                ["robust_z", "_change_magnitude"],
                ascending=[False, False],
                na_position="last",
            )
            .drop(columns="_change_magnitude")
            .reset_index(drop=True)
        )
    return result
