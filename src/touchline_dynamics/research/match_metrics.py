"""Football-specific descriptive match outcomes and physical output."""

from datetime import datetime, timedelta
from statistics import mean
from typing import Any

from touchline_dynamics.features.physical import (
    METRICS,
    PhysicalOutput,
    PhysicalReference,
    fit_reference,
    physical_score,
)
from touchline_dynamics.models.expected_points import expected_points, outcome_probabilities
from touchline_dynamics.sources.fotmob.parse import to_number

Row = dict[str, Any]


def number(row: Row, key: str) -> float | None:
    """Parse a CSV cell as float, treating blank as missing."""
    return to_number(row.get(key))


def difference(a: float | None, b: float | None) -> float | None:
    """Return a - b, or None if either is missing."""
    return None if a is None or b is None else a - b


def ratio(a: float | None, b: float | None) -> float | None:
    """Return a / b, or None if either is missing or b is zero."""
    return None if a is None or b is None or b == 0 else a / b


def physical_row(row: Row, prefix: str = "") -> PhysicalOutput:
    """Extract the four physical metrics (optionally the opponent's) from a row."""
    return PhysicalOutput(*(number(row, prefix + k) for k in METRICS))


def no_red_cards(row: Row) -> bool:
    """Return True when neither side had a player sent off."""
    return number(row, "red_cards") == 0 and number(row, "opp_red_cards") == 0


def league_reference(
    rows: list[Row], season: str, cutoff: datetime, min_rows: int = 100, min_teams: int = 20
) -> PhysicalReference:
    """Fit a fixed pre-intervention reference from known 11v11 match rows."""
    cohort = [
        r
        for r in rows
        if r["season"] == season
        and datetime.fromisoformat(r["kickoff_utc"]) < cutoff
        and no_red_cards(r)
        and None not in physical_row(r).values()
    ]
    if len(cohort) < min_rows or len({r["team_id"] for r in cohort}) < min_teams:
        raise ValueError("Insufficient league-wide complete reference data")
    return fit_reference([physical_row(r) for r in cohort])


def prior_opponent_xgd(row: Row, league: list[Row], window: int = 5) -> float | None:
    """Trailing opponent strength proxy; allow 3h for earlier games to complete.

    A conservative availability assumption, not a substitute for known final
    whistle timestamps. Missing xG stays missing and no future rows are used.
    """
    cutoff = datetime.fromisoformat(row["kickoff_utc"]) - timedelta(hours=3)
    history = sorted(
        (
            r
            for r in league
            if r["team_id"] == row["opponent_id"]
            and datetime.fromisoformat(r["kickoff_utc"]) <= cutoff
        ),
        key=lambda r: datetime.fromisoformat(r["kickoff_utc"]),
    )[-window:]
    values = [difference(number(r, "xg"), number(r, "opp_xg")) for r in history]
    observed = [v for v in values if v is not None]
    return mean(observed) if len(observed) >= 3 else None


def match_metrics(row: Row, reference: PhysicalReference) -> Row:
    """Realized xG-based xPts are post-match diagnostics, never forecasts."""
    xg, xga = number(row, "xg"), number(row, "opp_xg")
    gf, ga = number(row, "goals_for"), number(row, "goals_against")
    if gf is None or ga is None:
        raise ValueError("Completed match requires a score")
    points = 3 if gf > ga else 1 if gf == ga else 0
    xpts = expected_points(outcome_probabilities(xg, xga)) if None not in (xg, xga) else None
    h1, h2 = number(row, "running_m_h1"), number(row, "running_m_h2")
    sprint_h1 = number(row, "sprinting_m_h1")
    sprint_h2 = number(row, "sprinting_m_h2")
    return {
        **row,
        "points": points,
        "xpts_postmatch": xpts,
        "points_minus_xpts": difference(points, xpts),
        "xgd": difference(xg, xga),
        "npxgd": difference(number(row, "npxg"), number(row, "opp_npxg")),
        "xg_per_shot": ratio(xg, number(row, "shots")),
        "shot_accuracy": ratio(number(row, "shots_on_target"), number(row, "shots")),
        "pass_completion": ratio(number(row, "accurate_passes"), number(row, "passes")),
        "physical_index": physical_score(physical_row(row), reference)
        if no_red_cards(row)
        else None,
        "opponent_physical_index": (
            physical_score(physical_row(row, "opp_"), reference) if no_red_cards(row) else None
        ),
        "running_h2_minus_h1_m": difference(h2, h1),
        "sprinting_h2_minus_h1_m": difference(sprint_h2, sprint_h1),
    }


SUMMARY_METRICS = (
    "xg",
    "opp_xg",
    "xgd",
    "npxgd",
    "xg_per_shot",
    "shot_accuracy",
    "pass_completion",
    "points",
    "xpts_postmatch",
    "points_minus_xpts",
    *METRICS,
    "physical_index",
    "opponent_physical_index",
    "running_h2_minus_h1_m",
    "sprinting_h2_minus_h1_m",
)


def phase_summary(rows: list[Row]) -> dict[str, dict]:
    """Per-phase metric means and metric-specific denominators."""
    phases: dict[str, list[Row]] = {}
    for row in rows:
        if row["phase"] == "excluded":
            continue
        phases.setdefault(row["phase"], []).append(row)
        if row["outgoing_final_ten"]:
            phases.setdefault("outgoing_final_ten", []).append(row)
    result = {}
    for phase, group in phases.items():
        metrics = {}
        for metric in SUMMARY_METRICS:
            values = [float(r[metric]) for r in group if r.get(metric) not in (None, "")]
            metrics[metric] = {"n": len(values), "mean": mean(values) if values else None}
        result[phase] = {"matches": len(group), "metrics": metrics}
    return result
