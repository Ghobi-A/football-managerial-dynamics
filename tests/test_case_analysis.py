from datetime import UTC, date, datetime

import pytest

from touchline_dynamics.features.physical import PhysicalOutput, fit_reference
from touchline_dynamics.research.match_metrics import (
    league_reference,
    match_metrics,
    phase_summary,
    prior_opponent_xgd,
)
from touchline_dynamics.research.phases import CaseStudy, assign_phases
from touchline_dynamics.research.player_comparison import compare_players


def row(mid, day, coach, season="2025/26", team="10"):
    return {
        "match_id": str(mid),
        "team_id": team,
        "opponent_id": "20",
        "kickoff_utc": f"{day}T15:00:00+00:00",
        "coach": coach,
        "season": season,
        "goals_for": 2,
        "goals_against": 1,
        "xg": 1.5,
        "opp_xg": 1.0,
        "red_cards": 0,
        "opp_red_cards": 0,
        "distance_m": 110,
        "running_m": 22,
        "sprinting_m": 5,
        "sprint_count": 8,
    }


def case():
    return CaseStudy(
        "10",
        "2025/26",
        "Rúben Amorim",
        "Michael Carrick",
        date(2026, 1, 5),
        date(2026, 1, 13),
        date(2026, 11, 12),
    )


def test_phases_coach_and_season():
    rows = [
        row(1, "2025-12-01", "Ruben Amorim"),
        row(2, "2026-01-08", "Darren Fletcher"),
        row(3, "2026-01-17", "Michael Carrick"),
        row(4, "2026-08-20", "Michael Carrick", "2026/27"),
        row(5, "2026-11-28", "Other", "2026/27"),
    ]
    actual = assign_phases(rows, case())
    assert [r["phase"] for r in actual] == [
        "outgoing_baseline",
        "excluded",
        "incoming_1_5",
        "post_preseason_1_7",
    ]
    assert actual[0]["outgoing_final_ten"]
    assert actual[1]["exclusion_reason"] == "interim_period"


def test_reference_must_be_league_wide():
    rows = [row(1, "2025-12-01", "A")]
    with pytest.raises(ValueError, match="league-wide"):
        league_reference(rows, "2025/26", datetime(2026, 1, 5, tzinfo=UTC))


def test_metrics_and_denominators():
    ref = fit_reference([PhysicalOutput(100, 20, 4, 6), PhysicalOutput(120, 24, 6, 10)])
    match = assign_phases([row(1, "2025-12-01", "Ruben Amorim")], case())[0]
    enriched = match_metrics(match, ref)
    assert enriched["physical_index"] == 50
    assert enriched["xgd"] == 0.5
    assert enriched["points"] == 3
    assert enriched["running_h2_minus_h1_m"] is None
    summary = phase_summary([enriched])["outgoing_baseline"]
    assert summary["metrics"]["xg"]["n"] == 1
    assert summary["metrics"]["xg_per_shot"]["n"] == 0


def test_opponent_strength_excludes_future():
    match = row(10, "2026-01-10", "A")
    league = [row(i, f"2026-01-0{i}", "B", team="20") for i in range(1, 4)]
    future = row(9, "2026-01-11", "B", team="20")
    future["xg"] = 20
    assert prior_opponent_xgd(match, league + [future]) == 0.5


def test_matched_player_rates():
    matches = assign_phases(
        [
            row(1, "2025-12-01", "Ruben Amorim"),
            row(2, "2025-12-08", "Ruben Amorim"),
            row(3, "2026-08-20", "Michael Carrick", "2026/27"),
            row(4, "2026-08-27", "Michael Carrick", "2026/27"),
        ],
        case(),
    )
    players = [
        {
            "match_id": str(i),
            "team_id": "10",
            "player_id": "p",
            "position_id": "85",
            "started": True,
            "is_goalkeeper": False,
            "minutes": 45,
            "distance_m": 5000 if i <= 2 else 4500,
        }
        for i in range(1, 5)
    ]
    result = compare_players(players, matches, {"outgoing_baseline"}, {"post_preseason_1_7"})
    assert len(result) == 1
    assert result[0]["difference_per90"] == -1000
